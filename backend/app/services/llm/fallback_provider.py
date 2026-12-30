import logging
from typing import Any, Dict, List, Optional, Tuple
from app.services.llm.base import BaseLLMProvider

logger = logging.getLogger("qagent.llm.fallback")


class FallbackLLMProvider(BaseLLMProvider):
    """
    Tries a primary LLM provider and, on failure (timeout, rate limit, or error),
    automatically falls back through an ordered list of (name, provider) candidates.
    """

    def __init__(self, candidates: List[Tuple[str, BaseLLMProvider]]):
        if not candidates:
            raise ValueError("FallbackLLMProvider requires at least one provider candidate.")
        self.candidates = candidates
        self.provider_name = candidates[0][0]
        self.model = getattr(candidates[0][1], "model", "fallback-chain")

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        errors: List[str] = []
        for label, provider in self.candidates:
            try:
                return await provider.generate_text(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    **kwargs,
                )
            except Exception as exc:
                logger.warning("LLM candidate %s failed (generate_text): %s", label, exc)
                errors.append(f"{label}: {exc}")
        raise RuntimeError("All LLM providers in chain failed -> " + " | ".join(errors))

    async def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        errors: List[str] = []
        for label, provider in self.candidates:
            try:
                return await provider.generate_json(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    **kwargs,
                )
            except Exception as exc:
                logger.warning("LLM candidate %s failed (generate_json): %s", label, exc)
                errors.append(f"{label}: {exc}")
        raise RuntimeError("All LLM providers in chain failed -> " + " | ".join(errors))

    async def check_health(self) -> bool:
        for _, provider in self.candidates:
            try:
                if await provider.check_health():
                    return True
            except Exception:
                continue
        return False
