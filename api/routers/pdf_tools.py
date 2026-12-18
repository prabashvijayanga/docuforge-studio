from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from api.core.config import settings
from api.core.security import check_rate_limit, read_and_validate_image, read_and_validate_pdf
from api.services.pdf_service import (
    compress_pdf_stream,
    convert_images_to_pdf,
    merge_multiple_pdfs,
    pdf_to_images_zip,
    process_organize_pdf,
)

router = APIRouter(prefix="/api/py", tags=["PDF Operations"], dependencies=[Depends(check_rate_limit)])


@router.post("/organize")
async def organize_endpoint(
    file: UploadFile = File(...),
    operations: str = Form(""),
    watermark: str = Form(""),
    compress_level: str = Form("none"),
):
    pdf_bytes = await read_and_validate_pdf(file)
    safe_watermark = watermark[:60] if watermark else ""
    out = process_organize_pdf(pdf_bytes, operations, safe_watermark, compress_level)
    return StreamingResponse(
        out,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=organized.pdf"},
    )


@router.post("/images-to-pdf")
async def images_to_pdf_endpoint(
    files: list[UploadFile] = File(...),
    page_size: str = Form("A4"),
    margin: int = Form(24),
):
    if len(files) > settings.MAX_FILES_COUNT:
        raise HTTPException(status_code=400, detail=f"Maximum {settings.MAX_FILES_COUNT} images allowed.")
    safe_margin = max(0, min(margin, 100))
    safe_page_size = "FIT" if page_size == "FIT" else "A4"
    items = [(f.filename or "img", await read_and_validate_image(f)) for f in files]
    out = convert_images_to_pdf(items, page_size=safe_page_size, margin=safe_margin)
    return StreamingResponse(
        out,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=images_combined.pdf"},
    )


@router.post("/merge")
async def merge_endpoint(files: list[UploadFile] = File(...)):
    if len(files) > settings.MAX_FILES_COUNT:
        raise HTTPException(status_code=400, detail=f"Maximum {settings.MAX_FILES_COUNT} PDFs allowed.")
    raw_list = [await read_and_validate_pdf(f) for f in files]
    out = merge_multiple_pdfs(raw_list)
    return StreamingResponse(
        out,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=merged_document.pdf"},
    )


@router.post("/compress")
async def compress_endpoint(
    file: UploadFile = File(...),
    level: str = Form("recommended"),
):
    pdf_bytes = await read_and_validate_pdf(file)
    safe_level = level if level in ("light", "recommended", "extreme") else "recommended"
    out = compress_pdf_stream(pdf_bytes, level=safe_level)
    return StreamingResponse(
        out,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=compressed.pdf"},
    )


@router.post("/pdf-to-images")
async def pdf_to_images_endpoint(
    file: UploadFile = File(...),
    dpi: int = Form(150),
):
    pdf_bytes = await read_and_validate_pdf(file)
    safe_dpi = max(72, min(dpi, 300))
    out = pdf_to_images_zip(pdf_bytes, dpi=safe_dpi)
    return StreamingResponse(
        out,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=extracted_pages.zip"},
    )