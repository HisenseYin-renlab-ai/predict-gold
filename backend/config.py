"""Central config loaded from .env. Single source of truth for runtime knobs."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ─── LLM Provider ──────────────────────────────────────────────
    llm_mode: Literal["volcano_ark", "anthropic", "key_pool"] = "volcano_ark"

    ark_api_key: str = Field(default="", alias="ARK_API_KEY")
    ark_base_url: str = Field(
        default="https://ark.cn-beijing.volces.com/api/v3",
        alias="ARK_BASE_URL",
    )
    ark_model_pro: str = Field(
        default="doubao-1-5-pro-32k-250115", alias="ARK_MODEL_PRO"
    )
    ark_model_lite: str = Field(
        default="doubao-1-5-pro-32k-250115", alias="ARK_MODEL_LITE"
    )
    ark_concurrency: int = 50

    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")

    # ─── Simulation ────────────────────────────────────────────────
    sim_tick_seconds: int = 60
    sim_start_price: float = 3245.0
    sim_initial_agents: int = 30

    # ─── Data sources ──────────────────────────────────────────────
    yfinance_ticker: str = Field(default="GC=F", alias="YFINANCE_TICKER")
    news_refresh_seconds: int = 120

    # ─── Server ────────────────────────────────────────────────────
    backend_port: int = 8000
    ws_path: str = "/ws/state"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
