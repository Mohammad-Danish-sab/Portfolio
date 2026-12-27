from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from urllib.parse import unquote, urlparse

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI & Full Stack Developer Portfolio API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Security Key
    ADMIN_SECRET_KEY: str = Field(min_length=1)

    # Allowed frontend origins for CORS
    ALLOWED_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,"
        "http://127.0.0.1:5174,http://localhost:3000,"
        "https://protofolio-3kvh.onrender.com"
    )
    # Allows the Vercel production URL and preview deployments. Set this to an
    # exact domain pattern in Render when a stricter policy is desired.
    ALLOWED_ORIGIN_REGEX: str = r"https://.*\.(vercel\.app|onrender\.com)"

    # Direct database connection string
    DATABASE_URL: str
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_URL: str = ""
    CLOUDINARY_FOLDER: str = "portfolio/projects"
    IMAGE_MAX_UPLOAD_SIZE_MB: int = Field(default=5, ge=1)

    # SMTP credentials are read only from environment variables.
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    CONTACT_RECIPIENT_EMAIL: str = "danish.sab05@gmail.com"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    def model_post_init(self, __context) -> None:
        if self.CLOUDINARY_URL:
            parsed = urlparse(self.CLOUDINARY_URL)
            if parsed.scheme == "cloudinary" and parsed.hostname:
                self.CLOUDINARY_CLOUD_NAME = (
                    self.CLOUDINARY_CLOUD_NAME or parsed.hostname
                )
                self.CLOUDINARY_API_KEY = (
                    self.CLOUDINARY_API_KEY or unquote(parsed.username or "")
                )
                self.CLOUDINARY_API_SECRET = (
                    self.CLOUDINARY_API_SECRET or unquote(parsed.password or "")
                )

settings = Settings()
