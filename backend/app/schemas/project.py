from typing import Any, Dict, List, Optional
from pydantic import BaseModel

class ProjectBase(BaseModel):
    title: str
    description: str
    category: str
    technologies: List[str]
    github_url: Optional[str] = None
    live_url: Optional[str] = None
    image_url: Optional[str] = None
    screenshots: Optional[List[str]] = []
    cloudinary_public_id: Optional[str] = None
    image_format: Optional[str] = None
    image_size: Optional[int] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    image_alt_text: Optional[str] = None
    image_metadata: Optional[Dict[str, Any]] = None
    screenshot_public_ids: Optional[List[str]] = []
    screenshot_metadata: Optional[List[Dict[str, Any]]] = []

class ProjectCreate(ProjectBase):
    pass

class ProjectResponse(ProjectBase):
    id: int

    class Config:
        from_attributes = True