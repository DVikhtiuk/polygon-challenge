from typing import List, Optional, Tuple, Any
from uuid import UUID
import time
import json

from sqlalchemy import select, func, cast, String
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import (
    ST_GeomFromText,
    ST_AsGeoJSON,
    ST_Area,
    ST_Contains,
    ST_Centroid,
    ST_Distance,
    ST_SetSRID,
    ST_MakePoint,
)
from geoalchemy2 import Geography

from app.models.field import Field
from app.schemas.field import FieldCreate


class FieldRepository:
    """Repository for Field database operations using SQLAlchemy ORM."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, field_data: FieldCreate) -> Field:
        """
        Create a new field.

        Args:
            field_data: Field creation data

        Returns:
            Created field instance
        """
        # Convert GeoJSON coordinates to WKT
        coords = field_data.geometry.coordinates[0]
        wkt_coords = ", ".join([f"{lon} {lat}" for lon, lat in coords])
        wkt = f"POLYGON(({wkt_coords}))"

        # Calculate area in hectares using PostGIS
        # ST_Area on geography returns square meters
        area_query = select(
            (
                ST_Area(cast(ST_GeomFromText(wkt, 4326), Geography))
                / 10000  # Convert m² to hectares
            ).label("area_ha")
        )

        result = await self.db.execute(area_query)
        area_ha = result.scalar()

        # Create field instance
        field = Field(
            name=field_data.name,
            crop=field_data.crop,
            owner=field_data.owner,
            geometry=wkt,
            area_ha=area_ha,
        )

        self.db.add(field)
        await self.db.flush()
        await self.db.refresh(field)

        return field

    async def get_by_id(self, field_id: UUID) -> Optional[Field]:
        """
        Get field by ID.

        Args:
            field_id: Field UUID

        Returns:
            Field instance or None
        """
        query = select(Field).where(Field.id == field_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_list(
        self,
        crop: Optional[str] = None,
        owner: Optional[str] = None,
        min_area: Optional[float] = None,
        max_area: Optional[float] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[Field], int]:
        """
        Get paginated list of fields with filters.

        Args:
            crop: Filter by crop type
            owner: Filter by owner name
            min_area: Minimum area in hectares
            max_area: Maximum area in hectares
            limit: Number of records to return
            offset: Number of records to skip

        Returns:
            Tuple of (list of fields, total count)
        """
        # Build base query
        query = select(Field)
        count_query = select(func.count(Field.id))

        # Apply filters
        if crop:
            crop_pattern = f"{crop}%"
            query = query.where(Field.crop.like(crop_pattern))
            count_query = count_query.where(Field.crop.like(crop_pattern))

        if owner:
            owner_pattern = f"{owner}%"
            query = query.where(Field.owner.like(owner_pattern))
            count_query = count_query.where(Field.owner.like(owner_pattern))

        if min_area is not None:
            query = query.where(Field.area_ha >= min_area)
            count_query = count_query.where(Field.area_ha >= min_area)

        if max_area is not None:
            query = query.where(Field.area_ha <= max_area)
            count_query = count_query.where(Field.area_ha <= max_area)

        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply pagination and ordering
        query = query.order_by(Field.created_at.desc()).limit(limit).offset(offset)

        # Execute query
        result = await self.db.execute(query)
        fields = result.scalars().all()

        return list(fields), total

    async def find_by_point(self, lon: float, lat: float) -> Tuple[List[dict], float]:
        """
        Find fields containing a given point with performance metrics.

        Uses GIST index on geometry column for optimal performance.

        Args:
            lon: Longitude
            lat: Latitude

        Returns:
            Tuple of (list of field data with distances, query time in ms)
        """
        start_time = time.perf_counter()

        # Create point geometry using ST_MakePoint and ST_SetSRID
        point = ST_SetSRID(ST_MakePoint(lon, lat), 4326)

        # Calculate distance to center in meters
        # Cast to Geography for accurate distance in meters
        distance_m = ST_Distance(
            cast(ST_Centroid(Field.geometry), Geography), cast(point, Geography)
        ).label("distance_to_center_m")

        # Build query with ST_Contains (uses GIST index)
        query = (
            select(
                Field.id,
                Field.name,
                Field.area_ha,
                Field.crop,
                Field.owner,
                distance_m,
            )
            .where(ST_Contains(Field.geometry, point))
            .order_by(distance_m)
        )

        result = await self.db.execute(query)
        rows = result.all()

        # Calculate query time
        query_time_ms = (time.perf_counter() - start_time) * 1000

        # Convert to list of dicts
        fields_data = [
            {
                "id": row.id,
                "name": row.name,
                "area_ha": row.area_ha,
                "crop": row.crop,
                "owner": row.owner,
                "distance_to_center_m": round(row.distance_to_center_m, 2),
            }
            for row in rows
        ]

        return fields_data, query_time_ms

    async def get_geometry_as_geojson(self, field: Field) -> dict[str, Any] | None:
        """
        Get field geometry as GeoJSON dict.

        Args:
            field: Field instance

        Returns:
            GeoJSON dict
        """
        # Use ST_AsGeoJSON to convert PostGIS geometry to GeoJSON
        query = select(cast(ST_AsGeoJSON(Field.geometry), String)).where(
            Field.id == field.id
        )

        result = await self.db.execute(query)
        geojson_str = result.scalar()

        if geojson_str:
            return json.loads(geojson_str)

        return None
