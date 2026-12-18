import time
from collections import defaultdict

from fastapi import HTTPException, Request, UploadFile

from api.core.config import settings

ZIP_BASED_OFFICE_EXTS = (".docx", ".pptx", ".xlsx")
LEGACY_OLE_OFFICE_EXTS = (".doc", ".ppt", ".xls")
TEXT_BASED_EXTS = (".md", ".markdown", ".html", ".htm", ".txt", ".csv")

_request_log: dict[str, list[float]] = defaultdict(list)


def check_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 60.0

    timestamps = [t for t in _request_log[client_ip] if t > window_start]
    if len(timestamps) >= settings.RATE_LIMIT_PER_MINUTE:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please wait a minute before trying again.",
        )
    timestamps.append(now)
    _request_log[client_ip] = timestamps


async def read_bounded_bytes(upload: UploadFile, label: str = "File") -> bytes:
    data = await upload.read(settings.MAX_FILE_SIZE_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail=f"{label} is empty.")
    if len(data) > settings.MAX_FILE_SIZE_BYTES:
        max_mb = settings.MAX_FILE_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=413, detail=f"{label} exceeds the {max_mb}MB security limit."
        )
    return data


async def read_and_validate_pdf(upload: UploadFile) -> bytes:
    data = await read_bounded_bytes(upload, "PDF file")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file signature.")
    return data


async def read_and_validate_image(upload: UploadFile) -> bytes:
    if upload.content_type not in settings.ALLOWED_IMAGE_MIMES:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, and WebP images are allowed.")
    data = await read_bounded_bytes(upload, "Image")
    is_jpeg = data.startswith(b"\xff\xd8\xff")
    is_png = data.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if not (is_jpeg or is_png or is_webp):
        raise HTTPException(status_code=400, detail="Corrupted or spoofed image signature.")
    return data


async def read_and_validate_office_doc(upload: UploadFile) -> tuple[bytes, str]:
    data = await read_bounded_bytes(upload, "Document")
    fname = (upload.filename or "document").lower().strip()

    if fname.endswith(ZIP_BASED_OFFICE_EXTS):
        if not data.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=400, detail="Invalid OpenXML (.docx/.pptx/.xlsx) signature."
            )
    elif fname.endswith(LEGACY_OLE_OFFICE_EXTS):
        if not data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
            raise HTTPException(status_code=400, detail="Invalid legacy Office binary signature.")
    elif not fname.endswith(TEXT_BASED_EXTS):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Upload .pptx, .docx, .xlsx, .md, .html, or .txt",
        )
    return data, fname