"""Optional Groq integration for future insight or categorization features.

This Phase 0 module intentionally performs no external calls and contains no
financial data handling. It will be enabled by setting GROQ_API_KEY and
GROQ_ENABLED=true in the local environment.
"""

from groq import Groq

from ..config import settings


def create_groq_client() -> Groq | None:
    if not settings.groq_enabled:
        return None
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is required when Groq is enabled")
    return Groq(api_key=settings.groq_api_key)
