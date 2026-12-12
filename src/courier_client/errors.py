# Raised when the requested shipment AWB does not exist.
class ShipmentNotFound(Exception):
    """Exception raised when a shipment cannot be found."""

# Raised when a shipment cannot be cancelled.
class CancellationNotAllowed(Exception):
    """Exception raised when shipment cancellation is not allowed."""