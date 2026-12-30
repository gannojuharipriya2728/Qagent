from typing import List, Dict, Any, Optional, Set
from app.services.rag.vector_store import vector_store
from app.services.rag.document_processor import DocumentProcessor
from app.services.agents.requirement_agent import PlannedQuestionSlot


class RetrievalResult:
    def __init__(
        self,
        assembled_context: str,
        source_documents: List[Dict[str, Any]],
        source_topics: List[str],
    ):
        self.assembled_context = assembled_context
        self.source_documents = source_documents
        self.source_topics = source_topics


class RAGRetrievalAgent:
    """
    Agent 2: Retrieval Agent
    Performs metadata-filtered semantic search over academic resources to supply grounded context.
    """

    @staticmethod
    def build_retrieval_query(
        slot: PlannedQuestionSlot,
        unit_topics: Optional[str] = None,
    ) -> str:
        """
        Constructs a clean textual retrieval query focused on curriculum topics
        rather than exam metadata (question_type, CO code, Bloom level).
        """
        cleaned_topics = (unit_topics or "").strip()
        if cleaned_topics:
            return f"Unit {slot.unit_number} {cleaned_topics}"
        return f"Unit {slot.unit_number} core concepts definitions principles mechanisms"

    @staticmethod
    async def retrieve_context_for_slot(
        slot: PlannedQuestionSlot,
        course_id: int,
        unit_topics: Optional[str] = None,
        top_k: int = 5,
        used_chunk_ids: Optional[Set[str]] = None,
        used_topics: Optional[Set[str]] = None,
    ) -> RetrievalResult:
        query = RAGRetrievalAgent.build_retrieval_query(slot=slot, unit_topics=unit_topics)

        # Fetch a wider candidate pool so diversification can prefer unused chunks
        # without sacrificing unit/course relevance.
        used_count = len(used_chunk_ids) if used_chunk_ids else 0
        candidate_k = max(top_k * 3, top_k + used_count, 10)

        # 1. Search with strict Course + Unit metadata filtering
        candidates = await vector_store.similarity_search(
            query=query,
            k=candidate_k,
            course_id=course_id,
            unit_number=slot.unit_number,
        )

        # 2. Only widen to course-wide search if NO unit-matched chunks exist at all.
        # Never pad a unit-matched result with unrelated chunks from other units.
        if not candidates:
            course_candidates = await vector_store.similarity_search(
                query=query,
                k=candidate_k,
                course_id=course_id,
            )
            # Keep only chunks with positive relevance and compatible unit (same or unset)
            candidates = [
                c
                for c in course_candidates
                if c.get("similarity_score", 0.0) > 0.05
                and (
                    (c.get("metadata") or {}).get("unit_number") in (None, slot.unit_number)
                )
            ]

        # 3. Controlled chunk diversification: prefer unused chunks & unseen topics first,
        # then backfill from previously used chunks if needed to reach top_k.
        if used_chunk_ids is not None:
            fresh_topic_chunks = []
            other_unused_chunks = []
            reused_chunks = []

            for c in candidates:
                doc_id = c.get("doc_id")
                topic = (c.get("metadata") or {}).get("topic") or ""
                if doc_id not in used_chunk_ids:
                    if used_topics is not None and topic and topic not in used_topics:
                        fresh_topic_chunks.append(c)
                    else:
                        other_unused_chunks.append(c)
                else:
                    reused_chunks.append(c)

            ordered = fresh_topic_chunks + other_unused_chunks + reused_chunks
            chunks = ordered[:top_k]
        else:
            chunks = candidates[:top_k]

        # Format retrieved context and update per-session tracking sets
        context_blocks = []
        source_documents = []
        source_topics = []

        for c in chunks:
            meta = c.get("metadata", {})
            doc_id = c.get("doc_id")
            doc_name = meta.get("file_name", "Academic Resource")
            page = meta.get("page_number", 1)
            chunk_unit = meta.get("unit_number") or slot.unit_number
            raw_topic = meta.get("topic") or ""
            topic = (
                raw_topic
                if raw_topic and raw_topic.lower() not in {"assigned course", "curriculum syllabus"}
                else f"Unit {chunk_unit} Subject Matter"
            )
            score = c.get("similarity_score", 0.85)
            cleaned_content = DocumentProcessor.clean_text(c.get("content", ""))
            if not cleaned_content:
                continue

            if used_chunk_ids is not None and doc_id:
                used_chunk_ids.add(doc_id)
            if used_topics is not None and raw_topic:
                used_topics.add(raw_topic)

            context_blocks.append(
                f"[Source: {doc_name} | Unit: {chunk_unit} | Page: {page} | Topic: {topic}]\n{cleaned_content}"
            )

            source_documents.append({
                "document_name": doc_name,
                "document_type": meta.get("document_type", "textbook"),
                "page": page,
                "unit_number": chunk_unit,
                "topic": topic,
                "similarity_score": score,
                "chunk_id": doc_id,
                "course_id": meta.get("course_id") or course_id,
                "course_code": meta.get("course_code"),
            })

            if topic and topic not in source_topics:
                source_topics.append(topic)

        # Fallback if vector store has no chunks yet for this unit
        if not context_blocks:
            default_topic = (
                unit_topics.strip()
                if unit_topics and unit_topics.strip()
                else f"Unit {slot.unit_number} Core Syllabus"
            )
            context_blocks.append(f"[Official Syllabus | Unit: {slot.unit_number}]\n{default_topic}")
            source_topics.append(default_topic)
            source_documents.append({
                "document_name": "Official Course Syllabus",
                "document_type": "syllabus",
                "page": 1,
                "unit_number": slot.unit_number,
                "topic": default_topic,
                "similarity_score": 1.0,
                "chunk_id": f"syllabus_unit_{slot.unit_number}",
                "course_id": course_id,
                "course_code": None,
            })

        assembled = "\n\n---\n\n".join(context_blocks)
        return RetrievalResult(
            assembled_context=assembled,
            source_documents=source_documents,
            source_topics=source_topics,
        )
