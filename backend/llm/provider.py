"""LLM provider abstraction with per-provider concurrency control.

Design:
- Every agent calls `provider.complete(system, user, model_tier)` uniformly.
- Model selection happens via `ModelTier` enum (PRO / LITE), not raw model id —
  this lets us swap providers (Doubao ↔ Claude ↔ DeepSeek) without touching agents.
- Concurrency is enforced via per-provider semaphore so we never overwhelm the API.
"""
from __future__ import annotations

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from ..config import settings

log = logging.getLogger(__name__)


class ModelTier(str, Enum):
    """Logical model tier — provider maps to actual model id."""

    PRO = "pro"     # high-quality decisions: institutions, KOLs, central banks
    LITE = "lite"   # lightweight: retail decisions, bulk persona generation


@dataclass
class LLMResponse:
    content: str
    elapsed_s: float
    prompt_tokens: int
    completion_tokens: int
    model: str


class LLMError(Exception):
    pass


class LLMProvider(ABC):
    """Abstract LLM provider — all agents talk to this interface."""

    name: str = "abstract"

    def __init__(self, max_concurrency: int):
        self._sem = asyncio.Semaphore(max_concurrency)

    @abstractmethod
    async def complete(
        self,
        *,
        system: str,
        user: str,
        model_tier: ModelTier = ModelTier.PRO,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LLMResponse: ...


# ─────────────────────────────────────────────────────────────────────────
#  Volcano ARK — OpenAI-compatible (Doubao / DeepSeek / etc.)
# ─────────────────────────────────────────────────────────────────────────
class VolcanoArkProvider(LLMProvider):
    name = "volcano_ark"

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model_pro: str,
        model_lite: str,
        max_concurrency: int = 50,
    ):
        super().__init__(max_concurrency)
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.models = {ModelTier.PRO: model_pro, ModelTier.LITE: model_lite}
        # Single shared client — keeps connections warm.
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0),
            limits=httpx.Limits(max_connections=max_concurrency + 10),
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, LLMError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    async def complete(
        self,
        *,
        system: str,
        user: str,
        model_tier: ModelTier = ModelTier.PRO,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LLMResponse:
        model = self.models[model_tier]
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        # Claude-via-Volcano-Coding-Plan rejects OpenAI's response_format.
        # The prompt already instructs JSON output + we parse defensively, so
        # we skip this field entirely (Claude returns JSON when asked).
        # Doubao supports it but we don't use Doubao anymore.

        async with self._sem:
            import time
            t0 = time.perf_counter()
            try:
                resp = await self._client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
            except httpx.HTTPError as e:
                log.warning("ARK request failed: %s", e)
                raise

            elapsed = time.perf_counter() - t0

            if resp.status_code != 200:
                raise LLMError(
                    f"ARK API {resp.status_code}: {resp.text[:300]}"
                )

            body = resp.json()
            try:
                content = body["choices"][0]["message"]["content"]
                usage = body.get("usage", {})
                return LLMResponse(
                    content=content,
                    elapsed_s=elapsed,
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    model=body.get("model", model),
                )
            except (KeyError, IndexError) as e:
                raise LLMError(f"Unexpected ARK response shape: {body}") from e


# ─────────────────────────────────────────────────────────────────────────
#  Anthropic — placeholder (activate when keys are available)
# ─────────────────────────────────────────────────────────────────────────
class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str, max_concurrency: int = 50):
        super().__init__(max_concurrency)
        self.api_key = api_key
        # Lazy import to keep dep optional.
        from anthropic import AsyncAnthropic  # type: ignore
        self._client = AsyncAnthropic(api_key=api_key)
        self.models = {
            ModelTier.PRO: "claude-sonnet-4-6",
            ModelTier.LITE: "claude-haiku-4-5-20251001",
        }

    async def complete(
        self,
        *,
        system: str,
        user: str,
        model_tier: ModelTier = ModelTier.PRO,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LLMResponse:
        async with self._sem:
            import time
            t0 = time.perf_counter()
            resp = await self._client.messages.create(
                model=self.models[model_tier],
                system=system,
                messages=[{"role": "user", "content": user}],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            elapsed = time.perf_counter() - t0
            content = resp.content[0].text  # type: ignore
            usage = resp.usage  # type: ignore
            return LLMResponse(
                content=content,
                elapsed_s=elapsed,
                prompt_tokens=usage.input_tokens,
                completion_tokens=usage.output_tokens,
                model=self.models[model_tier].value,
            )


# ─────────────────────────────────────────────────────────────────────────
#  Factory
# ─────────────────────────────────────────────────────────────────────────
def build_provider() -> LLMProvider:
    """Build the active provider from settings."""
    mode = settings.llm_mode
    if mode == "volcano_ark":
        if not settings.ark_api_key:
            raise RuntimeError("ARK_API_KEY missing in .env")
        return VolcanoArkProvider(
            api_key=settings.ark_api_key,
            base_url=settings.ark_base_url,
            model_pro=settings.ark_model_pro,
            model_lite=settings.ark_model_lite,
            max_concurrency=settings.ark_concurrency,
        )
    if mode == "anthropic":
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY missing in .env")
        return AnthropicProvider(api_key=settings.anthropic_api_key)
    raise NotImplementedError(f"LLM_MODE={mode} not yet implemented")
