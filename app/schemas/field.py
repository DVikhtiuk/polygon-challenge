from datetime import datetime
from typing import List, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, ConfigDict


class GeoJSONGeometry(BaseModel):
    """
    GeoJSON Polygon geometry.

    Basic validation only - detailed validation happens in Service Layer.
    """

    type: Literal["Polygon"] = Field(
        ...,
        description="Geometry type (must be 'Polygon')",
    )
    coordinates: List[List[List[float]]] = Field(
        ...,
        description="Polygon coordinates [[[lon, lat], ...]]",
        min_length=1,
    )

    @field_validator("coordinates")
    @classmethod
    def validate_basic_structure(
        cls, v: List[List[List[float]]]
    ) -> List[List[List[float]]]:
        """
        Basic structure validation only.

        Detailed validation (closed polygon, self-intersections, area)
        happens in FieldService._validate_geometry()
        """
        if not v or len(v) == 0:
            raise ValueError("Polygon must have at least one ring")

        exterior_ring = v[0]

        # Only check minimum points (Pydantic level)
        if len(exterior_ring) < 4:
            raise ValueError(
                f"Polygon must have at least 4 points (3 vertices + closing point), "
                f"got {len(exterior_ring)}"
            )

        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [30.5234, 50.4501],
                        [30.5334, 50.4501],
                        [30.5334, 50.4601],
                        [30.5234, 50.4601],
                        [30.5234, 50.4501],
                    ]
                ],
            }
        }
    )


class FieldCreate(BaseModel):
    """Schema for creating a new field."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Field name",
        examples=["Поле №1 - Пшениця"],
    )
    geometry: GeoJSONGeometry = Field(
        ...,
        description="Field polygon geometry in GeoJSON format",
    )
    crop: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Crop type",
        examples=["Пшениця", "Кукурудза", "Соняшник"],
    )
    owner: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Field owner name",
        examples=["Іванов І.І."],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Поле №1 - Пшениця",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [30.5234, 50.4501],
                            [30.5334, 50.4501],
                            [30.5334, 50.4601],
                            [30.5234, 50.4601],
                            [30.5234, 50.4501],
                        ]
                    ],
                },
                "crop": "Пшениця",
                "owner": "Іванов І.І.",
            }
        }
    )


class FieldResponse(BaseModel):
    """Schema for field response with full details."""

    id: UUID
    name: str
    geometry: GeoJSONGeometry
    area_ha: float = Field(..., description="Area in hectares")
    crop: str
    owner: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Поле №1 - Пшениця",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [30.5234, 50.4501],
                            [30.5334, 50.4501],
                            [30.5334, 50.4601],
                            [30.5234, 50.4601],
                            [30.5234, 50.4501],
                        ]
                    ],
                },
                "area_ha": 45.2,
                "crop": "Пшениця",
                "owner": "Іванов І.І.",
                "created_at": "2024-01-15T10:30:00Z",
            }
        },
    )


class FieldListItem(BaseModel):
    """Schema for field in list view (without geometry)."""

    id: UUID
    name: str
    area_ha: float = Field(..., description="Area in hectares")
    crop: str
    owner: str

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Поле №1 - Пшениця",
                "area_ha": 45.2,
                "crop": "Пшениця",
                "owner": "Іванов І.І.",
            }
        },
    )


class FieldListResponse(BaseModel):
    """Schema for paginated field list response with pagination metadata."""

    total: int = Field(..., description="Total number of fields matching filters")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")
    fields: List[FieldListItem] = Field(..., description="List of fields")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 150,
                "page": 1,
                "page_size": 50,
                "total_pages": 3,
                "fields": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "Поле №1 - Пшениця",
                        "area_ha": 45.2,
                        "crop": "Пшениця",
                        "owner": "Іванов І.І.",
                    }
                ],
            }
        }
    )


class QueryPoint(BaseModel):
    """Schema for query point coordinates."""

    lon: float = Field(..., description="Longitude", ge=-180, le=180)
    lat: float = Field(..., description="Latitude", ge=-90, le=90)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "lon": 30.5250,
                "lat": 50.4550,
            }
        }
    )


class FieldFindByPointItem(BaseModel):
    """Schema for field found by point query."""

    id: UUID
    name: str
    area_ha: float = Field(..., description="Area in hectares")
    crop: str
    owner: str
    distance_to_center_m: float = Field(
        ..., description="Distance from query point to field center in meters"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Поле №1 - Пшениця",
                "area_ha": 45.2,
                "crop": "Пшениця",
                "owner": "Іванов І.І.",
                "distance_to_center_m": 150.5,
            }
        },
    )


class FieldFindByPointResponse(BaseModel):
    """Schema for find-by-point response with query metrics."""

    query_point: QueryPoint
    fields: List[FieldFindByPointItem]
    query_time_ms: float = Field(
        ..., description="Query execution time in milliseconds"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query_point": {
                    "lon": 30.5250,
                    "lat": 50.4550,
                },
                "fields": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "Поле №1 - Пшениця",
                        "area_ha": 45.2,
                        "crop": "Пшениця",
                        "owner": "Іванов І.І.",
                        "distance_to_center_m": 150.5,
                    }
                ],
                "query_time_ms": 12.5,
            }
        }
    )
