
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


# Represents the shipment details sent to the API.
@dataclass
class ShipmentRequest:
    order_id: str
    consignee: str
    phone: str
    pincode: str
    weight_g: int
    cod_amount: Decimal


# Represents the shipment details received from the API.
@dataclass
class Shipment:
    awb: str
    status: str
    eta: date


from datetime import datetime


# Represents one tracking event received from the API.
@dataclass
class TrackingEvent:
    ts: datetime
    location: str
    note: str


# Represents the complete tracking information for a shipment.
@dataclass
class Tracking:
    awb: str
    status: str
    last_event: str
    events: list[TrackingEvent]