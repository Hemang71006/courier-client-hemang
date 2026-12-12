
from dataclasses import dataclass
from datetime import date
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
