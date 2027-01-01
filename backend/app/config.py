"""Core configuration and persistent settings for Radar Lead."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "radar_lead.db"
ENV_PATH = BASE_DIR / ".env"
ROOT_ENV_PATH = BASE_DIR.parents[1] / ".env"

if ROOT_ENV_PATH.exists():
    load_dotenv(ROOT_ENV_PATH)
if ENV_PATH.exists():
    load_dotenv(ENV_PATH, override=True)

DEFAULT_SETTINGS: dict[str, Any] = {
    "llm_provider": os.getenv("LLM_PROVIDER", "gemini"),  # gemini | openai | openai_compatible | none
    "llm_api_key": os.getenv("LLM_API_KEY", ""),
    "llm_model": os.getenv("LLM_MODEL", "gemini-2.5-flash"),
    "llm_base_url": os.getenv("LLM_BASE_URL", ""),
    "serper_api_key": os.getenv("SERPER_API_KEY", ""),
    "google_cse_api_key": os.getenv("GOOGLE_CSE_API_KEY", ""),
    "google_cse_cx": os.getenv("GOOGLE_CSE_CX", ""),
    "neshan_api_key": os.getenv("NESHAN_API_KEY", ""),
    "balad_api_key": os.getenv("BALAD_API_KEY", ""),
    "request_timeout_sec": 18,
    "max_results_per_source": 35,
    "max_concurrency": 4,
    "enable_deep_page_fetch": True,
    "deep_fetch_limit": 20,
    "divar_cookie": "",
    "sheypoor_cookie": "",
    "webhook_url": "",
    "telegram_bot_token": "",
    "telegram_chat_id": "",
}
