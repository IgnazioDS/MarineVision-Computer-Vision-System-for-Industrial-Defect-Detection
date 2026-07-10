"""Response envelope for all API endpoints."""

from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def ok(
    data: Any = None,
    meta: dict[str, Any] | None = None,
    status_code: int = 200,
) -> JSONResponse:
    """Return a successful response envelope.

    Args:
        data: Response payload (optional).
        meta: Metadata object, typically used for pagination.
        status_code: HTTP status code (default 200).

    Returns:
        JSONResponse with envelope structure.
    """
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(
            {
                "success": True,
                "data": data,
                "error": None,
                "meta": meta,
            }
        ),
    )


def fail(
    message: str,
    status_code: int = 400,
) -> JSONResponse:
    """Return an error response envelope.

    Args:
        message: User-friendly error message.
        status_code: HTTP status code.

    Returns:
        JSONResponse with error envelope structure.
    """
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(
            {
                "success": False,
                "data": None,
                "error": message,
                "meta": None,
            }
        ),
    )
