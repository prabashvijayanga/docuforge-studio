import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    APP_NAME: str = "DocuForge Studio Engine"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = os.getenv("NODE_ENV", "development")
    IS_PROD: bool = os.getenv("NODE_ENV") == "production"

    # Security & Upload Limits
    MAX_FILE_SIZE_BYTES: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50")) * 1024 * 1024
    MAX_FILES_COUNT: int = 30
    RATE_LIMIT_PER_MINUTE: int = 40

    ALLOWED_IMAGE_MIMES: frozenset[str] = frozenset({"image/jpeg", "image/png", "image/webp"})
    ALLOWED_ORIGINS: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        origins = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "https://docuforge-studio-gules.vercel.app",
        ]
        site_url = os.getenv("NEXT_PUBLIC_SITE_URL", "").strip()
        if site_url and site_url not in origins:
            origins.append(site_url)
        object.__setattr__(self, "ALLOWED_ORIGINS", origins)


settings = Settings()