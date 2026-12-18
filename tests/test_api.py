import io

import fitz
from fastapi.testclient import TestClient

from api.index import app

client = TestClient(app)


def _create_sample_pdf(text: str = "DocuForge Studio Test Page") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def test_health_check():
    res = client.get("/api/py/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "online"
    assert "X-Process-Time-Ms" in res.headers


def test_reject_spoofed_pdf_signature():
    fake_pdf = io.BytesIO(b"NOT_A_REAL_PDF_CONTENT")
    res = client.post(
        "/api/py/compress",
        files={"file": ("malware.pdf", fake_pdf, "application/pdf")},
        data={"level": "recommended"},
    )
    assert res.status_code == 400
    assert "Invalid PDF file signature" in res.json()["detail"]


def test_reject_spoofed_docx_signature():
    fake_docx = io.BytesIO(b"FAKE_ZIP_HEADER")
    res = client.post(
        "/api/py/office-to-pdf",
        files={
            "file": (
                "fake.docx",
                fake_docx,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert res.status_code == 400
    assert "Invalid OpenXML" in res.json()["detail"]


def test_pdf_merge_and_compress_flow():
    pdf1 = _create_sample_pdf("Page One Content")
    pdf2 = _create_sample_pdf("Page Two Content")

    merge_res = client.post(
        "/api/py/merge",
        files=[
            ("files", ("one.pdf", io.BytesIO(pdf1), "application/pdf")),
            ("files", ("two.pdf", io.BytesIO(pdf2), "application/pdf")),
        ],
    )
    assert merge_res.status_code == 200
    assert merge_res.content.startswith(b"%PDF-")

    compress_res = client.post(
        "/api/py/compress",
        files={"file": ("merged.pdf", io.BytesIO(merge_res.content), "application/pdf")},
        data={"level": "recommended"},
    )
    assert compress_res.status_code == 200
    assert compress_res.content.startswith(b"%PDF-")


def test_pdf_to_markdown_conversion():
    sample_pdf = _create_sample_pdf("Heading Alpha\nSample body text for conversion.")
    res = client.post(
        "/api/py/pdf-to-md",
        files={"file": ("notes.pdf", io.BytesIO(sample_pdf), "application/pdf")},
    )
    assert res.status_code == 200
    assert "Heading Alpha" in res.text