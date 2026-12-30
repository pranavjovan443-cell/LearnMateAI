import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


_BACKEND_ENV = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")


class Settings(BaseSettings):
    PROJECT_NAME: str = "LEARNMATE AI"
    TAGLINE: str = "Your Personal Intelligent Learning Ecosystem"
    VERSION: str = "2.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")  # development | production
    API_V1_STR: str = "/api/v1"
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # Security & Tokens
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-this-secret-key-in-production-learnmate-ai-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 2)))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "14"))
    PASSWORD_RESET_EXPIRE_MINUTES: int = int(os.getenv("PASSWORD_RESET_EXPIRE_MINUTES", "30"))

    # Database & Caching
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./learning_assistant.db")
    REDIS_URL: Optional[str] = os.getenv("REDIS_URL", None)

    # AI Providers & Model Abstraction Layer
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "auto")  # auto | openai | gemini | custom | local
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", None)
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", None)
    CUSTOM_LLM_BASE_URL: Optional[str] = os.getenv("CUSTOM_LLM_BASE_URL", None)
    CUSTOM_LLM_API_KEY: Optional[str] = os.getenv("CUSTOM_LLM_API_KEY", None)
    CUSTOM_LLM_MODEL: str = os.getenv("CUSTOM_LLM_MODEL", "llama3.2")

    # Tiered model selection: fast for simple queries, reasoning for complex problems
    AI_MODEL: str = os.getenv("AI_MODEL", "gpt-4o-mini")
    AI_REASONING_MODEL: str = os.getenv("AI_REASONING_MODEL", "gpt-4o")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    GEMINI_REASONING_MODEL: str = os.getenv("GEMINI_REASONING_MODEL", "gemini-3-flash-preview")

    AI_TIMEOUT_SECONDS: float = float(os.getenv("AI_TIMEOUT_SECONDS", "30.0"))
    AI_MAX_RETRIES: int = int(os.getenv("AI_MAX_RETRIES", "2"))
    AI_CONTEXT_WINDOW_MSGS: int = int(os.getenv("AI_CONTEXT_WINDOW_MSGS", "12"))
    AI_REQUESTS_PER_MINUTE: int = int(os.getenv("AI_REQUESTS_PER_MINUTE", "40"))

    # SMTP Email Delivery (optional; used for password reset emails in production)
    SMTP_HOST: Optional[str] = os.getenv("SMTP_HOST", None)
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: Optional[str] = os.getenv("SMTP_USER", None)
    SMTP_PASSWORD: Optional[str] = os.getenv("SMTP_PASSWORD", None)
    SMTP_FROM: str = os.getenv("SMTP_FROM", "noreply@learnmate.ai")

    # Rate Limiting & Uploads
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "180"))
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "15"))

    # Code Execution Sandbox (local_isolated | judge0)
    SANDBOX_MODE: str = os.getenv("SANDBOX_MODE", "local_isolated")
    JUDGE0_URL: Optional[str] = os.getenv("JUDGE0_URL", None)
    JUDGE0_API_KEY: Optional[str] = os.getenv("JUDGE0_API_KEY", None)
    CODE_EXEC_TIMEOUT_SECONDS: int = int(os.getenv("CODE_EXEC_TIMEOUT_SECONDS", "5"))
    CODE_EXEC_MAX_OUTPUT_CHARS: int = int(os.getenv("CODE_EXEC_MAX_OUTPUT_CHARS", "16000"))

    # CORS — reads comma-separated origins from CORS_ORIGINS env var + always includes FRONTEND_URL
    CORS_ORIGINS_RAW: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    )

    @property
    def CORS_ORIGINS(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.CORS_ORIGINS_RAW.split(",") if o.strip()]
        fe = (self.FRONTEND_URL or "").strip().rstrip("/")
        if fe and fe not in origins:
            origins.append(fe)
        return origins

    model_config = SettingsConfigDict(case_sensitive=True, env_file=_BACKEND_ENV, extra="ignore")


settings = Settings()
