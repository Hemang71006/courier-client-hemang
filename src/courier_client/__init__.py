
"""
Purpose: Expose the public FastShip client, models, and exceptions.
Milestone: M06 - Status Codes to Exceptions
"""

from .client import FastShipClient

from .errors import (
    CourierError,
    BadRequest,
    AuthenticationError,
    ShipmentNotFound,
    ConflictError,
    CancellationNotAllowed,
    ValidationFailed,
    RateLimited,
    ServerError,
    UpstreamTimeout,
    UpstreamUnavailable,
)

from .models import (
    Shipment,
    ShipmentRequest,
    Tracking,
    TrackingEvent,
)

__all__ = [
    "FastShipClient",
    "Shipment",
    "ShipmentRequest",
    "Tracking",
    "TrackingEvent",
    "CourierError",
    "BadRequest",
    "AuthenticationError",
    "ShipmentNotFound",
    "ConflictError",
    "CancellationNotAllowed",
    "ValidationFailed",
    "RateLimited",
    "ServerError",
    "UpstreamTimeout",
    "UpstreamUnavailable",
]
