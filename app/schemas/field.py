from datetime import datetime
from typing import List, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, ConfigDict
from shapely.geometry import Polygon, shape
from shapely.validation import explain_validity
import math


class GeoJSONGeometry(BaseModel):
    """
    GeoJSON Polygon geometry.

    Format:
    {
        "type": "Polygon",
        "coordinates": [
            [
                [lon1, lat1],
                [lon2, lat2],
                [lon3, lat3],
                [lon1, lat1]  # Must be closed
            ]
        ]
    }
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
    def validate_polygon(cls, v: List[List[List[float]]]) -> List[List[List[float]]]:
        """
        Validate polygon geometry:
        1. Has exterior ring
        2. Ring is closed (first == last point)
        3. At least 4 points (3 vertices + closing point)
        4. Valid geometry (no self-intersections)
        5. Minimum area >= 0.1 ha
        """
        if not v or len(v) == 0:
            raise ValueError("Polygon must have at least one ring")

        exterior_ring = v[0]

        # Check minimum points
        if len(exterior_ring) < 4:
            raise ValueError(
                f"Polygon must have at least 4 points (3 vertices + closing point), "
                f"got {len(exterior_ring)}"
            )

        # Check if closed
        first_point = exterior_ring[0]
        last_point = exterior_ring[-1]

        if first_point != last_point:
            raise ValueError(
                f"Polygon must be closed (first point must equal last point). "
                f"First: {first_point}, Last: {last_point}"
            )

        # Validate using Shapely
        try:
            geom_dict = {"type": "Polygon", "coordinates": v}
            polygon: Polygon = shape(geom_dict)

            if not polygon.is_valid:
                reason = explain_validity(polygon)
                raise ValueError(f"Invalid polygon geometry: {reason}")

            # Calculate area (approximate conversion to hectares)
            centroid_lat = polygon.centroid.y
            area_deg2 = polygon.area

            # Convert to square meters
            meters_per_degree_lon = 111320 * math.cos(math.radians(centroid_lat))
            meters_per_degree_lat = 111320
            area_m2 = area_deg2 * meters_per_degree_lon * meters_per_degree_lat
            area_ha = area_m2 / 10000  # 1 ha = 10,000 m²

            if area_ha < 0.1:
                raise ValueError(
                    f"Polygon area must be at least 0.1 hectares, got {area_ha:.4f} ha"
                )

        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"Error validating polygon geometry: {str(e)}")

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
    """Schema for paginated field list response."""

    total: int = Field(..., description="Total number of fields matching filters")
    fields: List[FieldListItem] = Field(..., description="List of fields")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 150,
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
