"""Custom exceptions for the application."""

from typing import Any, Dict, Optional


class AppException(Exception):
    """Base exception for all application errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_type: str = "application_error",
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_type = error_type
        self.details = details or {}
        super().__init__(self.message)


class ValidationException(AppException):
    """Base exception for validation errors (400)."""

    def __init__(
        self,
        message: str,
        error_type: str = "validation_error",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=400,
            error_type=error_type,
            details=details,
        )


class GeometryValidationError(ValidationException):
    """Raised when geometry is invalid (not closed, self-intersection, etc.)."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_type="geometry_validation_error",
            details=details,
        )


class AreaValidationError(ValidationException):
    """Raised when field area is too small."""

    def __init__(self, message: str, current_area: Optional[float] = None):
        details = {}
        if current_area is not None:
            details["current_area_ha"] = round(current_area, 4)
            details["minimum_area_ha"] = 0.1

        super().__init__(
            message=message,
            error_type="area_validation_error",
            details=details,
        )


class PolygonNotClosedError(GeometryValidationError):
    """Raised when polygon is not closed."""

    def __init__(self, first_point: list, last_point: list):
        super().__init__(
            message=f"Polygon must be closed. First point {first_point} must equal last point {last_point}",
            details={
                "first_point": first_point,
                "last_point": last_point,
            },
        )


class SelfIntersectionError(GeometryValidationError):
    """Raised when polygon has self-intersections."""

    def __init__(self, reason: str):
        super().__init__(
            message=f"Polygon has self-intersection: {reason}",
            details={"shapely_reason": reason},
        )


class InsufficientPointsError(GeometryValidationError):
    """Raised when polygon has less than 4 points."""

    def __init__(self, num_points: int):
        super().__init__(
            message=f"Polygon must have at least 4 points (3 vertices + closing point), got {num_points}",
            details={
                "current_points": num_points,
                "minimum_points": 4,
            },
        )


class ResourceNotFoundException(AppException):
    """Raised when a resource is not found (404)."""

    def __init__(self, resource: str, resource_id: Any):
        super().__init__(
            message=f"{resource} with id '{resource_id}' not found",
            status_code=404,
            error_type="resource_not_found",
            details={
                "resource": resource,
                "resource_id": str(resource_id),
            },
        )


class FieldNotFoundException(ResourceNotFoundException):
    """Raised when field is not found."""

    def __init__(self, field_id: Any):
        super().__init__(resource="Field", resource_id=field_id)


class CoordinateValidationError(ValidationException):
    """Raised when coordinates are out of valid range."""

    def __init__(
        self, coordinate_type: str, value: float, min_val: float, max_val: float
    ):
        super().__init__(
            message=f"{coordinate_type} must be between {min_val} and {max_val}, got {value}",
            error_type="coordinate_validation_error",
            details={
                "coordinate_type": coordinate_type,
                "value": value,
                "min": min_val,
                "max": max_val,
            },
        )


class AreaRangeValidationError(ValidationException):
    """Raised when min_area > max_area."""

    def __init__(self, min_area: float, max_area: float):
        super().__init__(
            message=f"min_area ({min_area}) cannot be greater than max_area ({max_area})",
            error_type="area_range_validation_error",
            details={
                "min_area": min_area,
                "max_area": max_area,
            },
        )


class InvalidPageError(ValidationException):
    """Raised when page number is invalid."""

    def __init__(self, page: int, total_pages: int):
        super().__init__(
            message=f"Invalid page number. Page {page} requested but only {total_pages} pages available.",
            error_type="invalid_page_error",
            details={
                "requested_page": page,
                "total_pages": total_pages,
                "max_page": total_pages,
            },
        )


class MinAreaThresholdError(ValidationException):
    """Raised when min_area is less than 0.1 hectares."""

    def __init__(self, min_area: float):
        super().__init__(
            message=f"min_area must be at least 0.1 hectares, got {min_area} ha",
            error_type="min_area_threshold_error",
            details={
                "min_area": min_area,
                "minimum_allowed": 0.1,
            },
        )
