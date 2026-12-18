# DocuForge Studio — Hybrid Document Engineering & Smart PDF Workspace

**DocuForge Studio** is an enterprise-ready, zero-storage document engineering web application built with **Next.js 14 (TypeScript)** and **FastAPI (Python)**. It combines client-side WebAssembly/Canvas acceleration with a modular serverless Python engine for bi-directional document conversion, PDF manipulation, stylus-to-vector Smart Notes, and automated NLP study pack generation.

---

## Architecture Highlights

- **Hybrid Execution Engine:**
  - **Client-Side (Zero Payload Limit):** Page reordering, range splitting, rotation, watermarking, Image-to-PDF compilation, PDF merging, and Spatial Word-Cluster Handwriting recognition run directly in browser memory via `pdf-lib` and `pdfjs-dist`.
  - **Serverless Python Backend (`api/`):** Deep structural conversions (`.DOCX`, `.PPTX`, `.XLSX`, `.MD`, `.HTML`, `.TXT` ↔ `.PDF`), DPI stream compression, and TF-IDF/NLP Short Notes + MCQ Quiz generation powered by FastAPI, PyMuPDF (`fitz`), and OpenXML libraries.
- **Zero-Storage Ephemeral RAM Processing:** Uploaded documents are never written to disk or persisted in a database; all transformations occur in volatile `io.BytesIO` memory streams.
- **Security & Reliability:**
  - Strict binary magic-byte verification (`%PDF-`, OpenXML `PK\x03\x04`, OLE2, JPEG/PNG/WebP headers).
  - Sliding-window rate limiting, bounded payload ingestion, decompression bomb protection (`Image.MAX_IMAGE_PIXELS`), and strict HTTP security headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`).
  - Frontend `ErrorBoundary` recovery and centralized timeout-aware API client (`X-Process-Time-Ms` telemetry).

---

## Project Structure

```text
docuforge-studio/
├── api/
│   ├── core/          # Config, magic-byte security validators, rate limiter & exception handlers
│   ├── routers/       # Modular FastAPI endpoints (health, pdf_tools, converters, study_lab)
│   ├── services/      # PyMuPDF, OpenXML & NLP document processing engines
│   └── index.py       # Serverless FastAPI entrypoint & telemetry middleware
├── src/
│   ├── app/           # Next.js App Router pages, metadata, manifest & SEO routes
│   ├── components/    # Common (ErrorBoundary), layout & workspace modules
│   ├── lib/           # Typed API client, client-side PDF ops & thumbnail renderer
│   └── types/         # Shared TypeScript domain models
├── tests/             # Pytest security & engine integration suite
└── .github/workflows/ # Automated CI pipeline (Typecheck, ESLint, Next Build, Ruff, Pytest)

Local Development Setup
1. Frontend (Next.js)
Bash
npm install
npm run dev

2. Backend (FastAPI)
Bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn api.index:app --reload --port 8000

3. Quality Checks & Automated Tests
Bash
npm run typecheck && npm run lint && npm run build
.venv\Scripts\python -m ruff check api/ tests/
.venv\Scripts\python -m pytest -v
