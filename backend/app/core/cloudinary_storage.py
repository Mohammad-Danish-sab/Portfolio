import asyncio
from typing import Dict

import cloudinary
import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings


MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024

cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)


def validate_image(file: UploadFile) -> None:
    if not file or not file.filename:
        return
    if not (file.content_type or "").lower().startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"{file.filename} is not a supported image.",
        )


async def upload_image(file: UploadFile) -> Dict:
    validate_image(file)
    if not all(
        (
            settings.CLOUDINARY_CLOUD_NAME,
            settings.CLOUDINARY_API_KEY,
            settings.CLOUDINARY_API_SECRET,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cloudinary is not configured on the server.",
        )

    file.file.seek(0)
    position = file.file.tell()
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(position)
    if size > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"{file.filename} exceeds the 10 MB image size limit.",
        )

    try:
        file.file.seek(0)
        result = await asyncio.to_thread(
            cloudinary.uploader.upload,
            file.file,
            folder="portfolio/projects",
            resource_type="image",
            overwrite=False,
            use_filename=True,
            unique_filename=True,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Cloudinary upload failed: {exc}",
        ) from exc

    public_id = result.get("public_id")
    secure_url = result.get("secure_url")
    if not public_id or not secure_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloudinary did not return a valid uploaded image.",
        )

    return {
        "url": secure_url,
        "public_id": public_id,
        "metadata": {
            "public_id": public_id,
            "resource_type": result.get("resource_type"),
            "type": result.get("type"),
            "format": result.get("format"),
            "bytes": result.get("bytes"),
            "width": result.get("width"),
            "height": result.get("height"),
            "version": result.get("version"),
            "secure_url": secure_url,
        },
    }


async def delete_image(public_id: str | None) -> None:
    if not public_id:
        return
    try:
        await asyncio.to_thread(
            cloudinary.uploader.destroy,
            public_id,
            resource_type="image",
            invalidate=True,
        )
    except Exception:
        # Database and Cloudinary cleanup are intentionally independent.
        return
