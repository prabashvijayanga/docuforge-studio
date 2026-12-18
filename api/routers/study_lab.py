from fastapi import APIRouter, Depends, File, Form, UploadFile

from api.core.security import check_rate_limit, read_bounded_bytes
from api.services.pdf_service import generate_study_pack_json

router = APIRouter(prefix="/api/py", tags=["Study Lab"], dependencies=[Depends(check_rate_limit)])


@router.post("/study-pack")
async def study_pack_endpoint(
    file: UploadFile = File(...),
    question_count: int = Form(10),
):
    data = await read_bounded_bytes(file, "Study document")
    fname = file.filename or "document.pdf"
    safe_q_count = max(5, min(question_count, 25))
    return generate_study_pack_json(data, fname, question_count=safe_q_count)