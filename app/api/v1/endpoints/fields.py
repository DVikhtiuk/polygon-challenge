from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.fields_service import FieldService
from app.schemas.field import (
    FieldCreate,
    FieldResponse,
    FieldListResponse,
    FieldFindByPointResponse,
)
from app.api.dependencies import handle_exceptions

router = APIRouter(tags=["fields"], prefix="/fields")


def get_field_service(db: AsyncSession = Depends(get_session)) -> FieldService:
    """Dependency for field service."""
    return FieldService(db)


@router.post(
    "",
    response_model=FieldResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new field",
    description="Create a new agricultural field with polygon geometry and automatic area calculation",
    responses={
        201: {"description": "Field created successfully"},
        400: {
            "description": "Validation error (geometry, area)",
            "content": {
                "application/json": {
                    "examples": {
                        "not_closed": {
                            "summary": "Polygon not closed",
                            "value": {
                                "detail": {
                                    "error": "polygon_not_closed_error",
                                    "message": "Polygon must be closed. First point [30.52, 50.45] must equal last point [30.52, 50.46]",
                                    "details": {
                                        "first_point": [30.52, 50.45],
                                        "last_point": [30.52, 50.46],
                                    },
                                }
                            },
                        },
                        "self_intersection": {
                            "summary": "Self-intersecting polygon",
                            "value": {
                                "detail": {
                                    "error": "self_intersection_error",
                                    "message": "Polygon has self-intersection: Self-intersection[30.525 50.455]",
                                    "details": {
                                        "shapely_reason": "Self-intersection[30.525 50.455]"
                                    },
                                }
                            },
                        },
                        "area_too_small": {
                            "summary": "Area too small",
                            "value": {
                                "detail": {
                                    "error": "area_validation_error",
                                    "message": "Field area must be at least 0.1 hectares",
                                    "details": {
                                        "current_area_ha": 0.0089,
                                        "minimum_area_ha": 0.1,
                                    },
                                }
                            },
                        },
                    }
                }
            },
        },
        422: {"description": "Malformed request"},
        500: {"description": "Internal server error"},
    },
)
@handle_exceptions
async def create_field(
    field_data: FieldCreate,
    service: FieldService = Depends(get_field_service),
) -> FieldResponse:
    """
    Create a new agricultural field.

    **Validations:**
    - Polygon must be closed (first point == last point)
    - Minimum 4 points (3 vertices + closing point)
    - No self-intersections
    - Minimum area >= 0.1 hectares

    **Returns:**
    - Created field with ID, calculated area, and full geometry
    """
    return await service.create_field(field_data)


@router.get(
    "",
    response_model=FieldListResponse,
    summary="Get list of fields",
    description="Get paginated list of fields with optional filtering",
    responses={
        200: {
            "description": "Fields retrieved successfully",
        },
        400: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "examples": {
                        "min_area_threshold": {
                            "summary": "min_area < 0.1 hectares",
                            "value": {
                                "detail": {
                                    "error": "min_area_threshold_error",
                                    "message": "min_area must be at least 0.1 hectares, got 0.05 ha",
                                    "details": {
                                        "min_area": 0.05,
                                        "minimum_allowed": 0.1,
                                    },
                                }
                            },
                        },
                        "area_range_error": {
                            "summary": "min_area > max_area",
                            "value": {
                                "detail": {
                                    "error": "area_range_validation_error",
                                    "message": "min_area (100.0) cannot be greater than max_area (50.0)",
                                    "details": {
                                        "min_area": 100.0,
                                        "max_area": 50.0,
                                    },
                                }
                            },
                        },
                        "invalid_page": {
                            "summary": "Page out of range",
                            "value": {
                                "detail": {
                                    "error": "invalid_page_error",
                                    "message": "Invalid page number. Page 10 requested but only 3 pages available.",
                                    "details": {
                                        "requested_page": 10,
                                        "total_pages": 3,
                                        "max_page": 3,
                                    },
                                }
                            },
                        },
                    }
                }
            },
        },
    },
)
@handle_exceptions
async def get_fields(
    crop: Optional[str] = Query(
        None,
        description="Filter by crop type (prefix match, case-sensitive)",
        examples=["Пшениця"],
    ),
    owner: Optional[str] = Query(
        None,
        description="Filter by owner name (prefix match, case-sensitive)",
        examples=["Іванов"],
    ),
    min_area: Optional[float] = Query(
        None,
        ge=0.1,
        description="Minimum area in hectares (must be >= 0.1 ha, system minimum)",
        examples=[10.0],
    ),
    max_area: Optional[float] = Query(
        None,
        ge=0.1,
        description="Maximum area in hectares (must be >= 0.1 ha and >= min_area)",
        examples=[100.0],
    ),
    page: int = Query(
        1,
        ge=1,
        description="Page number (1-indexed). Returns 400 if page > total_pages.",
        examples=[1],
    ),
    page_size: int = Query(
        50,
        ge=1,
        le=1000,
        description="Number of items per page (max 1000)",
        examples=[50],
    ),
    service: FieldService = Depends(get_field_service),
) -> FieldListResponse:
    return await service.get_fields_list(
        crop=crop,
        owner=owner,
        min_area=min_area,
        max_area=max_area,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/find-by-point",
    response_model=FieldFindByPointResponse,
    summary="Find fields by point",
    description="Find all fields containing a given geographic point",
    responses={
        200: {
            "description": "Fields found",
            "content": {
                "application/json": {
                    "example": {
                        "query_point": {"lon": 30.5250, "lat": 50.4550},
                        "fields": [
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Поле №1 - Пшениця",
                                "area_ha": 78.99,
                                "crop": "Пшениця",
                                "owner": "Іванов І.І.",
                                "distance_to_center_m": 125.5,
                            }
                        ],
                        "query_time_ms": 12.34,
                    }
                }
            },
        },
        400: {
            "description": "Invalid coordinates",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "error": "coordinate_validation_error",
                            "message": "Longitude must be between -180 and 180, got 200",
                            "details": {
                                "coordinate_type": "Longitude",
                                "value": 200,
                                "min": -180,
                                "max": 180,
                            },
                        }
                    }
                }
            },
        },
        500: {"description": "Internal server error"},
    },
)
@handle_exceptions
async def find_fields_by_point(
    lon: float = Query(
        ..., ge=-180, le=180, description="Longitude", examples=[30.5250]
    ),
    lat: float = Query(..., ge=-90, le=90, description="Latitude", examples=[50.4550]),
    service: FieldService = Depends(get_field_service),
) -> FieldFindByPointResponse:
    """
    Find fields containing a given point.

    **CORE endpoint** - optimized geospatial search using GIST index.

    **Performance:**
    - Expected query time: < 50ms for 1000+ fields
    - Uses PostGIS GIST spatial index

    **Returns:**
    - Fields containing the point
    - Distance to field center (meters)
    - Query execution time (milliseconds)
    """
    return await service.find_fields_by_point(lon, lat)


@router.get(
    "/{field_id}",
    response_model=FieldResponse,
    summary="Get field by ID",
    description="Get detailed information about a specific field including full geometry",
    responses={
        200: {"description": "Field found"},
        404: {
            "description": "Field not found",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "error": "resource_not_found",
                            "message": "Field with id '550e8400-e29b-41d4-a716-446655440000' not found",
                            "details": {
                                "resource": "Field",
                                "resource_id": "550e8400-e29b-41d4-a716-446655440000",
                            },
                        }
                    }
                }
            },
        },
        500: {"description": "Internal server error"},
    },
)
@handle_exceptions
async def get_field(
    field_id: UUID,
    service: FieldService = Depends(get_field_service),
) -> FieldResponse:
    """
    Get field by ID.

    **Returns:**
    - Field details with full GeoJSON geometry

    **Raises:**
    - `404`: Field not found
    """
    return await service.get_field_by_id(field_id)
