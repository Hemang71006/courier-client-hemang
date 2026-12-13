
"""
Purpose: Provide a reusable authenticated client for the FastShip API.
Milestone: M06 - Status Codes to Exceptions
"""

import os
import requests
from dotenv import load_dotenv
from datetime import date, datetime
from requests.exceptions import ConnectionError, Timeout
from .retry import request_with_retry
from .errors import (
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

    def _get_error_details(self, response):
        """Safely extract error information from an API response."""
        try:
            data = response.json()
        except ValueError:
            return "FastShip API request failed", "", {}

        if not isinstance(data, dict):
            return "FastShip API request failed", "", {}

        error = data.get("error", {})

        if not isinstance(error, dict):
            return "FastShip API request failed", "", {}

        message = error.get(
            "message",
            "FastShip API request failed",
        )
        code = error.get("code", "")

        # Support field errors returned under either common key.
        field_errors = error.get(
            "fields",
            error.get("details", {}),
        )

        if not isinstance(field_errors, dict):
            field_errors = {}

        return message, code, field_errors

    def _request(self, method, path, **kwargs):
        """Send an API request and map failures to courier exceptions."""

        try:
            response = request_with_retry(
                self.session,
                method,
                f"{self.base_url}{path}",
                timeout=self.timeout,
                **kwargs,
            )
        except Timeout as exc:
            raise UpstreamTimeout(
                "FastShip API request timed out"
            ) from exc
        except ConnectionError as exc:
            raise UpstreamUnavailable(
                "Unable to connect to FastShip API"
            ) from exc

        # Return successful HTTP responses to the API method.
        if response.ok:
            return response

        message, error_code, field_errors = (
            self._get_error_details(response)
        )
        status_code = response.status_code

        # Map HTTP status codes to custom exceptions.
        if status_code == 400:
            raise BadRequest(message)

        if status_code in (401, 403):
            raise AuthenticationError(message)

        if status_code == 404:
            raise ShipmentNotFound(message)

        if status_code == 409:
            if error_code == "ALREADY_PICKED_UP":
                raise CancellationNotAllowed(message)

            raise ConflictError(message)

        if status_code == 422:
            raise ValidationFailed(message, field_errors)

        if status_code == 429:
            retry_after = response.headers.get("Retry-After")

            try:
                retry_after = (
                    float(retry_after)
                    if retry_after is not None
                    else None
                )
            except (TypeError, ValueError):
                retry_after = None

            raise RateLimited(message, retry_after)

        if status_code in (500, 502, 503, 504):
            raise ServerError(message)

        # Handle any other unsuccessful HTTP response.
        raise ServerError(
            f"Unexpected HTTP status {status_code}: {message}"
        )

    def create_shipment(
        self,
        request: ShipmentRequest,
        idempotency_key: str,
    ) -> Shipment:
        """Create a shipment and return its typed response."""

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
        headers = {"Idempotency-Key": idempotency_key}

        # Send the POST request through the central request handler.
        response = self._request(
            "POST",
            "/shipments",
            json=payload,
            headers=headers,
        )

        # Expect HTTP 201 for successful shipment creation.
        if response.status_code != 201:
            raise ServerError(
                f"Expected HTTP 201, received {response.status_code}"
            )

        # Convert the JSON response into a Shipment dataclass.
        data = response.json()

        return Shipment(
            awb=data["awb"],
            status=data["status"],
            eta=date.fromisoformat(data["eta"]),
        )

    def track(self, awb: str) -> Tracking:
        """Fetch shipment tracking information by AWB."""

        # Send the GET request through the central request handler.
        response = self._request(
            "GET",
            f"/shipments/{awb}",
        )

        # Convert the JSON response into a Python dictionary.
        data = response.json()

        # Convert each raw event dictionary into a TrackingEvent.
        events = [
            TrackingEvent(
                ts=datetime.fromisoformat(
                    event["ts"].replace("Z", "+00:00")
                ),
                location=event["location"],
                note=event["note"],
            )
            for event in data["events"]
        ]

        # Get the latest event from the event list.
        last_event = (
            f"{events[-1].note} at {events[-1].location}"
            if events
            else ""
        )

        # Return the complete tracking information.
        return Tracking(
            awb=data["awb"],
            status=data["status"],
            last_event=last_event,
            events=events,
        )

    def update_address(self, awb: str, address: dict) -> dict:
        """Update the delivery address of a shipment."""

        # Send the PUT request through the central request handler.
        response = self._request(
            "PUT",
            f"/shipments/{awb}/address",
            json=address,
        )

        # Return the updated shipment response.
        return response.json()

    def cancel(self, awb: str) -> bool:
        """Cancel a shipment using its AWB."""

        # Send the DELETE request through the central request handler.
        response = self._request(
            "DELETE",
            f"/shipments/{awb}",
        )

        # HTTP 204 means cancellation succeeded with no response body.
        if response.status_code == 204:
            return True

        # Reject unexpected successful status codes.
        raise ServerError(
            f"Expected HTTP 204, received {response.status_code}"
        )

    def iter_shipments(self, status=None, page_size=100):
        """Yield shipments from all API pages lazily."""

        page = 1

        while page is not None:
            # Prepare pagination parameters.
            params = {
                "page": page,
                "page_size": page_size,
            }

            # Apply status filtering when provided.
            if status is not None:
                params["status"] = status

            # Fetch the current page.
            response = self._request(
                "GET",
                "/shipments",
                params=params,
            )

            data = response.json()

            # Convert each API record into a Shipment object.
            for item in data["items"]:
                yield Shipment(
                    awb=item["awb"],
                    status=item["status"],
                    eta=date.fromisoformat(item["eta"]),
                )

            # Move to the next page, or stop when it is null.
            page = data["next_page"]