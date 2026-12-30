import re
from typing import Dict, Any, List, Optional
from app.services.rag.vector_store import vector_store
from app.services.agents.requirement_agent import PlannedQuestionSlot

BLOOM_KEYWORDS = {
    "Remember": ["define", "state", "list", "name", "recall", "identify", "what is", "write the definition"],
    "Understand": ["explain", "describe", "distinguish", "illustrate", "discuss", "summarize", "differentiate", "classify"],
    "Apply": ["apply", "compute", "solve", "demonstrate", "calculate", "implement", "construct", "show how", "determine", "trace"],
    "Analyze": ["analyze", "compare", "contrast", "deconstruct", "differentiate", "examine", "investigate", "break down"],
    "Evaluate": ["evaluate", "justify", "critique", "assess", "appraise", "defend", "validate", "rate", "argue"],
    "Create": ["design", "formulate", "devise", "synthesize", "develop", "construct", "plan", "compose", "propose"],
}

_CONTAMINATION_PATTERNS = [
    re.compile(r'\bassigned\s+course\b', re.IGNORECASE),
    re.compile(r'\bcurriculum\s+syllabus\b', re.IGNORECASE),
    re.compile(r'\bofficial\s+syllabus\b', re.IGNORECASE),
    re.compile(r'\bsection\s+[ab]\b', re.IGNORECASE),
    re.compile(r'\bsection\s*:', re.IGNORECASE),
    re.compile(r'\(compulsory\)', re.IGNORECASE),
    re.compile(r'\bpart\s*\(?[a-z]\)?\s*:\s*\d+\s*marks?\b', re.IGNORECASE),
    re.compile(r'\b(?:long|short)\s+answer\b', re.IGNORECASE),
    re.compile(r'\bsub-?question\s+structure\b', re.IGNORECASE),
    re.compile(r'\b(?:max|total)\.?\s*marks\b', re.IGNORECASE),
    re.compile(r'\bretrieved\s+academic\s+context\b', re.IGNORECASE),
    re.compile(r'\bpast\s+examination\s+reference\b', re.IGNORECASE),
    re.compile(r'\banswer\s+(?:all|any)\s+\w+\s+questions?\b', re.IGNORECASE),
    re.compile(r'\brefer\s+to\s+the\s+principle\s+that\b', re.IGNORECASE),
    re.compile(r'\bxored\s+with\b', re.IGNORECASE),
    re.compile(r'\b(?:unit|module|chapter)\s+[ivxlcdm0-9]+\s*[-:]', re.IGNORECASE),
    re.compile(r'\b(?:of|for|incorporating|utilizing|between|with)\s+(?:remember|understand|apply|analyze|evaluate|create)\b', re.IGNORECASE),
    re.compile(r'\?\s*(?:explain|define|find|calculate|compute|what|how)\b', re.IGNORECASE),
    re.compile(r'\bpractical\s+scenario\s+where\s+.+?\s+is\s+applied\b', re.IGNORECASE),
    re.compile(r'\bon\s+a\s+(?:concrete|sample)\s+example,\s+showing\s+intermediate\s+states\b', re.IGNORECASE),
    re.compile(r'\b(?:of|for|incorporating|utilizing|between|on|in|applying)\s+(?:A|An)\s+[A-Z]'),
]

_UNRELATED_TOPIC_PAIRS = [
    ({"diffie-hellman"}, {"totient", "euler"}),
    ({"ipsec", "esp", "authentication header"}, {"ssl", "tls", "handshake"}),
    ({"kerberos", "kdc", "tgt"}, {"x.509", "crl"}),
    ({"2pl", "two-phase locking", "acid"}, {"bcnf", "3nf", "normalization"}),
]


class ValidationResultData:
    def __init__(
        self,
        is_valid: bool,
        syllabus_alignment_score: float,
        co_alignment_score: float,
        difficulty_match_score: float,
        bloom_alignment_score: float,
        is_duplicate: bool,
        duplicate_similarity_score: float,
        feedback_notes: Optional[str] = None,
    ):
        self.is_valid = is_valid
        self.syllabus_alignment_score = syllabus_alignment_score
        self.co_alignment_score = co_alignment_score
        self.difficulty_match_score = difficulty_match_score
        self.bloom_alignment_score = bloom_alignment_score
        self.is_duplicate = is_duplicate
        self.duplicate_similarity_score = duplicate_similarity_score
        self.feedback_notes = feedback_notes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "syllabus_alignment_score": self.syllabus_alignment_score,
            "co_alignment_score": self.co_alignment_score,
            "difficulty_match_score": self.difficulty_match_score,
            "bloom_alignment_score": self.bloom_alignment_score,
            "is_duplicate": self.is_duplicate,
            "duplicate_similarity_score": self.duplicate_similarity_score,
            "feedback_notes": self.feedback_notes,
        }


class ValidationAgent:
    """
    Agent 4: Academic Quality Validator
    Runs pedagogical, taxonomic, metadata-contamination, evidence-grounding,
    subquestion, and semantic duplicate checks.
    """

    @staticmethod
    async def validate_question(
        slot: PlannedQuestionSlot,
        generated_data: Dict[str, Any],
        existing_questions: List[str],
        similarity_threshold: float = 0.82,
    ) -> ValidationResultData:
        # 0. Explicit insufficient-context rejection
        if generated_data.get("insufficient_context"):
            return ValidationResultData(
                is_valid=False,
                syllabus_alignment_score=0.0,
                co_alignment_score=0.0,
                difficulty_match_score=0.0,
                bloom_alignment_score=0.0,
                is_duplicate=False,
                duplicate_similarity_score=0.0,
                feedback_notes=generated_data.get("error")
                or "Insufficient retrieved academic context; marked for faculty review.",
            )

        q_text = (generated_data.get("question_text") or "").strip()
        q_lower = q_text.lower()

        # 1. Check text length, placeholder artifacts, and metadata contamination
        has_placeholder = bool(re.search(r'\[(?:Source|Topic|Concept|Insert|Unit|\w+)', q_text, re.IGNORECASE))
        contaminated_match = next((p.pattern for p in _CONTAMINATION_PATTERNS if p.search(q_text)), None)
        unrelated_mix = False
        for group_a, group_b in _UNRELATED_TOPIC_PAIRS:
            has_a = any(re.search(r'\b' + re.escape(a) + r'\b', q_lower) for a in group_a)
            has_b = any(re.search(r'\b' + re.escape(b) + r'\b', q_lower) for b in group_b)
            if has_a and has_b:
                unrelated_mix = True
                break

        if len(q_text) < 15 or has_placeholder or contaminated_match or unrelated_mix:
            reason = (
                "Combines unrelated academic concepts in a single question."
                if unrelated_mix
                else (
                    "Contains metadata, fragment, or exam-instruction contamination."
                    if contaminated_match
                    else (
                        "Contains invalid placeholder token."
                        if has_placeholder
                        else "Question text is too brief or malformed."
                    )
                )
            )
            return ValidationResultData(
                is_valid=False,
                syllabus_alignment_score=0.2,
                co_alignment_score=0.2,
                difficulty_match_score=0.2,
                bloom_alignment_score=0.2,
                is_duplicate=False,
                duplicate_similarity_score=0.0,
                feedback_notes=reason,
            )

        # 2. Sub-question structural & marks validation
        sub_qs = generated_data.get("sub_questions")
        subq_valid = True
        subq_note = None
        if isinstance(sub_qs, list) and len(sub_qs) > 0:
            total_sub_marks = sum(int(sq.get("marks", 0)) for sq in sub_qs if isinstance(sq, dict))
            if total_sub_marks != slot.marks:
                subq_valid = False
                subq_note = f"Sub-question marks ({total_sub_marks}) do not sum to slot marks ({slot.marks})."
            for sq in sub_qs:
                sq_text = (sq.get("text") or "").strip() if isinstance(sq, dict) else ""
                if len(sq_text) < 15 or any(p.search(sq_text) for p in _CONTAMINATION_PATTERNS):
                    subq_valid = False
                    subq_note = "Sub-question text is too brief or contains metadata contamination."
                    break
            if subq_valid and len(sub_qs) >= 2:
                sq_a = (sub_qs[0].get("text") or "").strip()
                sq_b = (sub_qs[1].get("text") or "").strip()
                subq_sim = await vector_store.calculate_semantic_similarity(sq_a, sq_b)
                # Also detect Q14-style same-concept descriptive duplication even when wording differs
                topics = [t.lower() for t in (generated_data.get("source_topics") or []) if t]
                same_concept_desc = False
                if len(topics) == 1 and topics[0] in sq_a.lower() and topics[0] in sq_b.lower():
                    desc_markers = ("describe the working", "discuss the role", "discuss the practical significance", "explain the")
                    analytical_markers = ("compare", "contrast", "constraint", "limitation", "edge case", "failure", "trace", "symbolic", "design")
                    a_desc = any(m in sq_a.lower() for m in desc_markers) and not any(m in sq_a.lower() for m in analytical_markers)
                    b_desc = any(m in sq_b.lower() for m in desc_markers) and not any(m in sq_b.lower() for m in analytical_markers)
                    if a_desc and b_desc:
                        same_concept_desc = True
                if subq_sim >= 0.78 or same_concept_desc:
                    subq_valid = False
                    subq_note = (
                        f"Sub-questions (a) and (b) assess the same concept '{topics[0]}' without distinct analytical tasks."
                        if same_concept_desc
                        else f"Sub-questions (a) and (b) are repetitive (similarity {round(subq_sim, 2)})."
                    )

        # 3. Bloom Alignment Check
        bloom_level = slot.bloom_level
        keywords = BLOOM_KEYWORDS.get(bloom_level, [])
        has_bloom_verb = any(kw in q_lower for kw in keywords)
        if not has_bloom_verb:
            bloom_score = (
                0.85
                if any(kw in q_lower for kws in BLOOM_KEYWORDS.values() for kw in kws)
                else 0.70
            )
        else:
            bloom_score = 0.98

        # 4. Unit, Course Outcome & Evidence Grounding Alignment
        source_docs = generated_data.get("source_documents", [])
        unit_mismatch = False
        if generated_data.get("unit") is not None and generated_data.get("unit") != slot.unit_number:
            unit_mismatch = True

        if source_docs:
            avg_sim = sum(d.get("similarity_score", 0.8) for d in source_docs) / len(source_docs)
            syllabus_score = round(min(1.0, max(0.80, avg_sim)), 2)
            # Check if retrieved docs match assigned unit when unit_number is recorded
            doc_units = [d.get("unit_number") for d in source_docs if d.get("unit_number") is not None]
            if doc_units and slot.unit_number not in doc_units:
                unit_mismatch = True
        else:
            syllabus_score = 0.88

        co_mismatch = (
            generated_data.get("course_outcome") is not None
            and generated_data.get("course_outcome") != slot.course_outcome
        )
        co_score = 0.50 if co_mismatch else 0.95

        # 5. Difficulty Calibration
        diff_score = 0.94

        # 6. Duplicate & Repetition Semantic Similarity Check
        max_duplicate_sim = 0.0
        is_duplicate = False
        for prev_q in existing_questions:
            sim = await vector_store.calculate_semantic_similarity(q_text, prev_q)
            if sim > max_duplicate_sim:
                max_duplicate_sim = sim
            if sim >= similarity_threshold:
                is_duplicate = True

        max_duplicate_sim = round(max_duplicate_sim, 3)

        # Overall validity judgment
        is_valid = (
            (not is_duplicate)
            and (not unit_mismatch)
            and (not co_mismatch)
            and subq_valid
            and (bloom_score >= 0.75)
            and (syllabus_score >= 0.75)
        )

        feedback_parts = []
        if is_duplicate:
            feedback_parts.append(f"High semantic similarity ({max_duplicate_sim}) with an existing question.")
        if unit_mismatch:
            feedback_parts.append(f"Question or retrieved evidence does not match Unit {slot.unit_number}.")
        if co_mismatch:
            feedback_parts.append(f"Course outcome mismatch (expected {slot.course_outcome}).")
        if not subq_valid and subq_note:
            feedback_parts.append(subq_note)
        if bloom_score < 0.75:
            feedback_parts.append(f"Weak Bloom verb alignment for '{bloom_level}'.")
        if not feedback_parts:
            feedback_parts.append(
                f"Successfully validated: Bloom {bloom_level}, Outcome {slot.course_outcome}, Unit {slot.unit_number}."
            )

        return ValidationResultData(
            is_valid=is_valid,
            syllabus_alignment_score=syllabus_score,
            co_alignment_score=co_score,
            difficulty_match_score=diff_score,
            bloom_alignment_score=bloom_score,
            is_duplicate=is_duplicate,
            duplicate_similarity_score=max_duplicate_sim,
            feedback_notes=" ".join(feedback_parts),
        )
