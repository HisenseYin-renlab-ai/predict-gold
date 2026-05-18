#!/usr/bin/env python3
"""Generate a small batch of personas (any tier+subtype) to validate quality.

Run:
  python3 scripts/gen_personas.py --subtype T5-FOMO --count 5
  python3 scripts/gen_personas.py --subtype T2-MID-HF --count 3
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.llm import build_provider, ModelTier  # noqa: E402
from backend.llm.personas import PERSONA_TEMPLATES, generate_one  # noqa: E402


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("--subtype", default="T5-FOMO", choices=list(PERSONA_TEMPLATES.keys()))
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--concurrency", type=int, default=5)
    args = p.parse_args()

    spec = PERSONA_TEMPLATES[args.subtype]
    provider = build_provider()

    print(f"\n▶ Generating {args.count} × {args.subtype} ({spec.subtype})")
    print(f"  Provider: {provider.name}  ·  Concurrency: {args.concurrency}\n")

    sem = asyncio.Semaphore(args.concurrency)

    async def one(idx: int):
        async with sem:
            seed_id = f"{args.subtype}-{idx:04d}"
            return await generate_one(provider, spec, seed_id)

    tasks = [one(i) for i in range(args.count)]
    results = await asyncio.gather(*tasks)

    ok = [r for r in results if r is not None]
    print(f"✅ {len(ok)}/{args.count} succeeded\n")
    for r in ok:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        print("─" * 70)

    if hasattr(provider, "aclose"):
        await provider.aclose()


if __name__ == "__main__":
    asyncio.run(main())
