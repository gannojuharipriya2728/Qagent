import pytest
from unittest.mock import patch, AsyncMock
from app.services.agents.requirement_agent import PlannedQuestionSlot
from app.services.agents.retrieval_agent import RAGRetrievalAgent
from app.services.llm.deterministic_provider import DeterministicAcademicProvider


def _make_slot(
    question_number: int = 1,
    unit_number: int = 1,
    bloom_level: str = "Analyze",
    course_outcome: str = "CO3",
    question_type: str = "Long Answer",
    marks: int = 10,
) -> PlannedQuestionSlot:
    return PlannedQuestionSlot(
        slot_index=question_number - 1,
        question_number=question_number,
        section_name="Section A",
        marks=marks,
        unit_number=unit_number,
        course_outcome=course_outcome,
        bloom_level=bloom_level,
        difficulty="Medium",
        question_type=question_type,
        has_sub_questions=False,
        sub_question_parts=None,
    )


def test_retrieval_query_excludes_exam_metadata():
    slot = _make_slot(
        question_number=1,
        unit_number=2,
        bloom_level="Evaluate",
        course_outcome="CO4",
        question_type="Long Answer",
    )
    query = RAGRetrievalAgent.build_retrieval_query(
        slot=slot,
        unit_topics="AVL Trees, Red-Black Trees, B+ Tree Indexing",
    )
    assert "AVL Trees" in query
    assert "B+ Tree Indexing" in query
    assert "Evaluate" not in query
    assert "CO4" not in query
    assert "Long Answer" not in query


def test_retrieval_query_handles_missing_or_empty_unit_topics():
    slot = _make_slot(unit_number=3)
    q_none = RAGRetrievalAgent.build_retrieval_query(slot=slot, unit_topics=None)
    q_empty = RAGRetrievalAgent.build_retrieval_query(slot=slot, unit_topics="   ")
    assert "Unit 3" in q_none and len(q_none.strip()) > 10
    assert "Unit 3" in q_empty and len(q_empty.strip()) > 10


@pytest.mark.asyncio
async def test_chunk_diversification_and_backfill_and_no_cross_request_leakage():
    mock_chunks = [
        {
            "doc_id": f"c_{i}",
            "content": f"Detailed academic explanation of Topic {i} in Unit 1.",
            "similarity_score": 0.95 - i * 0.05,
            "metadata": {
                "file_name": "textbook.pdf",
                "page_number": i,
                "topic": f"Topic {i}",
                "course_id": 101,
                "unit_number": 1,
            },
        }
        for i in range(1, 5)
    ]

    with patch(
        "app.services.agents.retrieval_agent.vector_store.similarity_search",
        new_callable=AsyncMock,
    ) as mock_search:
        mock_search.return_value = mock_chunks

        # Request A: Q1 and Q2 share per-request tracking sets
        used_ids_a = set()
        used_topics_a = set()
        res_q1 = await RAGRetrievalAgent.retrieve_context_for_slot(
            slot=_make_slot(question_number=1, unit_number=1),
            course_id=101,
            unit_topics="Topic 1, Topic 2, Topic 3, Topic 4",
            top_k=2,
            used_chunk_ids=used_ids_a,
            used_topics=used_topics_a,
        )
        res_q2 = await RAGRetrievalAgent.retrieve_context_for_slot(
            slot=_make_slot(question_number=2, unit_number=1),
            course_id=101,
            unit_topics="Topic 1, Topic 2, Topic 3, Topic 4",
            top_k=2,
            used_chunk_ids=used_ids_a,
            used_topics=used_topics_a,
        )

        q1_ids = [d["chunk_id"] for d in res_q1.source_documents]
        q2_ids = [d["chunk_id"] for d in res_q2.source_documents]
        assert q1_ids == ["c_1", "c_2"]
        assert q2_ids == ["c_3", "c_4"]
        assert set(q1_ids).isdisjoint(set(q2_ids))

        # Backfill check: Q3 in the same request still receives top_k=2 chunks when unused exhausted
        res_q3 = await RAGRetrievalAgent.retrieve_context_for_slot(
            slot=_make_slot(question_number=3, unit_number=1),
            course_id=101,
            unit_topics="Topic 1, Topic 2, Topic 3, Topic 4",
            top_k=2,
            used_chunk_ids=used_ids_a,
            used_topics=used_topics_a,
        )
        assert len(res_q3.source_documents) == 2

        # Request B: fresh tracking sets must NOT be affected by Request A
        used_ids_b = set()
        used_topics_b = set()
        res_req_b = await RAGRetrievalAgent.retrieve_context_for_slot(
            slot=_make_slot(question_number=1, unit_number=1),
            course_id=101,
            unit_topics="Topic 1, Topic 2",
            top_k=2,
            used_chunk_ids=used_ids_b,
            used_topics=used_topics_b,
        )
        assert [d["chunk_id"] for d in res_req_b.source_documents] == ["c_1", "c_2"]

        # Verify metadata filtering (course_id & unit_number) was passed
        _, call_kwargs = mock_search.call_args_list[0]
        assert call_kwargs["course_id"] == 101
        assert call_kwargs["unit_number"] == 1


@pytest.mark.asyncio
async def test_deterministic_synthesis_uses_retrieved_statements_and_varies_by_question():
    provider = DeterministicAcademicProvider()
    base_prompt = """
Course: Database Management Systems
Unit: 3
Question Number: {qnum}
Marks: 5
Difficulty: Medium
Target Bloom Level: Understand
Target Course Outcome: CO3
Question Type: Short Answer

RETRIEVED ACADEMIC CONTEXT:
[Source: dbms_notes.pdf | Unit: 3 | Page: 12 | Topic: BCNF, Lossless Join Decomposition]
BCNF eliminates all redundancy caused by functional dependencies where the determinant is not a superkey.
Lossless Join Decomposition guarantees that natural joining decomposed relations never produces spurious tuples.

OUTPUT JSON SCHEMA:
{{"question_text": "..."}}
"""
    res1 = await provider.generate_json(base_prompt.format(qnum=1))
    res2 = await provider.generate_json(base_prompt.format(qnum=2))

    assert res1["insufficient_context"] is False
    assert res2["insufficient_context"] is False
    assert res1["unit"] == 3
    assert res1["course_outcome"] == "CO3"
    assert res1["bloom_level"] == "Understand"
    assert res1["marks"] == 5
    assert res1["question_text"] != res2["question_text"]
    # Should not leak generic metadata labels
    for forbidden in ("Curriculum Syllabus", "Long Answer", "Sub-question Structure"):
        assert forbidden not in res1["question_text"]
        assert forbidden not in res2["question_text"]


@pytest.mark.asyncio
async def test_deterministic_synthesis_explicit_insufficient_context():
    provider = DeterministicAcademicProvider()
    empty_prompt = """
Course: Database Management Systems
Unit: 4
Question Number: 1
Marks: 10
Difficulty: Hard
Target Bloom Level: Analyze
Target Course Outcome: CO4
Question Type: Long Answer

RETRIEVED ACADEMIC CONTEXT:

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res = await provider.generate_json(empty_prompt)
    assert res["insufficient_context"] is True
    assert res["question_text"] == ""
    assert "Insufficient" in res["error"]
    assert res["unit"] == 4
    assert res["course_outcome"] == "CO4"
