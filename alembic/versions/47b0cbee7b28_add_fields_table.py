"""add fields table

Revision ID: 47b0cbee7b28
Revises:
Create Date: 2026-02-03 13:38:53.610290

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "47b0cbee7b28"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create fields table with PostGIS geometry."""
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.execute("""
               CREATE TABLE fields
               (
                   id  UUID PRIMARY KEY  DEFAULT gen_random_uuid(),
                   created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT TIMEZONE('utc', now()),
                   updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT TIMEZONE('utc', now()),
                   name       VARCHAR(255)             NOT NULL,
                   crop       VARCHAR(100)             NOT NULL,
                   owner      VARCHAR(255)             NOT NULL,
                   geometry   GEOMETRY(POLYGON, 4326) NOT NULL,
                   area_ha    FLOAT                    NOT NULL,
                   CONSTRAINT valid_geometry CHECK (ST_IsValid(geometry)),
                   CONSTRAINT min_area CHECK (ST_Area(geometry::geography) >= 1000)
               )
               """)

    op.execute("CREATE INDEX ix_fields_name ON fields(name)")
    op.execute("CREATE INDEX ix_fields_crop ON fields(crop)")
    op.execute("CREATE INDEX ix_fields_owner ON fields(owner)")
    op.execute("CREATE INDEX ix_fields_area_ha ON fields(area_ha)")
    op.execute("CREATE INDEX idx_fields_crop_owner ON fields(crop, owner)")

    op.execute("CREATE INDEX idx_fields_geometry_gist ON fields USING GIST(geometry)")


def downgrade() -> None:
    """Drop fields table."""
    op.execute("DROP TABLE IF EXISTS fields CASCADE")
