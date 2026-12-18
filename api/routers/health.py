from fastapi import APIRouter

from api.core.config import settings

router = APIRouter(prefix="/api/py", tags=["Health"])


@router.get("/health")
def health_check():
    return {
        "status": "online",
        "version": settings.APP_VERSION,
        "engine": "PyMuPDF Bi-Directional Multi-Converter Engine",
    }