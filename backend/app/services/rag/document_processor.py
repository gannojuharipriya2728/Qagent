import os
import re
from typing import List, Dict, Any
from pypdf import PdfReader
from docx import Document

class ProcessedDocument:
    def __init__(self, full_text: str, pages: List[Dict[str, Any]], metadata: Dict[str, Any]):
        self.full_text = full_text
        self.pages = pages  # [{"page_number": int, "text": str}]
        self.metadata = metadata

class DocumentProcessor:
    _BOILERPLATE_LINE_PATTERNS = [
        re.compile(r'^\s*page\s*\d+(?:\s*(?:of|/)\s*\d+)?\s*$', re.IGNORECASE),
        re.compile(r'^\s*---\s*section\s+[a-z0-9]+.*---\s*$', re.IGNORECASE),
        re.compile(r'^\s*section\s*[-:]?\s*[a-z]\b.*(?:\(compulsory\)|\(descriptive\)|marks)?\s*$', re.IGNORECASE),
        re.compile(r'^\s*(?:max\.?\s*marks|duration|time\s*allowed|instructions)\s*:', re.IGNORECASE),
        re.compile(r'^\s*answer\s+(?:all|any)\s+(?:\d+|one|two|three|four|five)\s+questions?', re.IGNORECASE),
        re.compile(r'^\s*(?:part\s*\(?[a-z]\)?\s*[:\-]?\s*\d+\s*marks?|q\.?\s*no\.?\s*question\s+description)\s*$', re.IGNORECASE),
        re.compile(r'^\s*(?:course\s+code|course\s+name|assigned\s+course)\s*:\s*.*$', re.IGNORECASE),
        re.compile(r'^\s*verified\s+by\s+qagent\b.*$', re.IGNORECASE),
    ]

    @classmethod
    def clean_text(cls, text: str) -> str:
        if not text:
            return ""
        # Remove null bytes, normalize line endings and inline whitespace
        text = text.replace('\x00', ' ')
        text = re.sub(r'\r\n', '\n', text)

        cleaned_lines: List[str] = []
        for raw_line in text.split('\n'):
            line = re.sub(r'[ \t]+', ' ', raw_line).strip()
            if not line:
                cleaned_lines.append('')
                continue
            # Strip inline marks/question-number prefixes like "[5M]" or "1."
            line = re.sub(r'\[\s*\d+\s*(?:M|Marks?)\s*\]', '', line, flags=re.IGNORECASE).strip()
            if any(pat.match(line) for pat in cls._BOILERPLATE_LINE_PATTERNS):
                continue
            if line.lower() in {"assigned course", "curriculum syllabus", "long answer", "short answer"}:
                continue
            cleaned_lines.append(line)

        result = '\n'.join(cleaned_lines)
        result = re.sub(r'\n{3,}', '\n\n', result)
        return result.strip()

    @classmethod
    def process_pdf(cls, file_path: str) -> ProcessedDocument:
        pages = []
        full_text_parts = []
        
        try:
            reader = PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                page_text = page.extract_text() or ""
                cleaned = cls.clean_text(page_text)
                if cleaned:
                    pages.append({"page_number": idx + 1, "text": cleaned})
                    full_text_parts.append(cleaned)
        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")

        full_text = "\n\n".join(full_text_parts)
        return ProcessedDocument(
            full_text=full_text,
            pages=pages,
            metadata={"page_count": len(pages), "file_type": "pdf"}
        )

    @classmethod
    def process_docx(cls, file_path: str) -> ProcessedDocument:
        pages = []
        full_text_parts = []
        
        try:
            doc = Document(file_path)
            # Estimate pages/sections based on paragraph counts
            current_page_text = []
            page_num = 1
            
            for para in doc.paragraphs:
                text = cls.clean_text(para.text)
                if text:
                    current_page_text.append(text)
                    if len(current_page_text) >= 15:  # ~1 page estimation
                        page_content = "\n".join(current_page_text)
                        pages.append({"page_number": page_num, "text": page_content})
                        full_text_parts.append(page_content)
                        current_page_text = []
                        page_num += 1
            
            if current_page_text:
                page_content = "\n".join(current_page_text)
                pages.append({"page_number": page_num, "text": page_content})
                full_text_parts.append(page_content)
        except Exception as e:
            raise ValueError(f"Failed to extract text from DOCX: {str(e)}")

        full_text = "\n\n".join(full_text_parts)
        return ProcessedDocument(
            full_text=full_text,
            pages=pages,
            metadata={"page_count": len(pages), "file_type": "docx"}
        )

    @classmethod
    def process_txt(cls, file_path: str) -> ProcessedDocument:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception as e:
            raise ValueError(f"Failed to read TXT file: {str(e)}")

        cleaned = cls.clean_text(content)
        # Split into logical sections/pages of ~500 words
        paragraphs = cleaned.split("\n\n")
        pages = []
        current_chunk = []
        current_word_count = 0
        page_num = 1

        for p in paragraphs:
            p_clean = p.strip()
            if not p_clean:
                continue
            words = len(p_clean.split())
            current_chunk.append(p_clean)
            current_word_count += words
            if current_word_count >= 300:
                pages.append({"page_number": page_num, "text": "\n\n".join(current_chunk)})
                current_chunk = []
                current_word_count = 0
                page_num += 1

        if current_chunk:
            pages.append({"page_number": page_num, "text": "\n\n".join(current_chunk)})

        return ProcessedDocument(
            full_text=cleaned,
            pages=pages,
            metadata={"page_count": len(pages), "file_type": "txt"}
        )

    @classmethod
    def process_file(cls, file_path: str, file_type: str) -> ProcessedDocument:
        ext = file_type.lower().replace(".", "")
        if ext == "pdf":
            return cls.process_pdf(file_path)
        elif ext in ["docx", "doc"]:
            return cls.process_docx(file_path)
        elif ext in ["txt", "md", "csv"]:
            return cls.process_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_type}. Supported: PDF, DOCX, TXT")
