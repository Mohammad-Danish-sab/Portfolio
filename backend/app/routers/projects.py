import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.cloudinary_storage import (
    delete_image,
    is_project_asset,
    upload_image,
)
from app.core.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectResponse

# Note: prefix is empty because main.py mounts this router with prefix="/api/v1"
router = APIRouter(prefix="/projects", tags=["Projects"])
logger = logging.getLogger(__name__)

def verify_admin_key(admin_key: str):
    """Admin passcode verification helper."""
    if admin_key != settings.ADMIN_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Admin Passcode. Action not permitted.",
        )


def parse_technologies(technologies_input: str) -> List[str]:
    """Converts JSON array strings or comma-separated strings into a Python List[str]."""
    if not technologies_input:
        return []

    try:
        parsed = json.loads(technologies_input)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except (json.JSONDecodeError, TypeError):
        pass

    return [t.strip() for t in str(technologies_input).split(",") if t.strip()]


# --- PUBLIC ROUTES ---

@router.get("", response_model=List[ProjectResponse])
@router.get("/", response_model=List[ProjectResponse])
def get_all_projects(category: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Project)
    if category:
        query = query.filter(Project.category == category)
    return query.all()


def project_image_response(project: Project) -> dict:
    return {
        "success": True,
        "project": {
            "id": project.id,
            "title": project.title,
            "image_url": project.image_url,
        },
        "image": {
            "url": project.image_url,
            "public_id": project.cloudinary_public_id,
            "format": project.image_format,
            "size": project.image_size,
            "width": project.image_width,
            "height": project.image_height,
            "alt_text": project.image_alt_text,
            "metadata": project.image_metadata,
        },
    }


@router.get("/{project_id}/image")
def get_project_image(
    project_id: int,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project_image_response(project)


@router.post("/{project_id}/image", status_code=status.HTTP_201_CREATED)
async def upload_project_image(
    project_id: int,
    image: UploadFile = File(...),
    image_alt_text: Optional[str] = Form(None),
    x_admin_key: str = Header(..., alias="x-admin-key"),
    db: Session = Depends(get_db),
):
    verify_admin_key(x_admin_key)
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.cloudinary_public_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Project already has an image. Use PUT to replace it.",
        )

    image_upload = await upload_image(image, project_id=project_id)
    project.image_url = image_upload["url"]
    project.cloudinary_public_id = image_upload["public_id"]
    project.image_format = image_upload["metadata"].get("format")
    project.image_size = image_upload["metadata"].get("bytes")
    project.image_width = image_upload["metadata"].get("width")
    project.image_height = image_upload["metadata"].get("height")
    project.image_alt_text = image_alt_text
    project.image_metadata = image_upload["metadata"]

    try:
        db.commit()
        db.refresh(project)
    except Exception as exc:
        db.rollback()
        await delete_image(image_upload["public_id"])
        logger.exception("Failed to save uploaded project image in the database")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image was uploaded but project metadata could not be saved.",
        ) from exc

    return project_image_response(project)


@router.put("/{project_id}/image")
async def replace_project_image(
    project_id: int,
    image: UploadFile = File(...),
    image_alt_text: Optional[str] = Form(None),
    x_admin_key: str = Header(..., alias="x-admin-key"),
    db: Session = Depends(get_db),
):
    verify_admin_key(x_admin_key)
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    old_public_id = project.cloudinary_public_id
    image_upload = await upload_image(image, project_id=project_id)

    project.image_url = image_upload["url"]
    project.cloudinary_public_id = image_upload["public_id"]
    project.image_format = image_upload["metadata"].get("format")
    project.image_size = image_upload["metadata"].get("bytes")
    project.image_width = image_upload["metadata"].get("width")
    project.image_height = image_upload["metadata"].get("height")
    project.image_alt_text = image_alt_text
    project.image_metadata = image_upload["metadata"]

    try:
        db.commit()
        db.refresh(project)
    except Exception as exc:
        db.rollback()
        await delete_image(image_upload["public_id"])
        logger.exception("Failed to save replacement project image in the database")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="New image could not be saved to the project.",
        ) from exc

    if old_public_id and is_project_asset(old_public_id, project_id):
        await delete_image(old_public_id)
    return project_image_response(project)


@router.delete("/{project_id}/image")
async def delete_project_image(
    project_id: int,
    x_admin_key: str = Header(..., alias="x-admin-key"),
    db: Session = Depends(get_db),
):
    verify_admin_key(x_admin_key)
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if not project.cloudinary_public_id and not project.image_url:
        return {
            "success": True,
            "message": "Project has no uploaded image.",
            "project_id": project_id,
        }

    public_id = project.cloudinary_public_id
    if public_id:
        if not is_project_asset(public_id, project_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The stored image public ID is not owned by this project.",
            )
        await delete_image(public_id, raise_on_error=True)

    project.image_url = None
    project.cloudinary_public_id = None
    project.image_format = None
    project.image_size = None
    project.image_width = None
    project.image_height = None
    project.image_alt_text = None
    project.image_metadata = None

    try:
        db.commit()
        db.refresh(project)
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to clear project image metadata in the database")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image deleted from Cloudinary but project metadata could not be cleared.",
        ) from exc

    return {
        "success": True,
        "message": "Project image deleted successfully.",
        "project_id": project_id,
    }


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project_by_id(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# --- ADMIN-ONLY ROUTES ---

@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    technologies: str = Form(...),
    github_url: Optional[str] = Form(None),
    live_url: Optional[str] = Form(None),
    image_alt_text: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    screenshots: List[UploadFile] = File(default=[]),
    x_admin_key: str = Header(..., alias="x-admin-key"),
    db: Session = Depends(get_db),
):
    verify_admin_key(x_admin_key)

    tech_list = parse_technologies(technologies)
    image_upload = (
        await upload_image(image)
        if image and image.filename
        else None
    )
    screenshot_uploads = []
    for shot in screenshots:
        if shot and shot.filename:
            try:
                screenshot_uploads.append(
                    await upload_image(shot, project_id=project_id)
                )
            except HTTPException:
                if image_upload:
                    await delete_image(image_upload["public_id"])
                for uploaded in screenshot_uploads:
                    await delete_image(uploaded["public_id"])
                raise

    db_project = Project(
        title=title,
        description=description,
        category=category,
        technologies=tech_list,
        github_url=github_url,
        live_url=live_url,
        image_url=image_upload["url"] if image_upload else None,
        screenshots=[item["url"] for item in screenshot_uploads],
        cloudinary_public_id=image_upload["public_id"] if image_upload else None,
        image_format=image_upload["metadata"].get("format") if image_upload else None,
        image_size=image_upload["metadata"].get("bytes") if image_upload else None,
        image_width=image_upload["metadata"].get("width") if image_upload else None,
        image_height=image_upload["metadata"].get("height") if image_upload else None,
        image_alt_text=image_alt_text,
        image_metadata=image_upload["metadata"] if image_upload else None,
        screenshot_public_ids=[item["public_id"] for item in screenshot_uploads],
        screenshot_metadata=[item["metadata"] for item in screenshot_uploads],
    )

    db.add(db_project)
    try:
        db.commit()
        db.refresh(db_project)
    except Exception:
        db.rollback()
        if image_upload:
            await delete_image(image_upload["public_id"])
        for uploaded in screenshot_uploads:
            await delete_image(uploaded["public_id"])
        raise
    return db_project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    technologies: str = Form(...),
    github_url: Optional[str] = Form(None),
    live_url: Optional[str] = Form(None),
    image_alt_text: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    screenshots: List[UploadFile] = File(default=[]),
    x_admin_key: str = Header(..., alias="x-admin-key"),
    db: Session = Depends(get_db),
):
    verify_admin_key(x_admin_key)

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    tech_list = parse_technologies(technologies)

    project.title = title
    project.description = description
    project.category = category
    project.technologies = tech_list
    project.github_url = github_url
    project.live_url = live_url
    project.image_alt_text = image_alt_text

    old_cover_public_id = project.cloudinary_public_id
    old_screenshot_public_ids = list(project.screenshot_public_ids or [])
    new_cover_public_id = None
    new_screenshot_public_ids = []

    if image and image.filename:
        try:
            image_upload = await upload_image(image, project_id=project_id)
        except HTTPException:
            raise
        new_cover_public_id = image_upload["public_id"]
        project.image_url = image_upload["url"]
        project.cloudinary_public_id = image_upload["public_id"]
        project.image_format = image_upload["metadata"].get("format")
        project.image_size = image_upload["metadata"].get("bytes")
        project.image_width = image_upload["metadata"].get("width")
        project.image_height = image_upload["metadata"].get("height")
        project.image_metadata = image_upload["metadata"]

    valid_screenshots = [
        shot for shot in screenshots if shot and shot.filename
    ]
    if valid_screenshots:
        screenshot_uploads = []
        try:
            for shot in valid_screenshots:
                uploaded = await upload_image(shot, project_id=project_id)
                screenshot_uploads.append(uploaded)
                new_screenshot_public_ids.append(uploaded["public_id"])
        except HTTPException:
            if new_cover_public_id:
                await delete_image(new_cover_public_id)
            for uploaded in screenshot_uploads:
                await delete_image(uploaded["public_id"])
            raise

        project.screenshots = [item["url"] for item in screenshot_uploads]
        project.screenshot_public_ids = [
            item["public_id"] for item in screenshot_uploads
        ]
        project.screenshot_metadata = [
            item["metadata"] for item in screenshot_uploads
        ]

    try:
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        if new_cover_public_id:
            await delete_image(new_cover_public_id)
        for public_id in new_screenshot_public_ids:
            await delete_image(public_id)
        raise

    if new_cover_public_id:
        await delete_image(old_cover_public_id)
    for public_id in old_screenshot_public_ids if new_screenshot_public_ids else []:
        await delete_image(public_id)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_200_OK)
async def delete_project(
    project_id: int,
    x_admin_key: str = Header(..., alias="x-admin-key"),
    db: Session = Depends(get_db),
):
    verify_admin_key(x_admin_key)

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    public_ids = list(project.screenshot_public_ids or [])
    if project.cloudinary_public_id:
        public_ids.append(project.cloudinary_public_id)

    db.delete(project)
    db.commit()
    for public_id in public_ids:
        if is_project_asset(public_id, project_id):
            await delete_image(public_id)
    return {"message": f"Project with ID {project_id} deleted successfully."}