"""LLM provider abstraction.

Swap providers by setting `LLM_MODE` in .env:
  - volcano_ark : Volcano Engine Doubao via OpenAI-compatible API
  - anthropic   : Anthropic API (placeholder; activate when keys available)
  - key_pool    : multi-key pool for high concurrency (Phase 3+)
"""
from .provider import LLMProvider, build_provider, ModelTier  # noqa: F401
