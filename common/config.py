"""Shared settings for every HoneyHarvest service.

Values come from environment variables. When running outside Docker, a .env
file in the project root is loaded first (Docker Compose passes the same
variables in through `env_file`).
"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

VALID_PROVIDERS = {"ollama", "gemini", "groq"}
VALID_CROPS = {"tomato", "rice", "wheat"}


@dataclass(frozen=True)
class Settings:
    mqtt_host: str
    mqtt_port: int
    llm_provider: str
    llm_model: str
    ollama_url: str
    gemini_api_key: str
    groq_api_key: str
    db_path: str
    round_mode: int
    sim_speed: int
    crop: str


def load_settings() -> Settings:
    s = Settings(
        mqtt_host=os.getenv("MQTT_HOST", "broker"),
        mqtt_port=int(os.getenv("MQTT_PORT", "1883")),
        llm_provider=os.getenv("LLM_PROVIDER", "ollama").lower(),
        llm_model=os.getenv("LLM_MODEL", "llama3.2:3b"),
        ollama_url=os.getenv("OLLAMA_URL", "http://ollama:11434"),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        db_path=os.getenv("DB_PATH", str(PROJECT_ROOT / "data" / "honeyharvest.db")),
        round_mode=int(os.getenv("ROUND_MODE", "1")),
        sim_speed=int(os.getenv("SIM_SPEED", "60")),
        crop=os.getenv("CROP", "tomato").lower(),
    )
    _validate(s)
    return s


def _validate(s: Settings) -> None:
    if s.llm_provider not in VALID_PROVIDERS:
        raise ValueError(f"LLM_PROVIDER must be one of {sorted(VALID_PROVIDERS)}, got {s.llm_provider!r}")
    if s.round_mode not in (1, 2, 3):
        raise ValueError(f"ROUND_MODE must be 1, 2 or 3, got {s.round_mode}")
    if s.crop not in VALID_CROPS:
        raise ValueError(f"CROP must be one of {sorted(VALID_CROPS)}, got {s.crop!r}")
    if s.sim_speed <= 0:
        raise ValueError("SIM_SPEED must be positive")
    if s.llm_provider == "gemini" and not s.gemini_api_key:
        raise ValueError("LLM_PROVIDER=gemini needs GEMINI_API_KEY")
    if s.llm_provider == "groq" and not s.groq_api_key:
        raise ValueError("LLM_PROVIDER=groq needs GROQ_API_KEY")


if __name__ == "__main__":
    # Quick check: python -m common.config
    for k, v in vars(load_settings()).items():
        shown = "***" if "key" in k and v else v
        print(f"{k:16} {shown}")
