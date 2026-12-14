from fastapi import APIRouter, Header, HTTPException, status

from app.core.cloudinary_storage import get_image_metadata, verify_connectivity
from app.core.config import settings

router = APIRouter(prefix="/cloudinary", tags=["Cloudinary"])


def verify_admin_key(x_admin_key: str) -> None:
    if x_admin_key != settings.ADMIN_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Admin Passcode.",
        )


@router.get("/status")
async def cloudinary_status(
    x_admin_key: str = Header(..., alias="x-admin-key"),
):
    verify_admin_key(x_admin_key)
    return await verify_connectivity()


@router.get("/images/{public_id:path}")
async def cloudinary_image_metadata(
    public_id: str,
    x_admin_key: str = Header(..., alias="x-admin-key"),
):
    verify_admin_key(x_admin_key)
    return await get_image_metadata(public_id)
