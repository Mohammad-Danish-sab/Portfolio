import asyncio
import logging
import uuid
from pathlib import Path
from shutil import copyfileobj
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
    placeholders = {"", "replace", "your-cloud-name", "your-api-key", "your-api-secret"}
    return bool(
        settings.CLOUDINARY_CLOUD_NAME.strip().lower() not in placeholders
        and settings.CLOUDINARY_API_KEY.strip().lower() not in placeholders
        and settings.CLOUDINARY_API_SECRET.strip().lower() not in placeholders
        and "<" not in settings.CLOUDINARY_API_KEY
        and "<" not in settings.CLOUDINARY_API_SECRET
    )


def is_project_asset(public_id: str, project_id: int) -> bool:
    if not public_id:
        return False
    if public_id.startswith("local-asset-"):
        return True
    if public_id.startswith(f"local-project-{project_id}-"):
        return True
    expected_prefix = f"{settings.CLOUDINARY_FOLDER}/project-{project_id}-"
    legacy_new_prefix = f"project-{project_id}-"
    return public_id.startswith(expected_prefix) or public_id.startswith(legacy_new_prefix)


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


async def upload_image(
    file: UploadFile,
    *,
    project_id: int | None = None,
) -> Dict:
    validate_image(file)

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

    if not is_configured():
        logger.warning("Cloudinary is not configured; storing project image locally")
        uploads_dir = Path("static") / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)

        extension = Path(file.filename or "image").suffix.lower()
        if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
            extension = ".png"
        public_id = (
            f"local-project-{project_id}-{uuid.uuid4().hex}{extension}"
            if project_id is not None
            else f"local-asset-{uuid.uuid4().hex}{extension}"
        )
        destination = uploads_dir / public_id
        file.file.seek(0)
        with destination.open("wb") as output:
            await asyncio.to_thread(copyfileobj, file.file, output)

        file.file.seek(0)
        with Image.open(file.file) as image:
            width, height = image.size
            image_format = (image.format or "").lower()

        url = f"/static/uploads/{public_id}"
        return {
            "url": url,
            "public_id": public_id,
            "metadata": {
                "public_id": public_id,
                "resource_type": "image",
                "type": "upload",
                "format": image_format,
                "bytes": destination.stat().st_size,
                "width": width,
                "height": height,
                "version": None,
                "secure_url": url,
                "storage": "local",
            },
        }

    require_configuration()

    try:
        file.file.seek(0)
        public_id_prefix = (
            f"project-{project_id}"
            if project_id is not None
            else f"asset"
        )
        result = await asyncio.to_thread(
            cloudinary.uploader.upload,
            file.file,
            folder=settings.CLOUDINARY_FOLDER,
            resource_type="image",
            overwrite=False,
            public_id=f"{public_id_prefix}-{uuid.uuid4().hex}",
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
    if public_id.startswith(("local-project-", "local-asset-")):
        try:
            path = Path("static") / "uploads" / public_id
            if path.exists():
                await asyncio.to_thread(path.unlink)
            return True
        except Exception as exc:
            logger.exception("Failed to delete local project image")
            if raise_on_error:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to delete the local project image.",
                ) from exc
            return False
    try:
        for attempt in range(3):
            try:
                result = await asyncio.to_thread(
                    cloudinary.uploader.destroy,
                    public_id,
                    resource_type="image",
                    invalidate=True,
                )
                if result.get("result") in ("ok", "not found"):
                    return True
                logger.warning(
                    "Cloudinary deletion attempt %s returned %s for asset %s",
                    attempt + 1,
                    result.get("result"),
                    public_id,
                )
            except Exception:
                logger.exception(
                    "Cloudinary deletion attempt %s failed",
                    attempt + 1,
                )
        if raise_on_error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Cloudinary failed to delete the image after retries.",
            )
        return False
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
