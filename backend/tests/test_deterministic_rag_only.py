import importlib
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.services.llm.factory import get_llm_provider, get_llm_provider_with_fallback
from app.services.llm.deterministic_provider import DeterministicAcademicProvider
from app.services.llm.syllabus_analyzer import SyllabusAnalyzer


def test_external_llm_modules_removed():
    for module_name in [
        "app.services.llm.openrouter_provider",
        "app.services.llm.nvidia_provider",
        "app.services.llm.ollama_provider",
        "app.services.llm.fallback_provider",
    ]:
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(module_name)


def test_factory_always_returns_deterministic_provider():
    assert isinstance(get_llm_provider(), DeterministicAcademicProvider)
    assert isinstance(get_llm_provider("openrouter"), DeterministicAcademicProvider)
    assert isinstance(get_llm_provider_with_fallback(), DeterministicAcademicProvider)


@pytest.mark.asyncio
async def test_syllabus_analyzer_deterministic_without_llm(monkeypatch):
    def _forbid_network(*args, **kwargs):
        raise AssertionError("External network call attempted during deterministic syllabus analysis")

    monkeypatch.setattr("httpx.AsyncClient.post", _forbid_network)
    monkeypatch.setattr("httpx.AsyncClient.get", _forbid_network)

    sample = """
    Course Code: CS501
    Course Name: Operating Systems
    UNIT - I: Process Management
    Processes, Threads, CPU Scheduling, Synchronization, Deadlocks.
    UNIT - II: Memory Management
    Paging, Segmentation, Virtual Memory, Page Replacement Algorithms.
    CO1: Explain process scheduling and synchronization mechanisms.
    CO2: Apply memory management and page replacement algorithms.
    """
    result = await SyllabusAnalyzer.analyze_syllabus_text(sample)
    assert result["code"] == "CS501"
    assert len(result["units"]) >= 2
    assert len(result["course_outcomes"]) >= 2


@pytest.mark.asyncio
async def test_health_and_removed_llm_debug_routes():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r_health = await client.get("/health")
        assert r_health.status_code == 200
        body = r_health.json()
        assert body["llm_provider"] == "deterministic"
        assert body["generation_engine"] == "deterministic-rag"

        r_ai = await client.get("/api/ai/health")
        assert r_ai.status_code == 200
        assert r_ai.json() == {
            "provider": "deterministic",
            "model": "deterministic-rule-engine",
            "configured": True,
            "reachable": True,
        }

        r_debug = await client.get("/debug/llm-config")
        assert r_debug.status_code == 404
