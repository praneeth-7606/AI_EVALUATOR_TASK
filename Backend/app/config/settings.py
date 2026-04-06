import os
from functools import lru_cache
from dotenv import load_dotenv

from pydantic import BaseModel

load_dotenv()


def _read_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    llm_enabled: bool = False
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3-flash-preview"
    weight_clarity: float = 0.35
    weight_efficiency: float = 0.35
    weight_validation: float = 0.30

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            llm_enabled=_read_bool(os.getenv("LLM_ENABLED"), False),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
            weight_clarity=float(os.getenv("WEIGHT_CLARITY", "0.35")),
            weight_efficiency=float(os.getenv("WEIGHT_EFFICIENCY", "0.35")),
            weight_validation=float(os.getenv("WEIGHT_VALIDATION", "0.30")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()

