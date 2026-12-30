import pytest
from app.services.agents.requirement_agent import PlannedQuestionSlot
from app.services.agents.validation_agent import ValidationAgent
from app.services.llm.deterministic_provider import DeterministicAcademicProvider


def _slot(
    qnum: int = 1,
    unit: int = 2,
    bloom: str = "Understand",
    co: str = "CO2",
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


@pytest.mark.asyncio
async def test_validator_rejects_all_nine_it701pc_failure_patterns():
    slot = _slot(qnum=1, unit=2, bloom="Understand", co="CO2", marks=5)

    failures = [
        # 1. Embedded previous question instructions
        "Explain Diffie-Hellman Key Exchange? Find the shared secret K.",
        # 2. Appended raw textbook definition
        "Explain ESP and state its purpose. Refer to the principle that ESP provides confidentiality and authentication.",
        # 3. Syllabus instruction / unit heading leak
        "Explain Avalanche Effect. UNIT I: Security Attacks and Classical Ciphers.",
        # 4. Unit heading in Public Key Cryptography
        "Describe UNIT II: Public Key Cryptography and key pairs.",
        # 5. Kerberos mixing unrelated X.509
        "Explain Kerberos KDC and X.509 Certificate Revocation Lists (CRL) together.",
        # 6. Incomplete DES fragment
        "Explain DES where the right half is XORed with the 48-bit subkey.",
        # 7. Diffie-Hellman mixing Totient Theorem
        "Explain Diffie-Hellman Key Exchange using Euler's Totient Theorem.",
        # 8. IPsec mixing SSL/TLS handshake
        "Compare IPsec ESP with SSL/TLS Handshake Protocol.",
        # 9. Bloom label used as subject concept
        "Explain the working principle of Evaluate in Information Security.",
    ]

    for bad_q in failures:
        res = await ValidationAgent.validate_question(
            slot,
            {"question_text": bad_q, "unit": 2, "course_outcome": "CO2"},
            existing_questions=[],
        )
        assert res.is_valid is False, f"Validator should reject: {bad_q}"


@pytest.mark.asyncio
async def test_deterministic_provider_prevents_it701pc_cross_topic_contamination():
    provider = DeterministicAcademicProvider()

    # Unit 2 chunk containing both Euler's Totient Theorem and Diffie-Hellman Key Exchange
    prompt_dh = """
Course: Information Security
Section: Section B
Question Number: 3
Unit: 2
Total Marks: 10
Difficulty: Medium
Target Bloom Level: Apply
Target Course Outcome: CO2
Question Type: Long Answer

RETRIEVED ACADEMIC CONTEXT:
[Source: IT701PC_Network_Security_Textbook.pdf | Unit: 2 | Page: 1 | Topic: RSA Mathematical Proof and Diffie-Hellman Exchange]
UNIT II: Public Key Cryptography Principles. Decryption computes M = C^d mod n by Euler's Totient Theorem.
The Diffie-Hellman Key Exchange enables two parties over an insecure channel to establish a shared secret: Alice picks private a and sends A = g^a mod p; Bob picks private b and sends B = g^b mod p.

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res = await provider.generate_json(prompt_dh)
    q = res["question_text"]
    assert res["insufficient_context"] is False
    assert "UNIT II" not in q
    assert "Refer to the principle" not in q
    assert not ("Diffie-Hellman" in q and "Totient" in q)

    # Unit 4 chunk containing both IPsec/ESP and SSL/TLS
    prompt_ipsec = """
Course: Information Security
Section: Section B
Question Number: 4
Unit: 4
Total Marks: 10
Difficulty: Medium
Target Bloom Level: Analyze
Target Course Outcome: CO4
Question Type: Long Answer

RETRIEVED ACADEMIC CONTEXT:
[Source: IT701PC_Syllabus.pdf | Unit: 4 | Page: 1 | Topic: IP Security (IPsec) & Web Security (SSL/TLS/SET)]
UNIT IV: IPsec provides network-layer security using Authentication Header (AH) and Encapsulating Security Payload (ESP).
Secure Sockets Layer (SSL) and Transport Layer Security (TLS) use the SSL Handshake Protocol at the transport layer.

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res_ipsec = await provider.generate_json(prompt_ipsec)
    q_ipsec = res_ipsec["question_text"]
    assert res_ipsec["insufficient_context"] is False
    assert "UNIT IV" not in q_ipsec
    assert not (("IPsec" in q_ipsec or "ESP" in q_ipsec) and ("SSL" in q_ipsec or "TLS" in q_ipsec))


@pytest.mark.asyncio
async def test_deterministic_provider_bloom_labels_never_become_concepts():
    provider = DeterministicAcademicProvider()
    prompt = """
Course: Information Security
Section: Section A
Question Number: 5
Unit: 5
Total Marks: 2
Difficulty: Easy
Target Bloom Level: Remember
Target Course Outcome: CO5
Question Type: Short Answer

RETRIEVED ACADEMIC CONTEXT:
[Source: IT701PC_Syllabus.pdf | Unit: 5 | Page: 1 | Topic: Firewalls & IDS]
UNIT V: Common Criteria for Information Technology Security Evaluation. Firewalls filter traffic using Packet Filtering Router and Stateful Inspection Firewall.

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res = await provider.generate_json(prompt)
    q = res["question_text"]
    assert "of Evaluate" not in q
    assert "of Evaluation" not in q
    assert "UNIT V" not in q


@pytest.mark.asyncio
async def test_deterministic_provider_dbms_remains_clean_and_coherent():
    provider = DeterministicAcademicProvider()
    prompt = """
Course: Database Management Systems
Section: Section B
Question Number: 2
Unit: 3
Total Marks: 10
Difficulty: Medium
Target Bloom Level: Analyze
Target Course Outcome: CO3
Question Type: Long Answer

RETRIEVED ACADEMIC CONTEXT:
[Source: CS401_DBMS_Standard_Text.pdf | Unit: 3 | Page: 1 | Topic: Functional Dependencies & BCNF Normalization]
A relation R is in Boyce-Codd Normal Form (BCNF) if for every non-trivial functional dependency X -> Y, X is a superkey of R.
A relation is in Third Normal Form (3NF) if for every X -> Y, either X is a superkey or Y is a prime attribute.

OUTPUT JSON SCHEMA:
{"question_text": "..."}
"""
    res = await provider.generate_json(prompt)
    q = res["question_text"]
    assert res["insufficient_context"] is False
    assert "Refer to the principle" not in q
    assert len(res["sub_questions"]) == 2
    assert sum(sq["marks"] for sq in res["sub_questions"]) == 10
