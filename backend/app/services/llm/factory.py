import logging
from typing import List, Optional, Tuple
from app.core.config import settings
from app.services.llm.base import BaseLLMProvider
from app.services.llm.nvidia_provider import NvidiaProvider
from app.services.llm.openrouter_provider import OpenRouterProvider
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.deterministic_provider import DeterministicAcademicProvider
from app.services.llm.fallback_provider import FallbackLLMProvider

logger = logging.getLogger("qagent.llm.factory")


def _build_single_provider(provider_type: str, model_override: Optional[str] = None) -> BaseLLMProvider:
    if provider_type == "openrouter":
        return OpenRouterProvider(model=model_override) if model_override else OpenRouterProvider()
    if provider_type == "nvidia":
        return NvidiaProvider(model=model_override) if model_override else NvidiaProvider()
    if provider_type == "ollama":
        return OllamaProvider(model=model_override) if model_override else OllamaProvider()
    if provider_type == "deterministic":
        return DeterministicAcademicProvider()
    return OpenRouterProvider(model=model_override) if model_override else OpenRouterProvider()


def get_llm_provider(override_provider: str = None) -> BaseLLMProvider:
    provider_type = (override_provider or settings.LLM_PROVIDER).lower().strip()
    primary = _build_single_provider(provider_type)

    logger.info(
        "LLM_PROVIDER_SELECTED",
        extra={
            "provider": provider_type,
            "model": getattr(primary, "model", "unknown"),
        },
    )
    return primary


def get_llm_provider_with_fallback(override_provider: str = None) -> BaseLLMProvider:
    primary = get_llm_provider(override_provider)
    provider_type = (override_provider or settings.LLM_PROVIDER).lower().strip()
    chain_raw = (settings.LLM_FALLBACK_CHAIN or "").strip() if not override_provider else ""
    if not chain_raw or provider_type == "deterministic":
        return primary

    candidates: List[Tuple[str, BaseLLMProvider]] = [
        (f"{provider_type}:{getattr(primary, 'model', 'default')}", primary)
    ]
    for entry in chain_raw.split(","):
        item = entry.strip()
        if not item:
            continue
        if ":" in item:
            p_name, p_model = item.split(":", 1)
            p_name = p_name.strip().lower()
            p_model = p_model.strip()
        else:
            p_name, p_model = item.lower(), None

        if p_name == "deterministic":
            continue
        try:
            inst = _build_single_provider(p_name, p_model or None)
            candidates.append((f"{p_name}:{getattr(inst, 'model', 'default')}", inst))
        except Exception as exc:
            logger.debug("Skipping fallback LLM %s (%s)", item, exc)

    if len(candidates) == 1:
        return primary
    return FallbackLLMProvider(candidates)
