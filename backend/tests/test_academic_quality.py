import pytest
from app.services.rag.document_processor import DocumentProcessor
from app.services.rag.chunker import AcademicChunker
from app.services.agents.requirement_agent import PlannedQuestionSlot
from app.services.agents.validation_agent import ValidationAgent
from app.services.llm.deterministic_provider import DeterministicAcademicProvider


def _slot(
    qnum: int = 1,
    unit: int = 3,
    bloom: str = "Understand",
    co: str = "CO3",
    marks: int = 5,
    qtype: str = "Short Answer",
) -> PlannedQuestionSlot:
    return PlannedQuestionSlot(
        slot_index=qnum - 1,
        section_name="Section A",
        question_number=qnum,
        marks=marks,
        unit_number=unit,
        bloom_level=bloom,
        course_outcome=co,
        difficulty="Medium",
        question_type=qtype,
    )


def test_document_processor_strips_exam_boilerplate_but_preserves_definitions():
    raw = """
    Page 1 of 5
    Section A (Compulsory)
    Max Marks: 70
    Answer any FIVE questions.
    Course Name: Assigned Course
    Part (a): 5 Marks

    BCNF eliminates all redundancy caused by functional dependencies where the determinant is not a superkey.
    Two-Phase Locking (2PL) guarantees conflict serializability by separating growing and shrinking phases.
    """
    cleaned = DocumentProcessor.clean_text(raw)
    assert "Section A" not in cleaned
    assert "Max Marks" not in cleaned
    assert "Answer any FIVE" not in cleaned
    assert "Assigned Course" not in cleaned
    assert "Part (a)" not in cleaned
    assert "BCNF eliminates all redundancy" in cleaned
    assert "Two-Phase Locking (2PL)" in cleaned


def test_chunker_ignores_generic_metadata_headings():
    chunker = AcademicChunker(chunk_size=200, chunk_overlap=20)
    pages = [
        {
            "page_number": 1,
            "text": "Assigned Course\nSection A\nRelational Algebra\nSelection and projection filter tuples and attributes from a relation.",
        }
    ]
    chunks = chunker.chunk_document(pages, default_unit=2)
    assert len(chunks) == 1
    assert chunks[0].topic == "Relational Algebra"


@pytest.mark.asyncio
async def test_validator_rejects_cs401_contamination_failures():
    slot_a = _slot(qnum=1, unit=3, bloom="Remember", co="CO3", marks=2)
    slot_b = _slot(qnum=12, unit=2, bloom="Create", co="CO2", marks=10, qtype="Long Answer")

    bad_cases = [
        # Section-header contamination
        {"question_text": "Define BCNF, specifically addressing how section: Section A (Compulsory).", "unit": 3, "course_outcome": "CO3"},
        # Generic course placeholder contamination
        {"question_text": "Illustrate ACID and state its role in Assigned Course.", "unit": 3, "course_outcome": "CO3"},
        # Question-type / syllabus metadata contamination
        {"question_text": "Compare Query Cost Estimation with Long Answer in terms of complexity.", "unit": 3, "course_outcome": "CO3"},
        # Internal subquestion label contamination
        {"question_text": "Explain Normalization. Part (a): 5 Marks", "unit": 3, "course_outcome": "CO3"},
    ]

    for bad in bad_cases:
        res = await ValidationAgent.validate_question(slot_a, bad, existing_questions=[])
        assert res.is_valid is False, f"Should have rejected: {bad['question_text']}"

    # Invalid subquestion marks sum
    bad_subq = {
        "question_text": "(a) Explain Relational Algebra.\n(b) Apply Selection and Join operations.",
        "sub_questions": [
            {"letter": "a", "text": "Explain Relational Algebra in detail.", "marks": 3},
            {"letter": "b", "text": "Apply Selection and Join operations.", "marks": 3},
        ],
        "unit": 2,
        "course_outcome": "CO2",
    }
    res_subq = await ValidationAgent.validate_question(slot_b, bad_subq, existing_questions=[])
    assert res_subq.is_valid is False

    # Insufficient context / unit mismatch rejection
    insufficient = {"question_text": "", "insufficient_context": True, "error": "Insufficient context"}
    res_insuff = await ValidationAgent.validate_question(slot_a, insufficient, existing_questions=[])
    assert res_insuff.is_valid is False

    unit_mismatch = {
        "question_text": "Explain Two-Phase Locking and deadlock prevention.",
        "unit": 5,
        "course_outcome": "CO3",
        "source_documents": [{"unit_number": 5, "similarity_score": 0.9}],
    }
    res_unit = await ValidationAgent.validate_question(slot_a, unit_mismatch, existing_questions=[])
    assert res_unit.is_valid is False


@pytest.mark.asyncio
async def test_validator_accepts_valid_dbms_question():
    slot = _slot(qnum=3, unit=3, bloom="Understand", co="CO3", marks=5)
    valid = {
        "question_text": "Explain BCNF and Lossless Join Decomposition with respect to functional dependencies.",
        "unit": 3,
        "course_outcome": "CO3",
        "source_documents": [{"unit_number": 3, "similarity_score": 0.92}],
    }
    res = await ValidationAgent.validate_question(slot, valid, existing_questions=[])
    assert res.is_valid is True


@pytest.mark.asyncio
async def test_deterministic_provider_prevents_cross_chunk_concept_mixing_and_placeholders():
    provider = DeterministicAcademicProvider()
    # Two distinct chunks in context: Chunk 1 is 2PL (Unit 5), Chunk 2 is BCNF (Unit 3)
    prompt = """
Course: Assigned Course
Section: Section A (Compulsory)
Question Number: 1
Unit: 5
Total Marks: 5
Difficulty: Medium
Target Bloom Level: Understand
Target Course Outcome: CO5
Question Type: Short Answer
Sub-question Structure: Part (a): 5 Marks

RETRIEVED ACADEMIC CONTEXT:
[Source: dbms_unit5.pdf | Unit: 5 | Page: 4 | Topic: Two-Phase Locking]
Two-Phase Locking (2PL) guarantees conflict serializability by separating growing and shrinking phases.

---

[Source: dbms_unit3.pdf | Unit: 3 | Page: 9 | Topic: BCNF]
BCNF eliminates all redundancy caused by functional dependencies where the determinant is not a superkey.

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res = await provider.generate_json(prompt)
    q = res["question_text"]
    assert res["insufficient_context"] is False
    assert "Assigned Course" not in q
    assert "Section A" not in q
    assert "Part (a)" not in q
    assert "Long Answer" not in q
    # Must NOT mix Two-Phase Locking with BCNF from the other chunk
    assert not ("Two-Phase Locking" in q and "BCNF" in q)


@pytest.mark.asyncio
async def test_deterministic_provider_domain_neutral_operating_systems():
    provider = DeterministicAcademicProvider()
    prompt = """
Course: Operating Systems
Section: Section B
Question Number: 2
Unit: 2
Total Marks: 10
Difficulty: Medium
Target Bloom Level: Analyze
Target Course Outcome: CO2
Question Type: Long Answer

RETRIEVED ACADEMIC CONTEXT:
[Source: os_notes.pdf | Unit: 2 | Page: 18 | Topic: Deadlock Prevention, Banker's Algorithm]
Banker's Algorithm checks for a safe sequence before allocating resources to prevent deadlock.
Deadlock Prevention breaks at least one of the four Coffman conditions including circular wait.

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res = await provider.generate_json(prompt)
    q = res["question_text"]
    assert res["insufficient_context"] is False
    assert len(res["sub_questions"]) == 2
    assert sum(sq["marks"] for sq in res["sub_questions"]) == 10
    assert "Banker's Algorithm" in q or "Deadlock Prevention" in q
    assert "security" not in q.lower()
