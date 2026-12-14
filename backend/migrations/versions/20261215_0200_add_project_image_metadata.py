"""add project image metadata

Revision ID: 20261215_0200
Revises:
Create Date: 2026-12-15
"""

from alembic import op


revision = "20261215_0200"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id SERIAL PRIMARY KEY,
            title VARCHAR NOT NULL,
            description TEXT NOT NULL,
            category VARCHAR NOT NULL,
            technologies VARCHAR[] NOT NULL,
            github_url VARCHAR,
            live_url VARCHAR,
            image_url VARCHAR,
            screenshots VARCHAR[]
        )
        """
    )
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS cloudinary_public_id VARCHAR")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_format VARCHAR")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_size INTEGER")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_width INTEGER")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_height INTEGER")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_alt_text VARCHAR")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS image_metadata JSONB")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS screenshot_public_ids TEXT[]")
    op.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS screenshot_metadata JSONB")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = 'projects'
                  AND column_name = 'image_public_id'
            ) THEN
                UPDATE projects
                SET cloudinary_public_id = image_public_id
                WHERE cloudinary_public_id IS NULL
                  AND image_public_id IS NOT NULL;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS screenshot_metadata")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS screenshot_public_ids")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS image_metadata")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS image_alt_text")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS image_height")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS image_width")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS image_size")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS image_format")
    op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS cloudinary_public_id")
