"""News fetcher — periodically polls sources and emits NewsItem events.

Handles:
- RSS via feedparser
- Reddit JSON (no auth needed for public endpoints)
- Dedup via (source_id, item_id) to avoid emitting the same item twice
- Keyword filtering per source config
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import AsyncIterator, Callable, Optional

import feedparser
import httpx

from .sources import NewsSource, SOURCES, all_enabled

log = logging.getLogger(__name__)


# Tracks the last poll outcome per source so the test script / health
# endpoints can surface "which sources are actually working right now".
@dataclass
class SourceHealth:
    source_id: str
    ok: bool
    items_returned: int      # raw items returned by the source (before keyword filter)
    items_kept: int          # items that survived keyword + dedup filter
    elapsed_s: float
    error: Optional[str] = None
    http_status: Optional[int] = None


@dataclass
class NewsItem:
    source_id: str
    channel_id: str
    item_id: str           # stable id for dedup
    title: str
    summary: str
    url: str
    published_at: datetime
    seen_at: datetime
    raw_distortion: float
    raw_amplification: float
    latency_min: int

    def fingerprint(self) -> str:
        return f"{self.source_id}::{self.item_id}"


def _stable_id(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def _matches_keywords(text: str, required: tuple[str, ...], blocked: tuple[str, ...]) -> bool:
    """If `required` is non-empty, text must contain at least one. Block always wins."""
    lower = text.lower()
    if blocked and any(b.lower() in lower for b in blocked):
        return False
    if required:
        return any(r.lower() in lower for r in required)
    return True


@dataclass
class ParseResult:
    """What one fetch attempt produced — items plus diagnostic context."""
    items: list[NewsItem]
    raw_count: int = 0            # raw items pulled before keyword filter
    http_status: Optional[int] = None
    note: Optional[str] = None    # human-readable hint when something interesting happened


def _build_item(source: NewsSource, *, item_id: str, title: str, summary: str,
                url: str, published_at: datetime, now: datetime) -> NewsItem:
    return NewsItem(
        source_id=source.id,
        channel_id=source.channel_id,
        item_id=str(item_id),
        title=title,
        summary=summary[:600],
        url=url,
        published_at=published_at,
        seen_at=now,
        raw_distortion=source.distortion,
        raw_amplification=source.amplification,
        latency_min=source.latency_min,
    )


async def _fetch_rss(client: httpx.AsyncClient, source: NewsSource) -> ParseResult:
    r = await client.get(source.url, timeout=20.0, follow_redirects=True)
    r.raise_for_status()

    # Defensive: some "RSS" endpoints quietly switched to JSON (e.g. old wallst-cn).
    ctype = (r.headers.get("content-type") or "").lower()
    body = r.text
    if "json" in ctype and not body.lstrip().startswith("<"):
        return ParseResult(items=[], raw_count=0, http_status=r.status_code,
                           note=f"expected XML, got {ctype} — source likely retired")

    parsed = feedparser.parse(body)
    if parsed.bozo and not parsed.entries:
        return ParseResult(items=[], raw_count=0, http_status=r.status_code,
                           note=f"feed parse failed: {parsed.get('bozo_exception')}")

    now = datetime.now(timezone.utc)
    entries = parsed.entries[:30]
    out: list[NewsItem] = []
    for entry in entries:
        title = entry.get("title", "").strip()
        summary = entry.get("summary", "").strip() or entry.get("description", "").strip()
        if not _matches_keywords(f"{title}\n{summary}", source.keywords_required, source.keywords_block):
            continue
        url = entry.get("link", "")
        item_id = entry.get("id") or entry.get("guid") or _stable_id(source.id, title, url)
        published_at = now
        if "published_parsed" in entry and entry.published_parsed:
            try:
                published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pass
        out.append(_build_item(source, item_id=item_id, title=title, summary=summary,
                               url=url, published_at=published_at, now=now))
    return ParseResult(items=out, raw_count=len(entries), http_status=r.status_code)


async def _fetch_reddit(client: httpx.AsyncClient, source: NewsSource) -> ParseResult:
    r = await client.get(
        source.url,
        timeout=20.0,
        headers={"User-Agent": "predict_gold/0.1 (dev research)"},
        follow_redirects=True,
    )
    r.raise_for_status()
    data = r.json()

    now = datetime.now(timezone.utc)
    children = data.get("data", {}).get("children", [])
    out: list[NewsItem] = []
    for child in children:
        p = child.get("data", {})
        title = p.get("title", "").strip()
        summary = (p.get("selftext") or "")[:600]
        if not _matches_keywords(f"{title}\n{summary}", source.keywords_required, source.keywords_block):
            continue
        item_id = p.get("id") or _stable_id(source.id, title)
        try:
            published_at = datetime.fromtimestamp(p.get("created_utc", time.time()), tz=timezone.utc)
        except (OSError, ValueError, TypeError):
            published_at = now
        url = "https://reddit.com" + p.get("permalink", "")
        out.append(_build_item(source, item_id=item_id, title=title, summary=summary,
                               url=url, published_at=published_at, now=now))
    return ParseResult(items=out, raw_count=len(children), http_status=r.status_code)


async def _fetch_sina_json(client: httpx.AsyncClient, source: NewsSource) -> ParseResult:
    """新浪财经 roll API — JSON with `result.data[]`."""
    r = await client.get(
        source.url,
        timeout=20.0,
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn/"},
        follow_redirects=True,
    )
    r.raise_for_status()
    data = r.json()
    entries = data.get("result", {}).get("data", []) or []
    now = datetime.now(timezone.utc)
    out: list[NewsItem] = []
    for entry in entries:
        title = (entry.get("title") or "").strip()
        summary = (entry.get("intro") or entry.get("wapsummary") or "").strip()
        if not _matches_keywords(f"{title}\n{summary}", source.keywords_required, source.keywords_block):
            continue
        url = entry.get("url", "")
        item_id = entry.get("docid") or entry.get("oid") or _stable_id(source.id, title, url)
        published_at = now
        ctime = entry.get("ctime") or entry.get("intime")
        if ctime:
            try:
                published_at = datetime.fromtimestamp(int(ctime), tz=timezone.utc)
            except (TypeError, ValueError):
                pass
        out.append(_build_item(source, item_id=item_id, title=title, summary=summary,
                               url=url, published_at=published_at, now=now))
    return ParseResult(items=out, raw_count=len(entries), http_status=r.status_code)


async def _fetch_eastmoney_json(client: httpx.AsyncClient, source: NewsSource) -> ParseResult:
    """东方财富 快讯 — JSON with `news[]`."""
    r = await client.get(
        source.url,
        timeout=20.0,
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://kuaixun.eastmoney.com/"},
        follow_redirects=True,
    )
    r.raise_for_status()
    data = r.json()
    entries = data.get("news", []) or []
    now = datetime.now(timezone.utc)
    out: list[NewsItem] = []
    for entry in entries:
        title = (entry.get("title") or entry.get("simtitle") or "").strip()
        summary = (entry.get("digest") or entry.get("simdigest") or "").strip()
        if not _matches_keywords(f"{title}\n{summary}", source.keywords_required, source.keywords_block):
            continue
        url = entry.get("url_w") or entry.get("url_unique") or entry.get("url_m") or ""
        item_id = entry.get("newsid") or entry.get("id") or _stable_id(source.id, title, url)
        published_at = now
        showtime = entry.get("showtime") or entry.get("ordertime")
        if showtime:
            try:
                published_at = datetime.strptime(showtime, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pass
        out.append(_build_item(source, item_id=item_id, title=title, summary=summary,
                               url=url, published_at=published_at, now=now))
    return ParseResult(items=out, raw_count=len(entries), http_status=r.status_code)


# Jin10 ships a JavaScript file shaped like `var newest = [...];` — we strip the wrapper.
_JIN10_RE = re.compile(r"var\s+newest\s*=\s*(\[.*?\]);?\s*$", re.DOTALL)


async def _fetch_jin10_jsonp(client: httpx.AsyncClient, source: NewsSource) -> ParseResult:
    """金十数据 flash_newest.js — wire-flash stream wrapped in `var newest = [...]`."""
    r = await client.get(
        source.url,
        timeout=20.0,
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.jin10.com/"},
        follow_redirects=True,
    )
    r.raise_for_status()
    text = r.text.strip()
    m = _JIN10_RE.search(text)
    if not m:
        return ParseResult(items=[], raw_count=0, http_status=r.status_code,
                           note="jin10 payload missing `var newest = [...]` wrapper")
    try:
        entries = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        return ParseResult(items=[], raw_count=0, http_status=r.status_code,
                           note=f"jin10 JSON decode failed: {e}")

    now = datetime.now(timezone.utc)
    out: list[NewsItem] = []
    for entry in entries:
        d = entry.get("data", {}) or {}
        title = (d.get("title") or "").strip()
        content = (d.get("content") or "").strip()
        # Jin10 mostly uses `content` for the headline; `title` is often blank.
        if not title:
            title = content[:80]
        summary = content if content != title else ""
        if not _matches_keywords(f"{title}\n{summary}", source.keywords_required, source.keywords_block):
            continue
        item_id = entry.get("id") or _stable_id(source.id, title)
        url = d.get("source_link") or "https://www.jin10.com/"
        published_at = now
        if entry.get("time"):
            try:
                published_at = datetime.strptime(entry["time"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pass
        out.append(_build_item(source, item_id=item_id, title=title, summary=summary,
                               url=url, published_at=published_at, now=now))
    return ParseResult(items=out, raw_count=len(entries), http_status=r.status_code)


_KIND_DISPATCH = {
    "rss": _fetch_rss,
    "nitter_rss": _fetch_rss,
    "reddit_json": _fetch_reddit,
    "sina_json": _fetch_sina_json,
    "eastmoney_json": _fetch_eastmoney_json,
    "jin10_jsonp": _fetch_jin10_jsonp,
}


async def fetch_source(client: httpx.AsyncClient, source: NewsSource) -> ParseResult:
    handler = _KIND_DISPATCH.get(source.kind)
    if handler is None:
        return ParseResult(items=[], raw_count=0, note=f"unsupported kind: {source.kind}")
    return await handler(client, source)


class NewsFetcher:
    """Polls all enabled sources concurrently. Emits new (deduped) items via callback or iterator."""

    def __init__(self, sources: Optional[list[NewsSource]] = None, *, on_item: Optional[Callable[[NewsItem], None]] = None):
        self.sources = sources if sources is not None else all_enabled()
        self.on_item = on_item
        self._seen: set[str] = set()
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(20.0),
            headers={"User-Agent": "predict_gold/0.1"},
        )
        self._stop = asyncio.Event()
        self._last_poll: dict[str, float] = {}
        # Latest health snapshot per source — useful for /health endpoints and tests.
        self.health: dict[str, SourceHealth] = {}

    async def aclose(self):
        await self._client.aclose()

    async def poll_once(self) -> list[NewsItem]:
        """Fetch only sources whose refresh_seconds has elapsed; dedup; return new items.

        Side effect: populates `self.health` with per-source pass/fail metadata.
        """
        now = time.time()
        due_sources = [
            s for s in self.sources
            if now - self._last_poll.get(s.id, 0) >= s.refresh_seconds
        ]
        if not due_sources:
            return []

        async def _fetch_with_timing(src: NewsSource):
            t0 = time.perf_counter()
            try:
                pr = await fetch_source(self._client, src)
                return pr, None, time.perf_counter() - t0
            except Exception as e:  # noqa: BLE001 — we want to surface anything
                return None, e, time.perf_counter() - t0

        results = await asyncio.gather(*[_fetch_with_timing(s) for s in due_sources])
        new_items: list[NewsItem] = []
        for source, (pr, err, elapsed) in zip(due_sources, results):
            self._last_poll[source.id] = now
            if err is not None or pr is None:
                self.health[source.id] = SourceHealth(
                    source_id=source.id, ok=False, items_returned=0,
                    items_kept=0, elapsed_s=elapsed,
                    error=f"{type(err).__name__}: {err}" if err else "no result",
                )
                log.warning("[%s] fetch raised: %s", source.id, err)
                continue

            kept_new = 0
            for item in pr.items:
                fp = item.fingerprint()
                if fp in self._seen:
                    continue
                self._seen.add(fp)
                new_items.append(item)
                kept_new += 1
                if self.on_item:
                    self.on_item(item)

            # `ok` means we got a usable response — even if all items were
            # filtered out by keywords. That's a healthy source returning
            # off-topic content, not a broken source.
            self.health[source.id] = SourceHealth(
                source_id=source.id,
                ok=(pr.note is None or pr.raw_count > 0),
                items_returned=pr.raw_count,
                items_kept=len(pr.items),
                elapsed_s=elapsed,
                error=pr.note,
                http_status=pr.http_status,
            )
            if pr.note:
                log.info("[%s] %s", source.id, pr.note)

        return new_items

    async def run_forever(self, base_interval_seconds: int = 60):
        """Keep polling until aclose. Per-source refresh respects each source's refresh_seconds."""
        while not self._stop.is_set():
            await self.poll_once()
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=base_interval_seconds)
            except asyncio.TimeoutError:
                pass

    def stop(self):
        self._stop.set()
