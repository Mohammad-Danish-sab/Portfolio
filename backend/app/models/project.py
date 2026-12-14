from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import JSONB
from app.core.database import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String, nullable=False)
    
    # Use PostgreSQL ARRAY of String instead of JSON
    technologies = Column(ARRAY(String), nullable=False)
    github_url = Column(String, nullable=True)
    live_url = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    screenshots = Column(ARRAY(String), nullable=True)
    cloudinary_public_id = Column(String, nullable=True)
    image_format = Column(String, nullable=True)
    image_size = Column(Integer, nullable=True)
    image_width = Column(Integer, nullable=True)
    image_height = Column(Integer, nullable=True)
    image_alt_text = Column(String, nullable=True)
    image_metadata = Column(JSONB, nullable=True)
    screenshot_public_ids = Column(ARRAY(String), nullable=True)
    screenshot_metadata = Column(JSONB, nullable=True)