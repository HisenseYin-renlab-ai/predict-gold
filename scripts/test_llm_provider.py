"""Smoke-test the live LLMProvider against whatever is configured in .env.

Exercises both ModelTier.PRO and ModelTier.LITE, plus a small concurrency burst,
so we know the provider works end-to-end (not just curl auth).
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.llm.provider import ModelTier, build_provider  # noqa: E402


async def ping(provider, tier: ModelTier, label: str) -> None:
    t0 = time.perf_counter()
    try:
        r = await provider.complete(
            system="You are a terse status probe. Reply with one short sentence only.",
            user=f"Confirm you are alive. Tier: {tier.value}. Say 'OK from {tier.value}'.",
            model_tier=tier,
            max_tokens=64,
            temperature=0.2,
        )
    except Exception as e:  # noqa: BLE001
        print(f"[{label:5}]  FAIL  ({time.perf_counter()-t0:.2f}s)  {type(e).__name__}: {e}")
        return
    print(
        f"[{label:5}]  OK  {r.elapsed_s:.2f}s  "
        f"model={r.model}  tokens={r.prompt_tokens}->{r.completion_tokens}"
    )
    print(f"        content: {r.content.strip()[:200]}")


async def burst(provider, n: int) -> None:
    print(f"\n--- concurrency burst: {n} parallel LITE calls ---")
    t0 = time.perf_counter()
    results = await asyncio.gather(
        *[
            provider.complete(
                system="Reply with a single integer.",
                user=f"What is {i}+{i}?",
                model_tier=ModelTier.LITE,
                max_tokens=16,
                temperature=0.0,
            )
            for i in range(n)
        ],
        return_exceptions=True,
    )
    ok = sum(1 for r in results if not isinstance(r, Exception))
    fail = n - ok
    print(f"burst done in {time.perf_counter()-t0:.2f}s  ok={ok}  fail={fail}")
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            print(f"  [{i}] {type(r).__name__}: {str(r)[:160]}")


async def main() -> None:
    provider = build_provider()
    print(f"provider: {provider.name}")
    print(f"models:   pro={provider.models[ModelTier.PRO]}  "
          f"lite={provider.models[ModelTier.LITE]}")
    print(f"base_url: {provider.base_url}")
    print()

    await ping(provider, ModelTier.PRO, "PRO")
    await ping(provider, ModelTier.LITE, "LITE")
    await burst(provider, 5)

    await provider.aclose()


if __name__ == "__main__":
    asyncio.run(main())
