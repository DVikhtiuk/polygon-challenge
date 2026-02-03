import math

from shapely.geometry import Polygon, shape
from shapely.validation import explain_validity

from app.schemas.field import (
    GeoJSONGeometry,
)
from app.exc import (
    GeometryValidationError,
    AreaValidationError,
    PolygonNotClosedError,
    SelfIntersectionError,
    InsufficientPointsError,
)


def validate_geometry(geometry: GeoJSONGeometry) -> Polygon:
    """
    Detailed geometry validation with specific exceptions.

    Args:
        geometry: GeoJSON geometry to validate

    Returns:
        Validated Shapely polygon

    Raises:
        InsufficientPointsError: Less than 4 points
        PolygonNotClosedError: First point != last point
        SelfIntersectionError: Polygon has self-intersections
        GeometryValidationError: Other geometry errors
        AreaValidationError: Area is too small
    """
    coords = geometry.coordinates[0]

    # 1. Check minimum points (should already be validated by Pydantic, but double-check)
    if len(coords) < 4:
        raise InsufficientPointsError(num_points=len(coords))

    # 2. Check if polygon is closed
    first_point = coords[0]
    last_point = coords[-1]

    if first_point != last_point:
        raise PolygonNotClosedError(first_point=first_point, last_point=last_point)

    # 3. Create Shapely polygon for advanced validation
    try:
        geom_dict = {"type": "Polygon", "coordinates": geometry.coordinates}
        polygon: Polygon = shape(geom_dict)
    except Exception as e:
        raise GeometryValidationError(
            message=f"Failed to create polygon geometry: {str(e)}"
        )

    # 4. Check if geometry is valid (no self-intersections, etc.)
    if not polygon.is_valid:
        reason = explain_validity(polygon)

        # Specific error for self-intersections
        if "Self-intersection" in reason or "self-intersection" in reason.lower():
            raise SelfIntersectionError(reason=reason)
        else:
            raise GeometryValidationError(
                message=f"Invalid polygon geometry: {reason}",
                details={"shapely_reason": reason},
            )

    # 5. Calculate area and check minimum (0.1 ha)
    try:
        centroid_lat = polygon.centroid.y
        area_deg2 = polygon.area

        # Convert square degrees to square meters
        # 1 degree latitude ≈ 111,320 meters
        # 1 degree longitude ≈ 111,320 * cos(latitude) meters
        meters_per_degree_lon = 111320 * math.cos(math.radians(centroid_lat))
        meters_per_degree_lat = 111320
        area_m2 = area_deg2 * meters_per_degree_lon * meters_per_degree_lat
        area_ha = area_m2 / 10000  # Convert to hectares (1 ha = 10,000 m²)

        if area_ha < 0.1:
            raise AreaValidationError(
                message="Field area must be at least 0.1 hectares",
                current_area=area_ha,
            )
    except AreaValidationError:
        raise
    except Exception as e:
        raise GeometryValidationError(
            message=f"Failed to calculate polygon area: {str(e)}"
        )

    return polygon
