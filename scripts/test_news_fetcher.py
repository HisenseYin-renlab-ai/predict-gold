#!/usr/bin/env python3
"""Quick test: poll all enabled news sources once, print per-source health and what we got.

Run: .venv/bin/python3 scripts/test_news_fetcher.py
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.news import NewsFetcher  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def _print_health_table(fetcher: NewsFetcher) -> int:
    """Returns count of failed sources."""
    sources_by_id = {s.id: s for s in fetcher.sources}
    print("\n┌─ Per-source health ─────────────────────────────────────────────────────────┐")
    print(f"  {'source':<24} {'ch':<11} {'status':<5} {'time':>6}  raw → kept   note")
    print("  " + "─" * 78)
    fails = 0
    for sid in sorted(fetcher.health):
        h = fetcher.health[sid]
        src = sources_by_id.get(sid)
        ch = src.channel_id if src else "?"
        status = "OK" if h.ok else "FAIL"
        if not h.ok:
            fails += 1
        note = h.error or ""
        if len(note) > 30:
            note = note[:27] + "..."
        print(
            f"  {sid:<24} {ch:<11} {status:<5} {h.elapsed_s:>5.2f}s"
            f"  {h.items_returned:>3} → {h.items_kept:<3}   {note}"
        )
    print("└─────────────────────────────────────────────────────────────────────────────┘")
    return fails


async def main():
    fetcher = NewsFetcher()
    print(f"\n▶ Polling {len(fetcher.sources)} sources once...")
    print("─" * 78)
    items = await fetcher.poll_once()

    fails = _print_health_table(fetcher)
    print(f"\n✅ Got {len(items)} fresh, gold-relevant news items "
          f"({len(fetcher.sources) - fails}/{len(fetcher.sources)} sources healthy).\n")

    # Group by channel for display
    by_ch: dict[str, list] = {}
    for it in items:
        by_ch.setdefault(it.channel_id, []).append(it)

    for ch, lst in sorted(by_ch.items()):
        print(f"━━━ {ch}  ({len(lst)} items) ━━━")
        for it in lst[:3]:
            print(f"\n  📰 [{it.source_id}]  {it.title[:90]}")
            if it.summary:
                print(f"      {it.summary[:160]}{'...' if len(it.summary) > 160 else ''}")
            print(f"      published: {it.published_at.isoformat(timespec='minutes')}"
                  f"  ·  latency {it.latency_min}m / distortion {it.raw_distortion}")
        if len(lst) > 3:
            print(f"\n  … and {len(lst) - 3} more in this channel")
        print()

    await fetcher.aclose()
    sys.exit(0 if fails == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
