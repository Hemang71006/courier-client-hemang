"""
Purpose: Provide a reusable authenticated client for the FastShip API.
Milestone: M06 - Status Codes to Exceptions
"""

import os
import uuid
from collections.abc import Iterator
from datetime import date, datetime
from typing import Any, cast

import requests
from dotenv import load_dotenv
from requests.exceptions import ConnectionError, Timeout

from .errors import (
    AuthenticationError,
    BadRequest,
    CancellationNotAllowed,
    ConflictError,
    RateLimited,
    ServerError,
    ShipmentNotFound,
    UpstreamTimeout,
    UpstreamUnavailable,
    ValidationFailed,
)
from .models import (
    Shipment,
    ShipmentRequest,
    Tracking,
    TrackingEvent,
)
from .retry import request_with_retry

# Load environment variables from the project's .env file.
load_dotenv()

# Workbook example endpoint used when no base URL is supplied.
DEFAULT_BASE_URL = "https://api.fastship.example/v1"


class FastShipClient:
    """Reusable authenticated client for the FastShip API."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        token: str | None = None,
        timeout: tuple[float, float] = (3.05, 10.0),
    ):
        # Read the workbook token variable, allowing an explicit override.
        token_value = token or os.getenv("FASTSHIP_TOKEN")

        # Ensure that an API token is available.
        if not token_value:
            raise ValueError("FastShip API token is required.")

        self.token = token_value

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
                "User-Agent": "courier-client/0.1.0",
            }
        )

    def _get_error_details(
        self, response: requests.Response
    ) -> tuple[str, str, dict[str, object]]:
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

        message_value = error.get(
            "message",
            "FastShip API request failed",
        )
        code_value = error.get("code", "")

        # Support field errors returned under either common key.
        field_errors = error.get(
            "fields",
            error.get("details", {}),
        )

        if not isinstance(field_errors, dict):
            field_errors = {}

        message = (
            message_value if isinstance(message_value, str) else str(message_value)
        )
        code = code_value if isinstance(code_value, str) else ""

        return message, code, field_errors

    def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> requests.Response:
        """Send an API request and map failures to courier exceptions."""

        # Generate one request ID for this logical API request.
        request_id = uuid.uuid4().hex[:12]

        try:
            response = request_with_retry(
                self.session,
                method,
                f"{self.base_url}{path}",
                timeout=self.timeout,
                request_id=request_id,
                log_path=path,
                **kwargs,
            )
        except Timeout as exc:
            raise UpstreamTimeout("FastShip API request timed out") from exc
        except ConnectionError as exc:
            raise UpstreamUnavailable("Unable to connect to FastShip API") from exc

        # Return successful HTTP responses to the API method.
        if response.ok:
            return response

        message, error_code, field_errors = self._get_error_details(response)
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
            retry_after_header = response.headers.get("Retry-After")
            retry_after: float | None

            try:
                retry_after = (
                    float(retry_after_header)
                    if retry_after_header is not None
                    else None
                )
            except (TypeError, ValueError):
                retry_after = None

            raise RateLimited(message, retry_after)

        if status_code in (500, 502, 503, 504):
            raise ServerError(message)

        # Handle any other unsuccessful HTTP response.
        raise ServerError(f"Unexpected HTTP status {status_code}: {message}")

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
            raise ServerError(f"Expected HTTP 201, received {response.status_code}")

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
                ts=datetime.fromisoformat(event["ts"].replace("Z", "+00:00")),
                location=event["location"],
                note=event["note"],
            )
            for event in data["events"]
        ]

        # Get the latest event from the event list.
        last_event = f"{events[-1].note} at {events[-1].location}" if events else ""

        # Return the complete tracking information.
        return Tracking(
            awb=data["awb"],
            status=data["status"],
            last_event=last_event,
            events=events,
        )

    def update_address(self, awb: str, address: dict[str, object]) -> dict[str, object]:
        """Update the delivery address of a shipment."""

        # Send the PUT request through the central request handler.
        response = self._request(
            "PUT",
            f"/shipments/{awb}/address",
            json=address,
        )

        # Return the updated shipment response.
        return cast(dict[str, object], response.json())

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
        raise ServerError(f"Expected HTTP 204, received {response.status_code}")

    def iter_shipments(
        self,
        status: str | None = None,
        page_size: int = 100,
    ) -> Iterator[Shipment]:
        """Yield shipments from all API pages lazily."""

        page = 1

        while page is not None:
            # Prepare pagination parameters.
            params: dict[str, int | str] = {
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
