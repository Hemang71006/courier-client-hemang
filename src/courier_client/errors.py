"""
Purpose: Define the exception hierarchy for FastShip API errors.
Milestone: M06 - Status Codes to Exceptions
"""


# Base exception for all courier client errors.
class CourierError(Exception):
    """Base exception for courier client errors."""


# Raised for HTTP 400 responses.
class BadRequest(CourierError):
    """Raised when the request is invalid."""


# Raised for HTTP 401 and 403 responses.
class AuthenticationError(CourierError):
    """Raised when authentication fails."""


# Raised when a shipment cannot be found.
class ShipmentNotFound(CourierError):
    """Raised when the requested shipment does not exist."""


# Base exception for HTTP 409 conflicts.
class ConflictError(CourierError):
    """Raised when a request conflicts with the shipment state."""


# Raised when a shipment cannot be cancelled.
class CancellationNotAllowed(ConflictError):
    """Raised when shipment cancellation is not allowed."""


# Raised for HTTP 422 validation errors.
class ValidationFailed(CourierError):
    """Raised when server-side validation fails."""

    def __init__(
        self,
        message: str,
        field_errors: dict[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.field_errors: dict[str, object] = field_errors or {}


# Raised for HTTP 429 rate-limit responses.
class RateLimited(CourierError):
    """Raised when the API rate limit is exceeded."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


# Raised for HTTP 5xx server errors.
class ServerError(CourierError):
    """Raised when the FastShip server encounters an error."""


# Raised when a request times out.
class UpstreamTimeout(CourierError):
    """Raised when the API request times out."""


# Raised when the API server cannot be reached.
class UpstreamUnavailable(CourierError):
    """Raised when the API server is unavailable."""
