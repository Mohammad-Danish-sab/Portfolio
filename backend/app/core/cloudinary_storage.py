import asyncio
import logging
from typing import Dict, Optional

import cloudinary
import cloudinary.uploader
import cloudinary.api
from cloudinary.utils import cloudinary_url
from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.core.config import settings


MAX_IMAGE_SIZE_BYTES = settings.IMAGE_MAX_UPLOAD_SIZE_MB * 1024 * 1024
logger = logging.getLogger(__name__)

cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)


def is_configured() -> bool:
    return bool(
        settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
    )


def require_configuration() -> None:
    if not is_configured():
        logger.error("Cloudinary credentials are missing")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cloudinary is not configured on the server.",
        )


async def verify_connectivity() -> Dict:
    require_configuration()
    try:
        result = await asyncio.to_thread(cloudinary.api.ping)
        if not result or result.get("status") != "ok":
            raise RuntimeError("Cloudinary ping did not return an OK status")
        logger.info("Cloudinary connectivity verified")
        return {"status": "ok", "provider": "cloudinary"}
    except Exception as exc:
        logger.exception("Cloudinary connectivity check failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to connect to Cloudinary.",
        ) from exc


def get_optimized_url(
    public_id: str,
    *,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> str:
    require_configuration()
    transformation = {
        "fetch_format": "auto",
        "quality": "auto",
        "crop": "limit",
    }
    if width:
        transformation["width"] = width
    if height:
        transformation["height"] = height

    secure_url, _ = cloudinary_url(
        public_id,
        secure=True,
        transformation=[transformation],
    )
    return secure_url


async def get_image_metadata(public_id: str) -> Dict:
    require_configuration()
    try:
        return await asyncio.to_thread(
            cloudinary.api.resource,
            public_id,
            resource_type="image",
        )
    except Exception as exc:
        logger.exception("Failed to retrieve Cloudinary metadata")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to retrieve Cloudinary image metadata.",
        ) from exc


def validate_image(file: UploadFile) -> None:
    if not file or not file.filename:
        return
    try:
        file.file.seek(0)
        with Image.open(file.file) as image:
            image_format = (image.format or "").upper()
            if image_format not in {"JPEG", "PNG", "WEBP"}:
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail="Only JPEG, PNG and WEBP images are supported.",
                )
            image.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is not a valid image.",
        ) from exc
    finally:
        file.file.seek(0)


async def upload_image(file: UploadFile) -> Dict:
    validate_image(file)
    require_configuration()

    file.file.seek(0)
    position = file.file.tell()
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(position)
    if size > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"{file.filename} exceeds the "
                f"{settings.IMAGE_MAX_UPLOAD_SIZE_MB} MB image size limit."
            ),
        )

    try:
        file.file.seek(0)
        result = await asyncio.to_thread(
            cloudinary.uploader.upload,
            file.file,
            folder=settings.CLOUDINARY_FOLDER,
            resource_type="image",
            overwrite=False,
            use_filename=True,
            unique_filename=True,
        )
    except Exception as exc:
        logger.exception("Cloudinary image upload failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloudinary image upload failed.",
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


async def delete_image(
    public_id: str | None,
    *,
    raise_on_error: bool = False,
) -> bool:
    if not public_id:
        return True
    try:
        result = await asyncio.to_thread(
            cloudinary.uploader.destroy,
            public_id,
            resource_type="image",
            invalidate=True,
        )
        if result.get("result") not in ("ok", "not found"):
            logger.warning(
                "Cloudinary deletion returned unexpected result for %s",
                public_id,
            )
            if raise_on_error:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Cloudinary failed to delete the image.",
                )
        return True
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Cloudinary image deletion failed")
        if raise_on_error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Cloudinary failed to delete the image.",
            ) from exc
        return False
