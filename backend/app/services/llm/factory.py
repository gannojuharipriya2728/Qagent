from typing import Optional
from app.services.llm.base import BaseLLMProvider
from app.services.llm.deterministic_provider import DeterministicAcademicProvider


def get_llm_provider(
    override_provider: Optional[str] = None,
    override_model: Optional[str] = None,
) -> BaseLLMProvider:
    """
    Returns the self-contained deterministic RAG synthesis engine.
    External LLM providers have been completely removed.
    """
    return DeterministicAcademicProvider()


def get_llm_provider_with_fallback(override_provider: Optional[str] = None) -> BaseLLMProvider:
    """
    Returns the deterministic RAG synthesis engine without external fallback chains.
    """
    return DeterministicAcademicProvider()
