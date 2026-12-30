import re
from typing import List, Dict, Any, Optional


class ChunkResult:
    def __init__(
        self,
        chunk_index: int,
        content: str,
        page_number: Optional[int],
        unit_number: Optional[int],
        topic: Optional[str],
        token_count: int,
    ):
        self.chunk_index = chunk_index
        self.content = content
        self.page_number = page_number
        self.unit_number = unit_number
        self.topic = topic
        self.token_count = token_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_index": self.chunk_index,
            "content": self.content,
            "page_number": self.page_number,
            "unit_number": self.unit_number,
            "topic": self.topic,
            "token_count": self.token_count,
        }


class AcademicChunker:
    _GENERIC_TOPIC_TERMS = {
        "assigned course",
        "curriculum syllabus",
        "long answer",
        "short answer",
        "section a",
        "section b",
        "compulsory",
        "descriptive",
        "instructions",
        "examination",
    }

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _is_valid_topic_heading(self, line: str) -> bool:
        low = line.lower().strip()
        if not (3 < len(line) < 80):
            return False
        if low in self._GENERIC_TOPIC_TERMS:
            return False
        if re.match(r'^(?:section|part|page|q\.?\s*no|marks|duration)\b', low):
            return False
        return True

    def _infer_unit_and_topic(
        self, text: str, default_unit: Optional[int] = None
    ) -> tuple[Optional[int], Optional[str]]:
        unit_match = re.search(r'(?:unit|module|chapter)\s*[-:]?\s*([0-9ivx]+)', text, re.IGNORECASE)
        unit_num = default_unit
        if unit_match:
            val = unit_match.group(1).lower()
            roman_map = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6}
            if val in roman_map:
                unit_num = roman_map[val]
            elif val.isdigit():
                unit_num = int(val)

        topic = None
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        for line in lines[:4]:
            candidate = line.replace('#', '').strip()
            if not candidate.endswith('.') and self._is_valid_topic_heading(candidate):
                topic = candidate
                break

        if not topic and lines:
            for line in lines:
                cleaned = re.sub(r'^(?:unit|module|chapter)\s*[0-9ivx]+\s*[-:]?\s*', '', line, flags=re.IGNORECASE).strip()
                if len(cleaned) > 5 and cleaned.lower() not in self._GENERIC_TOPIC_TERMS:
                    topic = " ".join(cleaned.split()[:6])
                    break

        return unit_num, topic

    def _split_coherent_blocks(self, page_text: str) -> List[str]:
        """Split text into coherent paragraph/sentence blocks within chunk_size."""
        paragraphs = [p.strip() for p in re.split(r'\n{2,}', page_text) if p.strip()]
        blocks: List[str] = []
        current_parts: List[str] = []
        current_words = 0

        for para in paragraphs:
            para_words = len(para.split())
            if para_words > self.chunk_size:
                if current_parts:
                    blocks.append("\n\n".join(current_parts))
                    current_parts = []
                    current_words = 0
                words = para.split()
                start = 0
                while start < len(words):
                    end = min(start + self.chunk_size, len(words))
                    blocks.append(" ".join(words[start:end]))
                    if end == len(words):
                        break
                    start += max(1, self.chunk_size - self.chunk_overlap)
            elif current_words + para_words <= self.chunk_size:
                current_parts.append(para)
                current_words += para_words
            else:
                if current_parts:
                    blocks.append("\n\n".join(current_parts))
                current_parts = [para]
                current_words = para_words

        if current_parts:
            blocks.append("\n\n".join(current_parts))
        return blocks

    def chunk_document(
        self, pages: List[Dict[str, Any]], default_unit: Optional[int] = None
    ) -> List[ChunkResult]:
        chunks: List[ChunkResult] = []
        chunk_idx = 0

        for page_data in pages:
            page_num = page_data.get("page_number", 1)
            page_text = page_data.get("text", "")
            if not page_text.strip():
                continue

            blocks = self._split_coherent_blocks(page_text)
            for block in blocks:
                unit_num, topic = self._infer_unit_and_topic(block, default_unit)
                chunks.append(
                    ChunkResult(
                        chunk_index=chunk_idx,
                        content=block.strip(),
                        page_number=page_num,
                        unit_number=unit_num,
                        topic=topic,
                        token_count=len(block.split()),
                    )
                )
                chunk_idx += 1

        return chunks
