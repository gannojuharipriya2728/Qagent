import re
from typing import Dict, Any, Optional, List, Tuple
from app.services.llm.base import BaseLLMProvider

BLOOM_ACTION_VERBS = {
    "Remember": ["Define", "State the core properties of", "Identify", "List the key components of"],
    "Understand": ["Explain", "Describe the working of", "Discuss the role of", "Illustrate"],
    "Apply": ["Demonstrate how to apply", "Trace the execution of", "Apply the principles of", "Illustrate with a step-by-step example"],
    "Analyze": ["Analyze", "Compare and contrast", "Deconstruct the mechanism of", "Examine the structural trade-offs of"],
    "Evaluate": ["Evaluate", "Justify the use of", "Assess the effectiveness and limitations of", "Critique"],
    "Create": ["Design", "Formulate", "Develop a structured architecture for", "Propose a deployment model using"],
}

_BLOOM_LABELS = {"remember", "understand", "apply", "analyze", "evaluate", "create", "evaluation"}

_FORBIDDEN_PHRASES = (
    "assigned course",
    "curriculum syllabus",
    "official syllabus",
    "long answer",
    "short answer",
    "sub-question structure",
    "sub question structure",
    "section a",
    "section b",
    "compulsory",
    "descriptive",
    "output json",
    "specifications",
    "target bloom",
    "question type",
    "question number",
    "course outcome",
    "part (a)",
    "part (b)",
    "max marks",
    "total marks",
    "retrieved academic context",
    "past examination reference",
    "answer any",
    "fundamental concepts in unit",
    "core syllabus",
    "subject matter",
    "refer to the principle",
    "xored with",
)

# Explicitly related concept pairs that are valid to compare or pair together
_RELATED_CONCEPT_PAIRS = [
    {"ah", "esp"},
    {"authentication header", "encapsulating security payload"},
    {"ssl", "tls"},
    {"transport mode", "tunnel mode"},
    {"mac", "dac"},
    {"mandatory access control", "discretionary access control"},
    {"ids", "firewall"},
    {"host-based ids", "network-based ids"},
    {"differential cryptanalysis", "linear cryptanalysis"},
    {"substitution ciphers", "transposition ciphers"},
    {"ecb", "cbc"},
    {"rsa", "oaep"},
    {"kerberos", "kdc"},
    {"kerberos", "ticket granting ticket"},
    {"x.509", "ca"},
    {"x.509", "certificate authorities"},
    {"pgp", "s/mime"},
    {"bcnf", "3nf"},
    {"bcnf", "third normal form"},
    {"functional dependencies", "bcnf"},
    {"b-tree", "b+ tree"},
    {"2pl", "strict 2pl"},
    {"acid", "serializability"},
    {"er modeling", "key constraints"},
    {"views", "triggers"},
]

# Known unrelated pairs that must NEVER be mixed in the same question
_UNRELATED_CONCEPT_PAIRS = [
    ({"diffie-hellman"}, {"totient", "euler", "rsa"}),
    ({"ipsec", "ah", "esp", "ike", "isakmp"}, {"ssl", "tls", "handshake", "set"}),
    ({"kerberos", "kdc", "tgt"}, {"x.509", "crl", "pki"}),
    ({"2pl", "strict 2pl", "acid"}, {"bcnf", "3nf", "normalization"}),
]


class DeterministicAcademicProvider(BaseLLMProvider):
    """
    Offline academic question synthesizer that transforms retrieved syllabus and
    textbook passages into topic-coherent, Bloom-aligned examination questions
    without calling any external AI/LLM service.
    """

    provider_name: str = "deterministic"
    model: str = "deterministic-rule-engine"

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.4,
    ) -> str:
        return "Deterministic academic text grounded in syllabus context."

    def _strip_source_headers(self, context: str) -> str:
        cleaned = re.sub(r'\[(?:Source|Official Syllabus|Curriculum Syllabus)[^\]]*\]', '', context)
        cleaned = re.sub(r'\n---+\n', '\n', cleaned)
        # Remove leading UNIT I / UNIT-II / Chapter 1 / Course: headers
        cleaned = re.sub(r'\b(?:UNIT|MODULE|CHAPTER)\s+[IVXLCDM0-9]+\s*[-:]?\s*', '', cleaned, flags=re.IGNORECASE)
        lines: List[str] = []
        for raw in cleaned.split('\n'):
            line = raw.strip()
            if not line:
                continue
            if re.match(r'^(?:section|part\s*\(?[a-z]\)?|course|marks|duration|instructions|q\.?\s*no)\s*:', line, re.IGNORECASE):
                continue
            if any(fp in line.lower() for fp in ("section a (compulsory)", "section b (descriptive)", "assigned course")):
                continue
            lines.append(line)
        return '\n'.join(lines).strip()

    def _is_clean_text(self, text: str) -> bool:
        low = text.lower().strip()
        if not low:
            return False
        if any(fp in low for fp in _FORBIDDEN_PHRASES):
            return False
        if re.search(r'\b(?:unit|module|chapter)\s+[ivxlcdm0-9]+\b', low):
            return False
        if re.search(r'\bpart\s*\(?[a-z]\)?\s*:\s*\d+\s*marks?\b', low):
            return False
        if re.search(r'\bsection\s*:\s*', low):
            return False
        if low in _BLOOM_LABELS:
            return False
        return True

    def _is_valid_concept(self, concept: str, course_name: str = "") -> bool:
        c = concept.strip()
        if len(c) < 2 or len(c) > 55:
            return False
        low = c.lower()
        if low in _BLOOM_LABELS:
            return False
        if course_name and (low == course_name.lower() or course_name.lower() in low):
            return False
        if not self._is_clean_text(c):
            return False
        if low.startswith(("unit ", "chapter ", "section ", "part ", "module ")):
            return False
        # Reject partial bit/fragment artifacts
        if re.match(r'^(?:xored|derived|encrypted|decrypted|computed|expanded|permuted|\d+-bit)\b', low):
            return False
        return True

    def _extract_sentences(self, chunk_text: str) -> List[str]:
        """Extracts clean, complete academic sentences (excluding embedded questions/fragments)."""
        body = self._strip_source_headers(chunk_text)
        if not body:
            return []
        sanitized = re.sub(r'[^\x20-\x7E\n]', ' ', body)
        sanitized = re.sub(r'[ \t]+', ' ', sanitized)
        raw_parts = re.split(r'(?<=[\.\!])\s+|\n+', sanitized)

        sentences: List[str] = []
        for part in raw_parts:
            s = part.strip(" -•*\t\r\n")
            if len(s) < 25 or len(s) > 260:
                continue
            if "?" in s:
                continue
            low = s.lower()
            if not self._is_clean_text(s):
                continue
            # Reject embedded previous exam questions or instructions
            if re.match(r'^(?:what|explain|define|find|calculate|compute|determine|prove|show|answer|hence)\b', low):
                continue
            # Reject incomplete fragments starting with lowercase or past participles
            if s[0].islower() or re.match(r'^(?:xored|transformed|permuted|expanded|derived|obtained)\b', low):
                continue
            sentences.append(s)
        return sentences

    def _extract_key_concepts(self, chunk_text: str, course_name: str = "") -> List[str]:
        if not chunk_text:
            return []

        sanitized = re.sub(r'[^\x20-\x7E\n]', ' ', chunk_text)
        body_only = self._strip_source_headers(sanitized)

        stop_words = {
            "unit", "chapter", "page", "table", "figure", "source", "curriculum",
            "syllabus", "topics", "section", "question", "retrieved", "context",
            "course", "subject", "marks", "bloom", "outcome", "easy", "medium", "hard",
            "assigned course", "curriculum syllabus", "official syllabus",
            "long answer", "short answer", "sub-question structure", "descriptive",
            "compulsory", "examination", "instructions", "core syllabus", "subject matter",
            "total marks", "group", "having", "overview", "principles", "applications",
            "mechanisms", "techniques", "characteristics", "requirements", "common criteria",
        } | _BLOOM_LABELS

        domain_terms = [
            "Data Encryption Standard (DES)", "DES", "Blowfish", "Feistel Cipher Structure",
            "Avalanche Effect", "Differential Cryptanalysis", "Linear Cryptanalysis",
            "Block Cipher Modes of Operation", "Classical Encryption Techniques",
            "Public Key Cryptography", "RSA Algorithm", "Diffie-Hellman Key Exchange",
            "Elliptic Curve Cryptography", "Euler's Totient Theorem", "Fermat's Theorem",
            "Message Authentication Codes", "HMAC", "SHA-512", "Hash Functions",
            "Digital Signatures", "Digital Signature Standard", "Kerberos", "KDC",
            "X.509", "Certificate Authorities", "Public Key Infrastructure", "PGP", "S/MIME",
            "IPsec", "Authentication Header (AH)", "Encapsulating Security Payload (ESP)",
            "Internet Key Exchange (IKE)", "Security Associations",
            "Secure Sockets Layer (SSL)", "Transport Layer Security (TLS)",
            "Secure Electronic Transaction (SET)", "Dual Signature",
            "Intrusion Detection Systems (IDS)", "Firewalls", "Stateful Inspection Firewall",
            "Demilitarized Zone (DMZ)", "Bell-LaPadula Confidentiality Model",
            "Biba Integrity Model", "Mandatory Access Control", "Discretionary Access Control",
            "ER Modeling", "Key Constraints", "Relational Algebra", "Joins", "Views", "Triggers",
            "Functional Dependencies", "BCNF", "Third Normal Form", "Lossless Join Decomposition",
            "File Organization", "RAID", "B+ Tree", "B-Tree", "Non-clustered Indexes",
            "Query Cost Estimation", "ACID Properties", "Two-Phase Locking (2PL)", "Strict 2PL",
            "Serializability", "Deadlock", "AVL Tree", "Binary Heap", "Dijkstra",
            "Dynamic Programming", "0/1 Knapsack", "Banker's Algorithm", "Deadlock Prevention",
        ]

        unique: List[str] = []
        # 1. Exact domain terms present in the chunk body (preserves technical terminology)
        for term in domain_terms:
            # Skip short acronyms if a longer form containing them was already added
            if any(term.lower() in existing.lower() and len(existing) > len(term) for existing in unique):
                continue
            if re.search(r'\b' + re.escape(term) + r'\b', body_only, re.IGNORECASE):
                if self._is_valid_concept(term, course_name) and term not in unique:
                    unique.append(term)

        # 2. Extract capitalized syllabus headings / colon headers from body
        colon_headers = re.findall(r'(?:^|\n|\.\s+)([A-Z][a-zA-Z0-9\s/\-\(\)]{3,48}):\s*', body_only)
        for ch in colon_headers:
            clean_ch = re.sub(r'^(?:a|an|the)\s+', '', ch.strip(" ,.-:#*'\""), flags=re.IGNORECASE).strip()
            if (
                clean_ch.lower() not in stop_words
                and self._is_valid_concept(clean_ch, course_name)
                and not any(clean_ch.lower() in u.lower() or u.lower() in clean_ch.lower() for u in unique)
            ):
                unique.append(clean_ch)

        # 3. Extract capitalized multi-word terms as fallback
        if len(unique) < 2:
            terms = re.findall(r'\b[A-Z][a-zA-Z0-9\+\-]*(?:\s+[A-Z][a-zA-Z0-9\+\-]*)+\b', body_only)
            for t in terms:
                clean_t = t.strip(" ,.-:#*()[]{}'\"")
                if (
                    clean_t.lower() not in stop_words
                    and self._is_valid_concept(clean_t, course_name)
                    and not any(clean_t.lower() in u.lower() or u.lower() in clean_t.lower() for u in unique)
                ):
                    unique.append(clean_t)

        return unique

    def _are_concepts_related(self, c1: str, c2: str, sentences: List[str]) -> bool:
        if not c1 or not c2 or c1.lower() == c2.lower():
            return False
        l1, l2 = c1.lower(), c2.lower()

        # Block known unrelated cross-topic pairs
        for group_a, group_b in _UNRELATED_CONCEPT_PAIRS:
            in_a_1 = any(k in l1 for k in group_a)
            in_b_1 = any(k in l1 for k in group_b)
            in_a_2 = any(k in l2 for k in group_a)
            in_b_2 = any(k in l2 for k in group_b)
            if (in_a_1 and in_b_2) or (in_b_1 and in_a_2):
                return False

        # Allow explicitly related pairs
        for pair in _RELATED_CONCEPT_PAIRS:
            if any(k in l1 for k in pair) and any(k in l2 for k in pair):
                return True

        # Otherwise require both concepts to appear in the SAME sentence
        for s in sentences:
            sl = s.lower()
            if l1 in sl and l2 in sl:
                return True
        return False

    def _pick_coherent_topic(
        self, chunk_text: str, slot_idx: int, course_name: str
    ) -> Tuple[Optional[str], Optional[str], List[str]]:
        concepts = self._extract_key_concepts(chunk_text, course_name)
        sentences = self._extract_sentences(chunk_text)

        if not concepts:
            return None, None, sentences

        primary = concepts[slot_idx % len(concepts)]
        p_words = [w.lower() for w in primary.split() if len(w) > 2]
        focused_sentences = [
            s for s in sentences
            if primary.lower() in s.lower() or any(w in s.lower() for w in p_words)
        ]

        secondary = None
        for cand in concepts:
            if self._are_concepts_related(primary, cand, sentences):
                secondary = cand
                break

        return primary, secondary, focused_sentences or sentences

    def _has_procedural_or_math_evidence(self, sentences: List[str]) -> bool:
        joined = " ".join(sentences).lower()
        return any(
            marker in joined
            for marker in ("mod ", "equation", "algorithm", "rounds", "step", "phase", "key", "bit", "o(", "recurrence", "query")
        )

    def _sanitize_course_name(self, raw_course: str) -> str:
        c = (raw_course or "").strip()
        if not c or c.lower() in {"assigned course", "academic course", "course", "subject"}:
            return ""
        return c

    async def generate_json(self, prompt: str, system_prompt: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        bloom_match = re.search(r'Bloom.*?:\s*([A-Za-z]+)', prompt, re.IGNORECASE)
        co_match = re.search(r'Course Outcome.*?:\s*(CO[0-9]+)', prompt, re.IGNORECASE)
        marks_match = re.search(r'Total Marks.*?:\s*([0-9]+)|Marks.*?:\s*([0-9]+)', prompt, re.IGNORECASE)
        unit_match = re.search(r'Unit.*?:\s*([0-9]+)', prompt, re.IGNORECASE)
        difficulty_match = re.search(r'Difficulty.*?:\s*([A-Za-z]+)', prompt, re.IGNORECASE)
        qtype_match = re.search(r'Question Type.*?:\s*([^\n]+)', prompt, re.IGNORECASE)
        course_match = re.search(r'Course\s*:\s*([^\n]+)', prompt, re.IGNORECASE)
        qnum_match = re.search(r'Question Number.*?:\s*([0-9]+)', prompt, re.IGNORECASE)

        bloom_level = bloom_match.group(1).capitalize() if bloom_match else "Understand"
        if bloom_level not in BLOOM_ACTION_VERBS:
            bloom_level = "Understand"

        co = co_match.group(1).upper() if co_match else "CO1"
        marks = int(marks_match.group(1) or marks_match.group(2)) if marks_match else 10
        unit = int(unit_match.group(1)) if unit_match else 1
        difficulty = difficulty_match.group(1).capitalize() if difficulty_match else "Medium"
        qtype = qtype_match.group(1).strip() if qtype_match else "Descriptive"
        course_name = self._sanitize_course_name(course_match.group(1) if course_match else "")
        question_number = int(qnum_match.group(1)) if qnum_match else 1

        context_match = re.search(
            r'RETRIEVED ACADEMIC CONTEXT:\s*([\s\S]*?)(?:OUTPUT JSON SCHEMA:|$)',
            prompt,
            re.IGNORECASE,
        )
        context = context_match.group(1).strip() if context_match else ""
        raw_chunks = [c.strip() for c in re.split(r'\n---+\n', context) if c.strip()]
        slot_idx = max(0, question_number - 1)

        primary_concept = None
        secondary_concept = None
        evidence_sentences: List[str] = []

        for offset in range(len(raw_chunks)):
            chunk = raw_chunks[(slot_idx + offset) % len(raw_chunks)]
            pc, sc, sents = self._pick_coherent_topic(chunk, slot_idx, course_name)
            if pc:
                primary_concept, secondary_concept, evidence_sentences = pc, sc, sents
                break

        body_text = self._strip_source_headers(context)
        if len(body_text) < 15 or not primary_concept:
            return {
                "question_text": "",
                "sub_questions": None,
                "insufficient_context": True,
                "needs_review": True,
                "error": f"Insufficient retrieved syllabus or textbook context for Unit {unit} ({co}).",
                "unit": unit,
                "marks": marks,
                "difficulty": difficulty,
                "bloom_level": bloom_level,
                "course_outcome": co,
                "question_type": qtype,
                "source_topics": [],
                "reasoning": f"Insufficient retrieved context for Unit {unit} ({co}) to synthesize a grounded question.",
            }

        course_phrase = f" in {course_name}" if course_name else ""
        verb_list = BLOOM_ACTION_VERBS.get(bloom_level, BLOOM_ACTION_VERBS["Understand"])
        verb = verb_list[slot_idx % len(verb_list)]
        has_proc = self._has_procedural_or_math_evidence(evidence_sentences)
        sub_questions = None

        # Evidence-to-question transformation (no raw statement appending)
        if marks <= 2:
            if bloom_level == "Remember":
                question_text = f"{verb} {primary_concept} and state its primary role{course_phrase}."
            elif bloom_level == "Understand":
                question_text = f"{verb} {primary_concept}{course_phrase}."
            elif bloom_level == "Apply":
                if has_proc:
                    question_text = f"Trace the core execution steps of {primary_concept} using a brief example."
                else:
                    question_text = f"Illustrate a practical scenario where {primary_concept} is applied{course_phrase}."
            elif bloom_level == "Analyze":
                if secondary_concept:
                    question_text = f"Differentiate between {primary_concept} and {secondary_concept} on one key structural property."
                else:
                    question_text = f"Identify two operational trade-offs or constraints of {primary_concept}."
            elif bloom_level == "Evaluate":
                question_text = f"State one key strength and one limitation of {primary_concept}{course_phrase}."
            else:  # Create
                question_text = f"Outline the essential components required to configure {primary_concept}{course_phrase}."
        elif marks <= 5:
            if bloom_level == "Remember":
                question_text = f"{verb} {primary_concept} and summarize its core components and structural properties{course_phrase}."
            elif bloom_level == "Understand":
                question_text = f"{verb} {primary_concept} and its phase-by-phase operation{course_phrase}."
            elif bloom_level == "Apply":
                if has_proc:
                    question_text = f"{verb} {primary_concept} on a sample input, showing each intermediate step clearly."
                else:
                    question_text = f"{verb} {primary_concept} to a practical problem{course_phrase} and explain the execution flow."
            elif bloom_level == "Analyze":
                if secondary_concept:
                    question_text = f"Compare and contrast {primary_concept} with {secondary_concept} in terms of mechanism, overhead, and guarantees."
                else:
                    question_text = f"{verb} {primary_concept}, examining its internal steps, assumptions, and failure modes."
            elif bloom_level == "Evaluate":
                question_text = f"{verb} {primary_concept}{course_phrase}, justifying the conditions under which it is preferred."
            else:  # Create
                question_text = f"{verb} a structured workflow utilizing {primary_concept}{course_phrase}, specifying its components and constraints."
        else:
            part_a_marks = marks // 2
            part_b_marks = marks - part_a_marks
            part_b_topic = secondary_concept or primary_concept

            if bloom_level == "Remember":
                part_a = f"{verb} {primary_concept} and describe its foundational structure{course_phrase}."
                part_b = f"Explain the key properties, parameters, and operational rules of {part_b_topic}."
            elif bloom_level == "Understand":
                part_a = f"{verb} {primary_concept} and its phase-by-phase operation{course_phrase}."
                part_b = f"Discuss the practical significance and operational guarantees provided by {part_b_topic}."
            elif bloom_level == "Apply":
                if has_proc:
                    part_a = f"Explain the procedural steps of {primary_concept}{course_phrase}."
                    part_b = f"Trace {part_b_topic} on a concrete example, showing intermediate states and final output."
                else:
                    part_a = f"Describe the operational mechanism of {primary_concept}{course_phrase}."
                    part_b = f"Demonstrate how {part_b_topic} is applied to solve a practical deployment problem."
            elif bloom_level == "Analyze":
                part_a = f"Deconstruct the internal workflow of {primary_concept}{course_phrase}."
                if secondary_concept:
                    part_b = f"Compare and contrast {primary_concept} and {secondary_concept} in terms of complexity, guarantees, and trade-offs."
                else:
                    part_b = f"Analyze the structural bottlenecks, edge cases, and trade-offs of {primary_concept}."
            elif bloom_level == "Evaluate":
                part_a = f"Explain the architectural role and assumptions of {primary_concept}{course_phrase}."
                part_b = f"{verb} {part_b_topic} under varying workload, reliability, and security requirements."
            else:  # Create
                part_a = f"Explain the design requirements and components of {primary_concept}{course_phrase}."
                part_b = f"{verb} an end-to-end solution incorporating {part_b_topic} and justify your architectural choices."

            sub_questions = [
                {"letter": "a", "text": part_a.strip(), "marks": part_a_marks},
                {"letter": "b", "text": part_b.strip(), "marks": part_b_marks},
            ]
            question_text = f"(a) {part_a.strip()}\n(b) {part_b.strip()}"

        source_topics = [primary_concept]
        if secondary_concept and secondary_concept != primary_concept:
            source_topics.append(secondary_concept)

        return {
            "question_text": question_text.strip(),
            "sub_questions": sub_questions,
            "insufficient_context": False,
            "needs_review": False,
            "unit": unit,
            "marks": marks,
            "difficulty": difficulty,
            "bloom_level": bloom_level,
            "course_outcome": co,
            "question_type": qtype,
            "source_topics": source_topics,
            "reasoning": (
                f"Synthesized from retrieved Unit {unit} context using concept '{primary_concept}' "
                f"with {bloom_level} Bloom verb '{verb}' aligned to {co}."
            ),
        }
