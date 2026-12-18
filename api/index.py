import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

from api.core.config import settings
from api.core.exceptions import register_exception_handlers
from api.routers import converters, health, pdf_tools, study_lab

Image.MAX_IMAGE_PIXELS = 100_000_000

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url=None if settings.IS_PROD else "/api/py/docs",
    openapi_url=None if settings.IS_PROD else "/api/py/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response


register_exception_handlers(app)

app.include_router(health.router)
app.include_router(pdf_tools.router)
app.include_router(converters.router)
app.include_router(study_lab.router)