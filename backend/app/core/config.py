"""Centralized configuration for UZHAVAN360 backend services."""
from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env files."""

    APP_NAME: str = "UZHAVAN360"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "dev-only-change-this-secret-key-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DEMO_AUTH_ENABLED: bool = True
    DEMO_DATA_AUTO_SEED: bool = True

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    # Database (SQLite default; PostgreSQL/Supabase ready via DATABASE_URL)
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'uzhavan360.db').as_posix()}"

    # Supabase Project Integration (loaded from environment variables)
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SECRET_KEY: str = ""
    SUPABASE_AUTH_ENABLED: bool = False

    # Core NLP Engine (Qwen/Qwen3-8B via OpenAI-compatible API)
    NLP_PROVIDER: str = "demo_rule_fallback"
    NLP_BASE_URL: str = ""
    NLP_MODEL: str = "Qwen/Qwen3-8B"
    NLP_API_KEY: str = ""
    NLP_TIMEOUT_SECONDS: int = 30
    NLP_SERVICE_URL: str = ""
    NLP_HIGH_CONFIDENCE_THRESHOLD: float = 0.80
    NLP_MEDIUM_CONFIDENCE_THRESHOLD: float = 0.55

    # ASR (Candidate: lemuralabs/tamil-asr-qwen3)
    ASR_PROVIDER: str = "browser_fallback"
    ASR_MODEL: str = "lemuralabs/tamil-asr-qwen3"
    ASR_BASE_URL: str = ""
    ASR_API_KEY: str = ""

    # TTS (Candidate: sulabhkatiyar/indic-tiny-tts-tamil)
    TTS_PROVIDER: str = "browser_fallback"
    TTS_MODEL: str = "sulabhkatiyar/indic-tiny-tts-tamil"
    TTS_BASE_URL: str = ""
    TTS_API_KEY: str = ""

    # V-LINK Remote Sync
    REMOTE_SYNC_URL: str = ""
    REMOTE_SYNC_API_KEY: str = ""

    # Payment Provider
    PAYMENT_PROVIDER: str = "tracking_only"

    # Telephony / Voice IVR & Missed Call Provider (simulator_local | twilio | exotel | ozonetel | knowlarity)
    TELEPHONY_PROVIDER: str = "simulator_local"
    TELEPHONY_ACCOUNT_SID: str = ""
    TELEPHONY_AUTH_TOKEN: str = ""
    TELEPHONY_WEBHOOK_SECRET: str = ""
    TELEPHONY_HELPLINE_NUMBER: str = "+91-4362-200360"
    TELEPHONY_MISSED_CALL_NUMBER: str = "+91-4362-200361"
    IVR_SESSION_TIMEOUT_SECONDS: int = 1800
    IVR_PIN_MAX_ATTEMPTS: int = 5

    # SMS Notification Provider (simulator_local | twilio | msg91 | kaleyra | gupshup | textlocal)
    SMS_PROVIDER: str = "simulator_local"
    SMS_API_KEY: str = ""
    SMS_SENDER_ID: str = "UZHVAN"

    # Security limits
    MAX_REQUEST_BODY_BYTES: int = 2_097_152  # 2 MB
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_live_nlp_configured(self) -> bool:
        return (
            self.NLP_PROVIDER.lower() in {"openai", "openai_compatible", "vllm", "together", "huggingface"}
            and bool(self.NLP_BASE_URL.strip())
        )

    @property
    def is_live_asr_configured(self) -> bool:
        return self.ASR_PROVIDER.lower() not in {"", "browser_fallback", "none"} and bool(
            self.ASR_BASE_URL.strip()
        )

    @property
    def is_live_tts_configured(self) -> bool:
        return self.TTS_PROVIDER.lower() not in {"", "browser_fallback", "none"} and bool(
            self.TTS_BASE_URL.strip()
        )

    @property
    def is_remote_sync_configured(self) -> bool:
        return bool(self.REMOTE_SYNC_URL.strip()) or not self.DATABASE_URL.startswith("sqlite")

    @property
    def is_live_telephony_configured(self) -> bool:
        return (
            self.TELEPHONY_PROVIDER.lower() not in {"", "simulator_local", "none", "unconfigured"}
            and bool(self.TELEPHONY_ACCOUNT_SID.strip())
            and bool(self.TELEPHONY_AUTH_TOKEN.strip())
        )

    @property
    def is_live_sms_configured(self) -> bool:
        return (
            self.SMS_PROVIDER.lower() not in {"", "simulator_local", "none", "unconfigured"}
            and bool(self.SMS_API_KEY.strip())
        )

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL.strip()) and bool(
            self.SUPABASE_SECRET_KEY.strip() or self.SUPABASE_PUBLISHABLE_KEY.strip()
        )

    @property
    def is_postgres_configured(self) -> bool:
        return self.DATABASE_URL.strip().lower().startswith(("postgresql://", "postgresql+psycopg://"))


@lru_cache()
def get_settings() -> Settings:
    return Settings()
