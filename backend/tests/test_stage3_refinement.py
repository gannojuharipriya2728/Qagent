import pytest
from app.services.agents.requirement_agent import PlannedQuestionSlot
from app.services.agents.refinement_agent import AcademicRefinementEngine
from app.services.agents.validation_agent import ValidationAgent


def _slot(
    qnum: int = 1,
    unit: int = 1,
    bloom: str = "Apply",
    co: str = "CO1",
    marks: int = 10,
) -> PlannedQuestionSlot:
    return PlannedQuestionSlot(
        slot_index=qnum - 1,
        section_name="Section B",
        question_number=qnum,
        marks=marks,
        unit_number=unit,
        bloom_level=bloom,
        course_outcome=co,
        difficulty="Medium",
        question_type="Long Answer" if marks >= 10 else "Short Answer",
    )


def test_refinement_fixes_vague_differential_cryptanalysis_application():
    slot = _slot(qnum=6, unit=1, bloom="Apply", co="CO3", marks=2)
    raw = {
        "question_text": "Illustrate a practical scenario where Differential Cryptanalysis is applied in Information Security.",
        "source_topics": ["Differential Cryptanalysis"],
        "unit": 1,
        "course_outcome": "CO3",
    }
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    assert "practical scenario" not in refined["question_text"].lower()
    assert "Differential Cryptanalysis" in refined["question_text"]
    assert "cipher rounds" in refined["question_text"]


def test_refinement_fixes_awkward_leading_article_in_screened_subnet_firewall():
    slot = _slot(qnum=10, unit=5, bloom="Understand", co="CO1", marks=2)
    raw = {
        "question_text": "Describe the working of A Screened Subnet Firewall in Information Security.",
        "source_topics": ["A Screened Subnet Firewall"],
        "unit": 5,
        "course_outcome": "CO1",
    }
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    assert "of A Screened Subnet Firewall" not in refined["question_text"]
    assert "of Screened Subnet Firewall" in refined["question_text"]
    assert refined["source_topics"][0] == "Screened Subnet Firewall"


def test_refinement_replaces_unparameterized_concrete_example_for_totient_theorem():
    slot = _slot(qnum=12, unit=2, bloom="Apply", co="CO3", marks=10)
    raw = {
        "question_text": "(a) Explain the procedural steps of Euler's Totient Theorem in Information Security.\n(b) Trace Euler's Totient Theorem on a concrete example, showing intermediate states and final output.",
        "sub_questions": [
            {"letter": "a", "text": "Explain the procedural steps of Euler's Totient Theorem in Information Security.", "marks": 5},
            {"letter": "b", "text": "Trace Euler's Totient Theorem on a concrete example, showing intermediate states and final output.", "marks": 5},
        ],
        "source_topics": ["Euler's Totient Theorem"],
        "unit": 2,
        "course_outcome": "CO3",
    }
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    assert "on a concrete example, showing intermediate states" not in refined["question_text"].lower()
    assert "coprime integers" in refined["question_text"].lower()


def test_refinement_prevents_repetitive_subquestions():
    slot = _slot(qnum=14, unit=3, bloom="Understand", co="CO2", marks=10)
    raw = {
        "question_text": "(a) Explain X.509 certificate structure and fields.\n(b) Discuss X.509 certificate structure and fields.",
        "sub_questions": [
            {"letter": "a", "text": "Explain X.509 certificate structure and fields.", "marks": 5},
            {"letter": "b", "text": "Discuss X.509 certificate structure and fields.", "marks": 5},
        ],
        "source_topics": ["X.509"],
        "unit": 3,
        "course_outcome": "CO2",
    }
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    assert refined["sub_questions"][0]["text"] != refined["sub_questions"][1]["text"]
    assert "constraints" in refined["sub_questions"][1]["text"].lower()


def test_refinement_enforces_explicit_comparison_for_ids_approaches():
    slot = _slot(qnum=15, unit=5, bloom="Understand", co="CO3", marks=10)
    raw = {
        "question_text": "(a) Discuss the role of Rule-Based Intrusion Detection in Information Security.\n(b) Discuss the practical significance of Statistical Anomaly Detection.",
        "sub_questions": [
            {"letter": "a", "text": "Discuss the role of Rule-Based Intrusion Detection in Information Security.", "marks": 5},
            {"letter": "b", "text": "Discuss the practical significance of Statistical Anomaly Detection.", "marks": 5},
        ],
        "source_topics": ["Rule-Based Intrusion Detection", "Statistical Anomaly Detection"],
        "unit": 5,
        "course_outcome": "CO3",
    }
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    part_b = refined["sub_questions"][1]["text"].lower()
    assert "compare" in part_b
    assert "rule-based intrusion detection" in part_b
    assert "statistical anomaly detection" in part_b


@pytest.mark.asyncio
async def test_validator_rejects_stage3_antipatterns():
    slot = _slot(qnum=6, unit=1, bloom="Apply", co="CO3", marks=2)
    bad_vague = {
        "question_text": "Illustrate a practical scenario where Differential Cryptanalysis is applied.",
        "unit": 1,
        "course_outcome": "CO3",
    }
    assert (await ValidationAgent.validate_question(slot, bad_vague, [])).is_valid is False

    bad_article = {
        "question_text": "Describe the working of A Screened Subnet Firewall in Information Security.",
        "unit": 1,
        "course_outcome": "CO3",
    }
    assert (await ValidationAgent.validate_question(slot, bad_article, [])).is_valid is False

    bad_rep = {
        "question_text": "(a) Explain X.509 certificate structure and issuer fields.\n(b) Describe X.509 certificate structure and issuer fields.",
        "sub_questions": [
            {"letter": "a", "text": "Explain X.509 certificate structure and issuer fields.", "marks": 5},
            {"letter": "b", "text": "Describe X.509 certificate structure and issuer fields.", "marks": 5},
        ],
        "unit": 1,
        "course_outcome": "CO3",
    }
    assert (await ValidationAgent.validate_question(_slot(qnum=14, marks=10), bad_rep, [])).is_valid is False


@pytest.mark.asyncio
async def test_q14_style_same_concept_different_wording_is_refined_and_validated():
    slot = _slot(qnum=14, unit=3, bloom="Understand", co="CO2", marks=10)
    raw = {
        "question_text": "(a) Describe the working of X.509 and its phase-by-phase operation in Information Security.\n(b) Discuss the practical significance and operational guarantees provided by X.509.",
        "sub_questions": [
            {"letter": "a", "text": "Describe the working of X.509 and its phase-by-phase operation in Information Security.", "marks": 5},
            {"letter": "b", "text": "Discuss the practical significance and operational guarantees provided by X.509.", "marks": 5},
        ],
        "source_topics": ["X.509"],
        "unit": 3,
        "course_outcome": "CO2",
    }
    # Validator must reject the unrefined Q14-style same-concept descriptive duplication
    unrefined_val = await ValidationAgent.validate_question(slot, raw, [])
    assert unrefined_val.is_valid is False

    # Refinement engine must convert (b) to a distinct analytical/constraint task
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    assert "constraints" in refined["sub_questions"][1]["text"].lower()
    refined_val = await ValidationAgent.validate_question(slot, refined, [])
    assert refined_val.is_valid is True


def test_symbolic_assumptions_added_for_procedural_apply_without_numeric_inputs():
    slot = _slot(qnum=7, unit=2, bloom="Apply", co="CO1", marks=2)
    raw = {
        "question_text": "Trace the core execution steps of SHA-512 using a brief example.",
        "source_topics": ["SHA-512"],
        "unit": 2,
        "course_outcome": "CO1",
    }
    refined = AcademicRefinementEngine.refine_question_payload(slot, raw)
    assert "symbolic" in refined["question_text"].lower()
    assert "assumptions" in refined["question_text"].lower()
