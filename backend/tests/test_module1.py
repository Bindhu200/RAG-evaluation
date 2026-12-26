import io
import docx
import pytest
from app.ingestion import DocumentError, chunk, extract

TEXT = "Retrieval augmented generation needs good chunks. " * 100

@pytest.mark.parametrize("size", [500, 1000, 1500])
def test_chunk_offsets_and_size(size):
    chunks = chunk(TEXT.strip(), size, 100)
    assert all(len(c["text"]) <= size for c in chunks)
    assert all(TEXT[c["start"]:c["end"]] == c["text"] for c in chunks)

def test_bad_overlap():
    with pytest.raises(DocumentError):
        chunk(TEXT, 500, 500)

def test_docx():
    d, buf = docx.Document(), io.BytesIO()
    d.add_paragraph("Hello from Word")
    d.save(buf)
    assert extract("a.docx", buf.getvalue())[0] == "Hello from Word"

@pytest.mark.parametrize("name,data", [("a.exe", b"x"), ("a.pdf", b"broken"), ("a.txt", b"  ")])
def test_bad_files(name, data):
    with pytest.raises(DocumentError):
        extract(name, data)

def test_api_flow(client):
    assert client.get("/health").status_code == 200
    files = {"file": ("a.txt", TEXT.encode())}
    r = client.post("/documents", files=files)
    assert r.status_code == 201
    assert client.post("/documents", files=files).status_code == 409
    assert len(client.get("/documents").json()) == 1
    assert client.get(f"/documents/{r.json()['id']}/chunks?chunk_size=500").json()["count"] > 1
    assert client.get("/documents/999/chunks").status_code == 404
