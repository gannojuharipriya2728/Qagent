from fastapi import APIRouter

router = APIRouter(prefix="/ai", tags=["RAG Engine Health"])


@router.get("/health")
async def get_ai_health():
    """
    Diagnostic health check for the deterministic RAG synthesis engine.
    Operates 100% locally with zero external LLM or API dependencies.
    """
    return {
        "provider": "deterministic",
        "model": "deterministic-rule-engine",
        "configured": True,
        "reachable": True,
    }
