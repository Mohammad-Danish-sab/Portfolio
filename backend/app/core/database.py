from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_project_image_columns():
    """Add new image metadata columns when upgrading an existing NeonDB database."""
    statements = (
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_public_id VARCHAR",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_metadata JSONB",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS screenshot_public_ids TEXT[]",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS screenshot_metadata JSONB",
    )
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))