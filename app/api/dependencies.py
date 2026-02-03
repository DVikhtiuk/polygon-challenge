"""API dependencies and decorators."""

from functools import wraps
from typing import Callable, Any

from fastapi import HTTPException, status
from pydantic import ValidationError

from app.exc import AppException


def handle_exceptions(func: Callable) -> Callable:
    """
    Decorator to handle exceptions in API endpoints.

    Converts custom exceptions to appropriate HTTP responses:
    - AppException -> HTTP with status_code from exception
    - ValidationError -> 422 Unprocessable Entity
    - Exception -> 500 Internal Server Error

    Usage:
        @router.post("/fields")
        @handle_exceptions
        async def create_field(data: FieldCreate):
            return await service.create_field(data)
    """

    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return await func(*args, **kwargs)

        except AppException as e:
            # Custom application exceptions (400, 404, etc.)
            raise HTTPException(
                status_code=e.status_code,
                detail={
                    "error": e.error_type,
                    "message": e.message,
                    "details": e.details,
                },
            )

        except ValidationError as e:
            # Pydantic validation errors (422)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "pydantic_validation_error",
                    "message": "Request validation failed",
                    "details": e.errors(),
                },
            )

        except Exception as e:
            # Unexpected errors (500)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": "internal_server_error",
                    "message": f"An unexpected error occurred: {str(e)}",
                },
            )

    return wrapper
