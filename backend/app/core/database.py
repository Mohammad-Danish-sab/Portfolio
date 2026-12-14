from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, status
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    try:
        db = SessionLocal()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable.",
        ) from exc
    try:
        yield db
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable.",
        ) from exc
    finally:
        db.close()


def ensure_project_image_columns():
    """Add new image metadata columns when upgrading an existing NeonDB database."""
    statements = (
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS cloudinary_public_id VARCHAR",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_format VARCHAR",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_size INTEGER",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_width INTEGER",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_height INTEGER",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_alt_text VARCHAR",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_metadata JSONB",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS screenshot_public_ids TEXT[]",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS screenshot_metadata JSONB",
        """DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'projects' AND column_name = 'image_public_id'
            ) THEN
                UPDATE projects
                SET cloudinary_public_id = image_public_id
                WHERE cloudinary_public_id IS NULL AND image_public_id IS NOT NULL;
            END IF;
        END $$""",
    )
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))