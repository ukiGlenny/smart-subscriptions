from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _default_data_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "obligations.json"


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_model: str
    obligations_path: Path
    frankfurter_base_url: str
    request_timeout_seconds: float

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            obligations_path=Path(os.getenv("OBLIGATIONS_PATH", str(_default_data_path()))),
            frankfurter_base_url=os.getenv(
                "FRANKFURTER_BASE_URL", "https://api.frankfurter.app"
            ).rstrip("/"),
            request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "10")),
        )

