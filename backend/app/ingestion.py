import io, re
from pathlib import Path
import docx
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

class DocumentError(ValueError):
    pass

def clean(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # rejoin hyphenated line breaks
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()

def extract(filename: str, data: bytes) -> tuple[str, int | None]:
    ext = Path(filename).suffix.lower()
    if ext not in {".pdf", ".docx", ".txt"}:
        raise DocumentError("Only PDF, DOCX and TXT files are supported.")
    pages = None
    try:
        if ext == ".pdf":
            reader = PdfReader(io.BytesIO(data))
            pages = len(reader.pages)
            raw = "\n\n".join(p.extract_text() or "" for p in reader.pages)
        elif ext == ".docx":
            d = docx.Document(io.BytesIO(data))
            parts = [p.text for p in d.paragraphs]
            parts += [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows]
            raw = "\n\n".join(parts)
        else:
            raw = data.decode("utf-8-sig")
    except Exception as exc:
        raise DocumentError(f"Could not read this {ext} file. It may be damaged, encrypted or not UTF-8.") from exc
    text = clean(raw)
    if not text:
        raise DocumentError("No text found. Scanned PDFs need OCR, which is not supported.")
    return text, pages

def chunk(text: str, size: int, overlap: int) -> list[dict]:
    if size <= 0 or not 0 <= overlap < size:
        raise DocumentError("Need chunk_size > 0 and 0 <= overlap < chunk_size.")
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap, add_start_index=True)
    return [
        {"position": i, "start": d.metadata["start_index"],
         "end": d.metadata["start_index"] + len(d.page_content), "text": d.page_content}
        for i, d in enumerate(splitter.create_documents([text]))
    ]
