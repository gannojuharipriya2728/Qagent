import re
from typing import Dict, Any, List, Optional
from app.services.agents.requirement_agent import PlannedQuestionSlot


class AcademicRefinementEngine:
    """
    Stage 3: Deterministic Academic Question Refinement Engine.
    Improves grammatical clarity, strips awkward articles, prevents repetitive
    subquestions, enforces explicit comparisons when two related concepts appear,
    and ensures procedural/numerical tasks specify grounded parameters rather
    than vague or unsupported prompts.
    """

    @staticmethod
    def normalize_concept_phrase(concept: str) -> str:
        """Removes awkward leading articles while preserving technical terms."""
        c = (concept or "").strip()
        c = re.sub(r'^(?:a|an|the)\s+', '', c, flags=re.IGNORECASE).strip()
        return c

    @staticmethod
    def refine_grammar(text: str) -> str:
        if not text:
            return text
        # Fix awkward article before capitalized technical noun after prepositions
        refined = re.sub(
            r'\b(of|for|incorporating|utilizing|between|on|in|applying)\s+(?:A|An)\s+([A-Z])',
            r'\1 \2',
            text,
        )
        # Fix double spaces and stray punctuation
        refined = re.sub(r'[ \t]{2,}', ' ', refined)
        refined = re.sub(r'\s+\.', '.', refined)
        return refined.strip()

    @staticmethod
    def _is_descriptive_only(text: str) -> bool:
        low = text.lower()
        return any(
            kw in low
            for kw in ("describe the working", "discuss the role", "discuss the practical significance", "explain the", "illustrate")
        ) and not any(
            kw in low
            for kw in ("compare", "contrast", "constraint", "limitation", "edge case", "bottleneck", "failure", "trace", "symbolic", "design")
        )

    @staticmethod
    def _subquestions_are_repetitive(part_a: str, part_b: str, primary_concept: str = "") -> bool:
        a_norm = re.sub(r'[^a-z0-9\s]', '', part_a.lower()).split()
        b_norm = re.sub(r'[^a-z0-9\s]', '', part_b.lower()).split()
        if not a_norm or not b_norm:
            return False
        stop = {"explain", "discuss", "describe", "the", "of", "and", "in", "with", "for", "a", "an", "to"}
        a_set = {w for w in a_norm if w not in stop and len(w) > 2}
        b_set = {w for w in b_norm if w not in stop and len(w) > 2}
        if not a_set or not b_set:
            return False
        overlap = len(a_set & b_set) / max(1, min(len(a_set), len(b_set)))
        if overlap >= 0.75:
            return True
        # Q14-style: both subquestions focus on the exact same concept with purely descriptive tasks
        if primary_concept and primary_concept.lower() in part_a.lower() and primary_concept.lower() in part_b.lower():
            if AcademicRefinementEngine._is_descriptive_only(part_a) and AcademicRefinementEngine._is_descriptive_only(part_b):
                return True
        return False

    @classmethod
    def refine_question_payload(
        cls,
        slot: PlannedQuestionSlot,
        q_data: Dict[str, Any],
        retrieved_context: str = "",
    ) -> Dict[str, Any]:
        if q_data.get("insufficient_context"):
            return q_data

        q_text = (q_data.get("question_text") or "").strip()
        if not q_text:
            return q_data

        topics = [cls.normalize_concept_phrase(t) for t in (q_data.get("source_topics") or []) if t]
        primary = topics[0] if topics else ""
        secondary = topics[1] if len(topics) > 1 else ""

        # 1. Replace vague "practical scenario where X is applied"
        if re.search(r'practical\s+scenario\s+where\s+.+?\s+is\s+applied', q_text, re.IGNORECASE) and primary:
            if "cryptanalysis" in primary.lower():
                q_text = (
                    f"Demonstrate how {primary} analyzes input-output difference or linear approximations "
                    f"across cipher rounds to recover key bits."
                )
            else:
                q_text = (
                    f"Demonstrate how {primary} is applied step by step to a representative system input, "
                    f"identifying the key operations involved."
                )

        # 2. Ensure mathematical/procedural Apply tasks specify symbolic assumptions when no numeric inputs exist
        if slot.bloom_level == "Apply" and primary and (
            re.search(r'on\s+a\s+(?:concrete|sample|brief)\s+example', q_text, re.IGNORECASE)
            or re.search(r'using\s+a\s+brief\s+example', q_text, re.IGNORECASE)
        ):
            if "totient" in primary.lower() or "euler" in primary.lower():
                q_text = (
                    f"Demonstrate how {primary} simplifies modular exponentiation a^k mod n "
                    f"for coprime integers a and n where gcd(a, n) = 1."
                )
            else:
                q_text = (
                    f"Trace the core execution steps of {primary} using symbolic input parameters "
                    f"and state the assumptions required at each step."
                )

        # 3. Refine sub-questions (a) and (b) for distinctness and explicit comparison
        sub_qs: Optional[List[Dict[str, Any]]] = q_data.get("sub_questions")
        if isinstance(sub_qs, list) and len(sub_qs) == 2:
            part_a = cls.refine_grammar(sub_qs[0].get("text", ""))
            part_b = cls.refine_grammar(sub_qs[1].get("text", ""))

            # Apply same parameter/vague-prompt rules to sub-parts
            if re.search(r'on\s+a\s+concrete\s+example,\s+showing', part_b, re.IGNORECASE) and primary:
                if "totient" in primary.lower() or "euler" in primary.lower():
                    part_b = (
                        f"Demonstrate how {primary} reduces a^phi(n) = 1 (mod n) for coprime integers a and n, "
                        f"explaining each algebraic step."
                    )
                else:
                    part_b = (
                        f"Trace the formal execution steps of {secondary or primary} using symbolic inputs "
                        f"and verify the resulting state transitions."
                    )

            # If two distinct concepts are in (a) and (b) without comparative framing, make (b) comparative
            if primary and secondary and primary.lower() != secondary.lower():
                has_comparison = any(
                    kw in part_b.lower()
                    for kw in ("compare", "contrast", "differentiate", "versus", "vs", "trade-off")
                )
                if not has_comparison and slot.bloom_level in ("Understand", "Analyze", "Evaluate"):
                    part_b = (
                        f"Compare {primary} and {secondary} with respect to their mechanism, "
                        f"structural guarantees, and practical trade-offs."
                    )
            elif primary and cls._subquestions_are_repetitive(part_a, part_b, primary):
                part_b = (
                    f"Analyze the operational constraints, validation requirements, and practical failure modes of {primary}."
                )

            sub_qs[0]["text"] = cls.refine_grammar(part_a)
            sub_qs[1]["text"] = cls.refine_grammar(part_b)
            q_text = f"(a) {sub_qs[0]['text']}\n(b) {sub_qs[1]['text']}"

        q_data["question_text"] = cls.refine_grammar(q_text)
        q_data["source_topics"] = topics
        return q_data
