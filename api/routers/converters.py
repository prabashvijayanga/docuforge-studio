from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from api.core.security import (
    check_rate_limit,
    read_and_validate_office_doc,
    read_and_validate_pdf,
)
from api.services.pdf_service import (
    docx_to_pdf_stream,
    html_to_pdf_stream,
    md_to_pdf_stream,
    pdf_to_excel_xlsx,
    pdf_to_html_stream,
    pdf_to_markdown_md,
    pdf_to_pptx_stream,
    pdf_to_txt_stream,
    pdf_to_word_docx,
    pptx_to_pdf_stream,
    txt_to_pdf_stream,
    xlsx_to_pdf_stream,
)

router = APIRouter(prefix="/api/py", tags=["Converters"], dependencies=[Depends(check_rate_limit)])


@router.post("/pdf-to-word")
async def pdf_to_word_endpoint(file: UploadFile = File(...)):
    pdf_bytes = await read_and_validate_pdf(file)
    out = pdf_to_word_docx(pdf_bytes)
    return StreamingResponse(
        out,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": "attachment; filename=converted_document.docx"},
    )


@router.post("/pdf-to-pptx")
async def pdf_to_pptx_endpoint(file: UploadFile = File(...)):
    pdf_bytes = await read_and_validate_pdf(file)
    out = pdf_to_pptx_stream(pdf_bytes, dpi=150)
    return StreamingResponse(
        out,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": "attachment; filename=presentation.pptx"},
    )


@router.post("/pdf-to-excel")
async def pdf_to_excel_endpoint(file: UploadFile = File(...)):
    pdf_bytes = await read_and_validate_pdf(file)
    out = pdf_to_excel_xlsx(pdf_bytes)
    return StreamingResponse(
        out,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=extracted_tables.xlsx"},
    )


@router.post("/pdf-to-md")
async def pdf_to_md_endpoint(file: UploadFile = File(...)):
    pdf_bytes = await read_and_validate_pdf(file)
    out = pdf_to_markdown_md(pdf_bytes)
    return StreamingResponse(
        out,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=document.md"},
    )


@router.post("/pdf-to-html")
async def pdf_to_html_endpoint(file: UploadFile = File(...)):
    pdf_bytes = await read_and_validate_pdf(file)
    out = pdf_to_html_stream(pdf_bytes)
    return StreamingResponse(
        out,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=document.html"},
    )


@router.post("/pdf-to-txt")
async def pdf_to_txt_endpoint(file: UploadFile = File(...)):
    pdf_bytes = await read_and_validate_pdf(file)
    out = pdf_to_txt_stream(pdf_bytes)
    return StreamingResponse(
        out,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=document.txt"},
    )


@router.post("/office-to-pdf")
async def office_to_pdf_endpoint(file: UploadFile = File(...)):
    data, fname = await read_and_validate_office_doc(file)
    if fname.endswith((".docx", ".doc")):
        out = docx_to_pdf_stream(data)
    elif fname.endswith((".pptx", ".ppt")):
        out = pptx_to_pdf_stream(data)
    elif fname.endswith((".xlsx", ".xls")):
        out = xlsx_to_pdf_stream(data)
    elif fname.endswith((".md", ".markdown")):
        out = md_to_pdf_stream(data)
    elif fname.endswith((".html", ".htm")):
        out = html_to_pdf_stream(data)
    elif fname.endswith((".txt", ".csv")):
        out = txt_to_pdf_stream(data)
    else:
        raise HTTPException(status_code=400, detail="Unsupported document format.")

    return StreamingResponse(
        out,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=converted_to_pdf.pdf"},
    )