#!/usr/bin/env python3
"""Batch-generate all 1992 personas to disk (configs/agents/personas/).

For each subtype in ROSTER_DISTRIBUTION, generate N unique personas via LLM.
Skips subtypes that already have N files saved.
Concurrency-controlled. Saves progress as it goes — safe to interrupt + resume.

Run: .venv/bin/python3 scripts/gen_all_personas.py [--concurrency 30] [--subtype T5-FOMO]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.agents.persona_specs import (  # noqa: E402
    ALL_PERSONA_SPECS,
    ROSTER_DISTRIBUTION,
)
from backend.config import PROJECT_ROOT  # noqa: E402
from backend.llm import build_provider  # noqa: E402
from backend.llm.personas import generate_one  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("gen_all_personas")

PERSONAS_DIR = PROJECT_ROOT / "configs" / "agents" / "personas"


async def gen_one_to_disk(provider, subtype_key, idx, sem):
    """Generate one persona and save to disk. Skips if file exists."""
    spec = ALL_PERSONA_SPECS[subtype_key]
    sub_dir = PERSONAS_DIR / subtype_key
    sub_dir.mkdir(parents=True, exist_ok=True)
    out_path = sub_dir / f"{idx:04d}.json"
    if out_path.exists():
        return "skip"
    seed_id = f"{subtype_key}-{idx:04d}"
    async with sem:
        data = await generate_one(provider, spec, seed_id)
        if data is None:
            return "fail"
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2))
        return "ok"


async def gen_subtype(provider, subtype_key, target_count, sem) -> tuple[int, int, int]:
    """Generate target_count personas of one subtype. Returns (ok, skip, fail)."""
    tasks = [gen_one_to_disk(provider, subtype_key, i, sem) for i in range(target_count)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    ok = sum(1 for r in results if r == "ok")
    skip = sum(1 for r in results if r == "skip")
    fail = sum(1 for r in results if r == "fail" or isinstance(r, Exception))
    return ok, skip, fail


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency", type=int, default=30)
    ap.add_argument("--subtype", default=None, help="If set, only generate this subtype")
    ap.add_argument("--limit-per-subtype", type=int, default=None, help="Cap per subtype for fast smoke test")
    args = ap.parse_args()

    provider = build_provider()
    sem = asyncio.Semaphore(args.concurrency)

    subtypes = [args.subtype] if args.subtype else list(ROSTER_DISTRIBUTION.keys())
    total_target = 0
    grand = {"ok": 0, "skip": 0, "fail": 0}

    print(f"\n▶ Provider: {provider.name}  ·  Concurrency: {args.concurrency}")
    print(f"  Output dir: {PERSONAS_DIR}\n")

    for sk in subtypes:
        n = ROSTER_DISTRIBUTION.get(sk, 0)
        if args.limit_per_subtype:
            n = min(n, args.limit_per_subtype)
        if n == 0:
            continue
        total_target += n
        log.info("──── %s · target=%d ────", sk, n)
        ok, skip, fail = await gen_subtype(provider, sk, n, sem)
        grand["ok"] += ok
        grand["skip"] += skip
        grand["fail"] += fail
        log.info("  → %s: ok=%d skip=%d fail=%d", sk, ok, skip, fail)

    print(f"\n══ Summary ══════════════════════════════════════════════")
    print(f"  target: {total_target}")
    print(f"     ok: {grand['ok']}    skip(existing): {grand['skip']}    fail: {grand['fail']}")
    print(f"══════════════════════════════════════════════════════════\n")

    if hasattr(provider, "aclose"):
        await provider.aclose()


if __name__ == "__main__":
    asyncio.run(main())
