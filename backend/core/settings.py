import os
from enum import Enum
from pathlib import Path
from typing import ClassVar, Dict, List

from dotenv import load_dotenv
from pydantic import ConfigDict
from pydantic_settings import BaseSettings

# This file lives at backend/core/settings.py → parent.parent is the backend/ dir,
# so we load backend/.env regardless of the current working directory.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=_BACKEND_DIR / ".env")


class LLMProvider(str, Enum):
    """LLM providers the platform can use. Bedrock is the default; the others let
    you switch models later without changing application code.

    Note: Claude is reached via the `bedrock` provider (Claude + Nova run on AWS
    Bedrock). There is no separate direct-Anthropic provider by design."""
    BEDROCK = "bedrock"      # default / primary (Claude + Nova via AWS)
    OPENAI = "openai"
    GEMINI = "gemini"
    GROQ = "groq"
    OLLAMA = "ollama"        # local models


class Settings(BaseSettings):
    """Application configuration."""

    # ===============================
    # App / CORS
    # ===============================
    APP_NAME: str = os.getenv("APP_NAME", "Agentic Workflow Platform")
    APP_VERSION: str = os.getenv("APP_VERSION", "0.1.0")
    CORS_ORIGINS_RAW: str = os.getenv("CORS_ORIGINS", "*")

    # ===============================
    # MongoDB (collections used by this platform)
    # ===============================
    MONGO_URL: str = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    DB_NAME: str = os.getenv("DB_NAME", "agentic_workflow")
    WORKFLOWS_COLLECTION: str = os.getenv("WORKFLOWS_COLLECTION", "workflows")
    EXECUTIONS_COLLECTION: str = os.getenv("EXECUTIONS_COLLECTION", "executions")
    DEFINITIONS_COLLECTION: str = os.getenv("DEFINITIONS_COLLECTION", "definitions")

    # ===============================
    # LLM provider selection (switchable)
    # ===============================
    # The active provider. Change this (or the LLM_PROVIDER env var) to switch.
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", LLMProvider.BEDROCK.value)

    # Provider credentials — only the ACTIVE provider's are required.
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    # Default chat + embedding model per provider. Individual AI / Chat Model nodes
    # can override their own model; these are the per-provider fallbacks.
    PROVIDER_MODELS: ClassVar[Dict[str, Dict[str, str]]] = {
        "bedrock": {
            "chat": os.getenv("BEDROCK_CHAT_MODEL", "amazon.nova-pro-v1:0"),
            "embedding": os.getenv("BEDROCK_EMBEDDING_MODEL", "amazon.titan-embed-text-v2:0"),
        },
        "openai": {
            "chat": os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
            "embedding": os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        },
        "gemini": {
            "chat": os.getenv("GEMINI_CHAT_MODEL", "gemini-1.5-pro"),
            "embedding": os.getenv("GEMINI_EMBEDDING_MODEL", "models/embedding-001"),
        },
        "groq": {
            "chat": os.getenv("GROQ_CHAT_MODEL", "llama3-70b-8192"),
            "embedding": "",  # use another provider for embeddings
        },
        "ollama": {
            "chat": os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:14b"),
            "embedding": os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text:latest"),
        },
    }

    # ===============================
    # AWS Bedrock (the default provider — powers the AI Agent / LLM nodes)
    # ===============================
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    # Named Bedrock model IDs surfaced in the AI Agent node dropdown.
    # Claude on Bedrock in us-east-1 is reached via a cross-region inference
    # profile (the `us.` prefix). These are defaults; the node config can
    # override per node, and account model-access still governs what actually runs.
    BEDROCK_CLAUDE_MODEL_ID: str = os.getenv(
        "BEDROCK_CLAUDE_MODEL_ID", "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
    )
    BEDROCK_NOVA_MODEL_ID: str = os.getenv("BEDROCK_NOVA_MODEL_ID", "amazon.nova-pro-v1:0")
    BEDROCK_MAX_RETRIES: int = int(os.getenv("BEDROCK_MAX_RETRIES", "3"))
    BEDROCK_RETRY_BASE_DELAY_SEC: float = float(os.getenv("BEDROCK_RETRY_BASE_DELAY_SEC", "1.0"))

    # ===============================
    # Timeouts (seconds)
    # ===============================
    LLM_REQUEST_TIMEOUT: int = int(os.getenv("LLM_REQUEST_TIMEOUT", "120"))
    WORKFLOW_TIMEOUT: int = int(os.getenv("WORKFLOW_TIMEOUT", "300"))
    CONNECTION_TIMEOUT: int = int(os.getenv("CONNECTION_TIMEOUT", "10"))

    # ===============================
    # Logging
    # ===============================
    LOG_DIR: str = os.getenv("LOG_DIR", "./logs/")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ===============================
    # Auth / JWT — placeholders, unused until Phase 15
    # ===============================
    JWT_SECRET: str = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # ===============================
    # Derived / helpers
    # ===============================
    @property
    def cors_origins(self) -> List[str]:
        """CORS origins as a list (from the comma-separated raw value)."""
        raw = self.CORS_ORIGINS_RAW.strip()
        if not raw:
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def active_models(self) -> Dict[str, str]:
        """Chat/embedding model names for the currently-selected LLM provider."""
        return self.PROVIDER_MODELS.get(self.LLM_PROVIDER, self.PROVIDER_MODELS["bedrock"])

    def validate_llm(self) -> None:
        """Ensure the ACTIVE provider's credentials are present. Call before an LLM node runs."""
        p = self.LLM_PROVIDER
        if p == LLMProvider.BEDROCK.value and not (self.AWS_ACCESS_KEY_ID and self.AWS_SECRET_ACCESS_KEY):
            raise ValueError("AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are required for Bedrock.")
        if p == LLMProvider.OPENAI.value and not self.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for OpenAI.")
        if p == LLMProvider.GEMINI.value and not self.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is required for Gemini.")
        if p == LLMProvider.GROQ.value and not self.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is required for Groq.")
        # ollama runs locally — no key needed.

    model_config = ConfigDict(extra="ignore", validate_assignment=True)


# Single shared instance — import this everywhere.
try:
    settings = Settings()
except Exception as e:  # pragma: no cover
    raise RuntimeError(f"Failed to initialize application settings: {e}")
