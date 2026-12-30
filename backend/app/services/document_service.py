import io
import logging
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple

from app.services.vector_store import embed_text, rank_chunks_semantically

logger = logging.getLogger("document_service")

ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "txt", "md"}

try:
    from pypdf import PdfReader  # type: ignore

    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    from pdfminer.high_level import extract_pages as pdfminer_extract_pages  # type: ignore
    from pdfminer.layout import LTTextContainer  # type: ignore

    HAS_PDFMINER = True
except ImportError:
    HAS_PDFMINER = False


def is_binary_garbage(text: str) -> bool:
    """Detects raw compressed PDF/Office binary streams accidentally decoded as text."""
    if not text or not text.strip():
        return True
    sample = text[:600]
    if sample.lstrip().startswith("%PDF-"):
        return True
    non_ascii = sum(1 for ch in sample if ord(ch) > 127 or (ord(ch) < 32 and ch not in "\n\r\t\f"))
    ratio = non_ascii / max(1, len(sample))
    if ratio > 0.12:
        return True
    # Readable prose should contain real alphabetic words
    words = re.findall(r"[A-Za-z]{2,}", sample)
    return len(sample) > 80 and len(words) < 5


class DocumentService:
    @staticmethod
    def _extract_docx_pages(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extracts text from DOCX using stdlib zipfile + XML (handles paragraphs & manual page breaks)."""
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        pages: List[Tuple[int, str]] = []
        current_lines: List[str] = []
        page_num = 1

        for para in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
            parts: List[str] = []
            page_break = False
            for node in para.iter():
                tag = node.tag.split("}")[-1]
                if tag == "t" and node.text:
                    parts.append(node.text)
                elif tag == "br" and node.attrib.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type") == "page":
                    page_break = True
            line = "".join(parts).strip()
            if line:
                current_lines.append(line)
            if page_break and current_lines:
                pages.append((page_num, "\n".join(current_lines)))
                page_num += 1
                current_lines = []

        if current_lines:
            pages.append((page_num, "\n".join(current_lines)))
        return pages

    @staticmethod
    def _extract_pptx_slides(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extracts slide-by-slide text from PPTX using stdlib zipfile + XML."""
        pages: List[Tuple[int, str]] = []
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
            slide_names = [
                n for n in zf.namelist()
                if re.match(r"^ppt/slides/slide\d+\.xml$", n)
            ]
            slide_names.sort(key=lambda n: int(re.findall(r"\d+", n)[-1]))
            for idx, name in enumerate(slide_names, start=1):
                xml_bytes = zf.read(name)
                root = ET.fromstring(xml_bytes)
                texts = [
                    node.text.strip()
                    for node in root.iter()
                    if node.tag.endswith("}t") and node.text and node.text.strip()
                ]
                if texts:
                    pages.append((idx, "\n".join(texts)))
        return pages

    @staticmethod
    def _extract_pdf_with_pdfminer(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extracts clean readable text per page using pdfminer.six."""
        pages: List[Tuple[int, str]] = []
        for idx, page_layout in enumerate(pdfminer_extract_pages(io.BytesIO(file_bytes)), start=1):
            parts: List[str] = []
            for element in page_layout:
                if isinstance(element, LTTextContainer):
                    t = element.get_text().strip()
                    if t:
                        parts.append(t)
            joined = "\n".join(parts).strip()
            if joined and not is_binary_garbage(joined):
                pages.append((idx, joined))
        return pages

    @classmethod
    def extract_pages_from_bytes(cls, file_bytes: bytes, file_type: str = "txt") -> List[Tuple[int, str]]:
        """Returns list of (page_number, text) tuples for PDF, DOCX, PPTX, TXT/MD.
        Never falls back to indexing raw binary PDF/Office bytes as corrupted text.
        """
        ft = file_type.lower().lstrip(".")

        if ft == "pdf":
            if HAS_PYPDF:
                try:
                    reader = PdfReader(io.BytesIO(file_bytes))
                    pages: List[Tuple[int, str]] = []
                    for idx, page in enumerate(reader.pages, start=1):
                        txt = (page.extract_text() or "").strip()
                        if txt and not is_binary_garbage(txt):
                            pages.append((idx, txt))
                    if pages:
                        return pages
                except Exception as exc:
                    logger.warning("pypdf extraction failed: %s", exc)

            if HAS_PDFMINER:
                try:
                    pages = cls._extract_pdf_with_pdfminer(file_bytes)
                    if pages:
                        return pages
                except Exception as exc:
                    logger.warning("pdfminer extraction failed: %s", exc)

            raise ValueError(
                "Could not extract readable text from this PDF. "
                "If it is a scanned image PDF, run OCR first or upload a text-based PDF/DOCX/TXT."
            )

        if ft == "docx":
            try:
                pages = cls._extract_docx_pages(file_bytes)
                if pages:
                    return pages
            except Exception as exc:
                logger.warning("DOCX extraction failed: %s", exc)
            raise ValueError("Could not extract readable text from this DOCX file.")

        if ft == "pptx":
            try:
                pages = cls._extract_pptx_slides(file_bytes)
                if pages:
                    return pages
            except Exception as exc:
                logger.warning("PPTX extraction failed: %s", exc)
            raise ValueError("Could not extract readable text from this PPTX file.")

        # Plain text / Markdown
        decoded = file_bytes.decode("utf-8", errors="ignore")
        # Strip non-printable binary bytes while preserving \f (form-feed) page breaks
        cleaned = re.sub(r"[\x00-\x08\x0b\x0e-\x1f\x7f]+", " ", decoded).strip()
        if not cleaned or is_binary_garbage(cleaned):
            raise ValueError("Uploaded file appears to be empty or binary.")
        if "\f" in cleaned:
            parts = [p.strip() for p in cleaned.split("\f") if p.strip()]
            return [(i, p) for i, p in enumerate(parts, start=1)]
        words = cleaned.split()
        page_size = 350
        pages = []
        for i in range(0, len(words), page_size):
            pages.append((i // page_size + 1, " ".join(words[i : i + page_size])))
        return pages or [(1, cleaned)]

    @classmethod
    def extract_text_from_bytes(cls, file_bytes: bytes, file_type: str = "pdf") -> str:
        pages = cls.extract_pages_from_bytes(file_bytes, file_type)
        return "\n\n".join(text for _, text in pages)

    @staticmethod
    def create_chunks_with_pages(
        pages: List[Tuple[int, str]],
        chunk_words: int = 220,
        overlap: int = 40,
    ) -> List[Dict[str, Any]]:
        """Creates overlapping chunks retaining exact page/slide citations and dense embeddings."""
        result: List[Dict[str, Any]] = []
        chunk_idx = 0
        for page_num, text in pages:
            words = text.split()
            if not words:
                continue
            step = max(1, chunk_words - overlap)
            for start in range(0, len(words), step):
                piece = " ".join(words[start : start + chunk_words]).strip()
                if not piece or is_binary_garbage(piece):
                    continue
                result.append(
                    {
                        "chunk_index": chunk_idx,
                        "page_number": page_num,
                        "text": piece,
                        "embedding_json": embed_text(piece),
                    }
                )
                chunk_idx += 1
                if start + chunk_words >= len(words):
                    break
        return result

    @staticmethod
    def create_chunks(text: str, chunk_size: int = 220, overlap: int = 40) -> List[str]:
        words = text.split()
        if not words:
            return []
        step = max(1, chunk_size - overlap)
        return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), step)]

    @staticmethod
    def find_relevant_chunks(query: str, chunks: List[str], top_k: int = 3) -> List[str]:
        if not chunks:
            return []
        dicts = [{"text": c, "page_number": 1, "chunk_index": i} for i, c in enumerate(chunks)]
        ranked = rank_chunks_semantically(query, dicts, top_k=top_k)
        return [r["text"] for r in ranked]

    @staticmethod
    def build_summaries_from_text(title: str, pages: List[Tuple[int, str]]) -> Dict[str, Any]:
        """Builds extractive, grounded summaries strictly from the uploaded document text."""
        full_text = "\n".join(text for _, text in pages)
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+|\n+", full_text)
            if len(s.strip()) > 25
        ]
        word_freq: Dict[str, int] = {}
        for w in re.findall(r"[a-zA-Z]{4,}", full_text.lower()):
            if w in {"this", "that", "with", "from", "have", "were", "their", "which", "about", "there", "these"}:
                continue
            word_freq[w] = word_freq.get(w, 0) + 1

        def _sent_score(s: str) -> float:
            ws = re.findall(r"[a-zA-Z]{4,}", s.lower())
            if not ws:
                return 0.0
            return sum(word_freq.get(w, 0) for w in ws) / (len(ws) ** 0.7)

        ranked_sents = sorted(sentences[:200], key=_sent_score, reverse=True)
        top_key = ranked_sents[:6] if ranked_sents else [f"Uploaded content from {title}."]
        top_terms = [w for w, _ in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:8]]

        short_summary = (
            f"Grounded summary of '{title}' ({len(pages)} page(s), {len(full_text.split())} words). "
            f"Key terms: {', '.join(top_terms[:6]) or 'general notes'}. "
            f"{top_key[0][:220]}"
        )
        chapter_lines = []
        for pnum, ptxt in pages[:8]:
            first = ptxt.strip().replace("\n", " ")[:180]
            chapter_lines.append(f"**Page {pnum}**: {first}{'...' if len(ptxt) > 180 else ''}")
        detailed_summary = f"### Chapter / Page Breakdown — {title}\n\n" + "\n\n".join(chapter_lines)
        exam_summary = (
            f"### Exam Quick-Revision Sheet — {title}\n\n"
            f"- **Core Vocabulary to Define**: {', '.join(top_terms[:8]) or 'See key points'}\n"
            + "\n".join(f"- **High-Yield Fact {i+1}**: {pt[:190]}" for i, pt in enumerate(top_key[:4]))
        )
        podcast_script = (
            f"Host A: Welcome to your LearnMate AI Study Podcast on {title}.\n"
            f"Host B: Today we're reviewing {len(pages)} pages covering {', '.join(top_terms[:4]) or 'core concepts'}.\n"
            + "\n".join(
                f"Host {'A' if i % 2 == 0 else 'B'}: Point {i+1}: {pt[:220]}"
                for i, pt in enumerate(top_key[:5])
            )
            + "\nHost A: Wrap-up tip: Try generating a 5-question quiz or flashcards directly from these notes to lock in active recall."
        )
        return {
            "summary_short": short_summary,
            "summary_detailed": detailed_summary,
            "summary_exam": exam_summary,
            "key_points": [pt[:240] for pt in top_key[:6]],
            "podcast_script": podcast_script,
            "page_count": len(pages),
            "word_count": len(full_text.split()),
        }


document_service = DocumentService()
