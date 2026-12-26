import hashlib, logging
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, UploadFile
from sqlalchemy import select, text as sql
from sqlalchemy.orm import Session
from .config import settings
from .db import Base, Document, engine, get_db
from .ingestion import DocumentError, chunk, extract

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("rag")

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield

app = FastAPI(title="Adaptive RAG Evaluation Framework", lifespan=lifespan)

def info(d: Document) -> dict:
    return {"id": d.id, "filename": d.filename, "pages": d.pages, "char_count": d.char_count}

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(sql("SELECT 1"))
    return {"status": "ok"}

@app.post("/documents", status_code=201)
def upload(file: UploadFile, db: Session = Depends(get_db)):
    limit = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File is larger than {settings.max_upload_mb} MB.")
    digest = hashlib.sha256(data).hexdigest()
    if db.scalar(select(Document).where(Document.sha256 == digest)):
        raise HTTPException(409, "This file was already uploaded.")
    try:
        body, pages = extract(file.filename or "", data)
    except DocumentError as exc:
        log.warning("Rejected %s: %s", file.filename, exc)
        raise HTTPException(422, str(exc))
    doc = Document(filename=file.filename, sha256=digest, pages=pages, char_count=len(body), text=body)
    db.add(doc)
    db.commit()
    return info(doc)

@app.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    return [info(d) for d in db.scalars(select(Document).order_by(Document.id))]

@app.get("/documents/{doc_id}/chunks")
def preview_chunks(doc_id: int, chunk_size: int = 1000, overlap: int = 100, db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    try:
        chunks = chunk(doc.text, chunk_size, overlap)
    except DocumentError as exc:
        raise HTTPException(422, str(exc))
    return {"count": len(chunks), "chunks": chunks}
