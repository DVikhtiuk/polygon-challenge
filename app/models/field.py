from sqlalchemy import Column, String, Float, CheckConstraint, Index

from geoalchemy2 import Geometry

from app.database import Base


class Field(Base):
    """Agricultural field model with geospatial data."""

    __tablename__ = "fields"

    # Basic info
    name = Column(String(255), nullable=False, index=True)
    crop = Column(String(100), nullable=False, index=True)
    owner = Column(String(255), nullable=False, index=True)

    # Geospatial data
    geometry = Column(
        Geometry(geometry_type="POLYGON", srid=4326),
        nullable=False,
    )

    # Computed area in hectares
    area_ha = Column(Float, nullable=False, index=True)

    # Indexes
    __table_args__ = (
        # GIST index for geospatial queries (created in migration)
        Index("idx_fields_geometry_gist", "geometry", postgresql_using="gist"),
        # Composite index for combined filters
        Index("idx_fields_crop_owner", "crop", "owner"),
        # Check constraints
        CheckConstraint("ST_IsValid(geometry)", name="valid_geometry"),
        CheckConstraint(
            "ST_Area(geometry::geography) >= 1000",  # 1000 m² = 0.1 ha
            name="min_area",
        ),
    )

    def __repr__(self) -> str:
        return f"<Field(id={self.id}, name={self.name}, area_ha={self.area_ha})>"
