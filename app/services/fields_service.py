from typing import Optional
from uuid import UUID
import math

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.field_repository import FieldRepository
from app.schemas.field import (
    FieldCreate,
    FieldResponse,
    FieldListItem,
    FieldListResponse,
    FieldFindByPointItem,
    FieldFindByPointResponse,
    QueryPoint,
    GeoJSONGeometry,
)
from app.exc import (
    FieldNotFoundException,
    CoordinateValidationError,
    AreaRangeValidationError,
    MinAreaThresholdError,
    InvalidPageError,
)
from app.utils.validators import validate_geometry


class FieldService:
    """Service layer for field business logic."""

    def __init__(self, db: AsyncSession):
        self.repository = FieldRepository(db)

    async def create_field(self, field_data: FieldCreate) -> FieldResponse:
        """Create a new field with comprehensive validation."""
        validate_geometry(field_data.geometry)

        # Create field in database
        field = await self.repository.create(field_data)

        # Get geometry as GeoJSON
        geojson = await self.repository.get_geometry_as_geojson(field)

        # Convert to response schema
        return FieldResponse(
            id=field.id,
            name=field.name,
            geometry=GeoJSONGeometry(**geojson),
            area_ha=field.area_ha,
            crop=field.crop,
            owner=field.owner,
            created_at=field.created_at,
        )

    async def get_field_by_id(self, field_id: UUID) -> FieldResponse:
        """Get field by ID with full geometry."""
        field = await self.repository.get_by_id(field_id)

        if not field:
            raise FieldNotFoundException(field_id=field_id)

        # Get geometry as GeoJSON
        geojson = await self.repository.get_geometry_as_geojson(field)

        return FieldResponse(
            id=field.id,
            name=field.name,
            geometry=GeoJSONGeometry(**geojson),
            area_ha=field.area_ha,
            crop=field.crop,
            owner=field.owner,
            created_at=field.created_at,
        )

    async def get_fields_list(
        self,
        crop: Optional[str] = None,
        owner: Optional[str] = None,
        min_area: Optional[float] = None,
        max_area: Optional[float] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> FieldListResponse:
        """Get paginated list of fields with filters and validation."""

        # Validate min_area threshold
        if min_area is not None and min_area < 0.1:
            raise MinAreaThresholdError(min_area=min_area)

        if max_area is not None and max_area < 0.1:
            raise MinAreaThresholdError(min_area=max_area)

        # Validate area range
        if min_area is not None and max_area is not None:
            if min_area > max_area:
                raise AreaRangeValidationError(min_area=min_area, max_area=max_area)

        # Limit max page size
        page_size = min(page_size, 1000)

        # Calculate offset
        offset = (page - 1) * page_size

        # Get fields from repository
        fields, total = await self.repository.get_list(
            crop=crop,
            owner=owner,
            min_area=min_area,
            max_area=max_area,
            limit=page_size,
            offset=offset,
        )

        # Calculate total pages
        if total == 0:
            total_pages = 0

            if page > 1:
                raise InvalidPageError(page=page, total_pages=0)
        else:
            total_pages = math.ceil(total / page_size)

            if page > total_pages:
                raise InvalidPageError(page=page, total_pages=total_pages)

        # Convert to list items
        field_items = [
            FieldListItem(
                id=field.id,
                name=field.name,
                area_ha=field.area_ha,
                crop=field.crop,
                owner=field.owner,
            )
            for field in fields
        ]

        return FieldListResponse(
            total=total,
            page=page if total > 0 else 1,
            page_size=page_size,
            total_pages=total_pages,
            fields=field_items,
        )

    async def find_fields_by_point(
        self, lon: float, lat: float
    ) -> FieldFindByPointResponse:
        """Find all fields containing a given point."""
        # Validate longitude
        if not (-180 <= lon <= 180):
            raise CoordinateValidationError(
                coordinate_type="Longitude",
                value=lon,
                min_val=-180,
                max_val=180,
            )

        # Validate latitude
        if not (-90 <= lat <= 90):
            raise CoordinateValidationError(
                coordinate_type="Latitude",
                value=lat,
                min_val=-90,
                max_val=90,
            )

        # Find fields using repository (GIST index for performance)
        fields_data, query_time_ms = await self.repository.find_by_point(lon, lat)

        # Convert to response items
        field_items = [FieldFindByPointItem(**field_data) for field_data in fields_data]

        return FieldFindByPointResponse(
            query_point=QueryPoint(lon=lon, lat=lat),
            fields=field_items,
            query_time_ms=round(query_time_ms, 2),
        )
