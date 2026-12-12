# Raised when the requested shipment AWB does not exist.
class ShipmentNotFound(Exception):
    """Exception raised when a shipment cannot be found."""