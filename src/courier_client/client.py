
import os
import requests
from dotenv import load_dotenv
from .models import Shipment, ShipmentRequest
from datetime import date

# Load environment variables from the project's .env file.
load_dotenv()


class FastShipClient:
    """Reusable authenticated client for the FastShip API."""

    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: tuple[float, float] = (3.05, 10.0),
    ):
        # Use the provided token or read it from the environment.
        self.token = token or os.getenv("FASTSHIP_API_TOKEN")

        # Ensure that an API token is available.
        if not self.token:
            raise ValueError("FastShip API token is required.")

        # Remove trailing slash from the base URL.
        self.base_url = base_url.rstrip("/")

        # Store the request timeout configuration.
        self.timeout = timeout

        # Create a reusable HTTP session.
        self.session = requests.Session()

        # Set default headers for every API request.
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/json",
                "User-Agent": "courier-sdk/0.1",
            }
        )

    
    
    def create_shipment(
        self,
        request: ShipmentRequest,
        idempotency_key: str
    ) -> Shipment:
        """Create a shipment and return its typed response."""

        # Build the shipment creation endpoint.
        url = f"{self.base_url}/shipments"

        # Convert the request dataclass into a JSON-compatible dictionary.
        payload = {
            "order_id": request.order_id,
            "consignee": request.consignee,
            "phone": request.phone,
            "pincode": request.pincode,
            "weight_g": request.weight_g,
            "cod_amount": str(request.cod_amount),
        }

        # Add the idempotency key to prevent duplicate bookings.
        headers = {
            "Idempotency-Key": idempotency_key
        }

        # Send the POST request using the authenticated session.
        response = self.session.post(
            url,
            json=payload,
            headers=headers,
            timeout=self.timeout
        )

        # Expect HTTP 201 for successful shipment creation.
        if response.status_code != 201:
            response.raise_for_status()
            raise requests.HTTPError(
                f"Expected HTTP 201, received {response.status_code}",
                response=response
            )

        # Convert the JSON response into a Python dictionary.
        data = response.json()

        # Convert the response dictionary into a Shipment dataclass.
        return Shipment(
            awb=data["awb"],
            status=data["status"],
            eta=date.fromisoformat(data["eta"])
        )


