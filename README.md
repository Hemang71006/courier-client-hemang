
# Courier Client

A reusable Python client library and CLI for interacting with courier APIs. It supports booking, tracking, updating, and cancelling shipments through HTTP requests.

## Planned Features

- Shipment creation
- Tracking
- Address updates
- Cancellation
- Error handling
- Retries
- Pagination
- CLI

## M01 - Explore HTTP Basics

Explored basic HTTP communication using the Python Requests library before implementing the reusable FastShip client.

**Concepts covered:**
- Checking HTTP status codes and response success.
- Sending custom request headers.
- Sending JSON payloads using POST requests.
- Configuring request timeouts.

**Learning script:** `http_basics.py`

## M02 - Authenticated FastShip Client

Implemented a reusable authenticated client for communicating with the FastShip API.

**Concepts covered:**
- Creating a reusable HTTP client using `requests.Session`.
- Sending Bearer token authentication through default headers.
- Configuring default request headers.
- Loading API credentials from environment variables using `python-dotenv`.
- Configuring connection and read timeouts.
- Keeping API credentials outside the source code.

**Main implementation:** `src/courier_client/client.py`

**Environment template:** `.env.example`

## M03 - Create Shipment

Implemented shipment creation using the FastShip API.

**Concepts covered:**
- Sending POST requests with JSON payloads.
- Using an idempotency key to prevent duplicate shipment bookings.
- Converting request dataclasses into JSON-compatible data.
- Parsing API responses into a typed `Shipment` dataclass.
- Converting the ETA string into a Python `date` object.
- Handling unsuccessful HTTP responses.

**Main implementation:** `src/courier_client/client.py`

**Data models:** `src/courier_client/models.py`

**API endpoint:** `POST /shipments`

## M04 - Track a Shipment

Implemented shipment tracking using the FastShip API.

**Concepts covered:**
- Sending GET requests to retrieve shipment details.
- Handling HTTP 404 using a custom `ShipmentNotFound` exception.
- Parsing JSON tracking responses.
- Converting ISO 8601 timestamps into Python `datetime` objects.
- Converting raw tracking events into typed dataclasses.
- Identifying the latest tracking event.

**Main implementation:** `src/courier_client/client.py`

**Data models:** `src/courier_client/models.py`

**Custom exception:** `src/courier_client/errors.py`

**API endpoint:** `GET /shipments/{awb}`

## M05 - Update and Cancel Shipment

Implemented shipment address updates and cancellation using the FastShip API.

**Concepts covered:**
- Sending PUT requests with JSON address data.
- Sending DELETE requests to cancel shipments.
- Handling HTTP 204 responses with empty bodies.
- Handling HTTP 409 conflicts using a custom `CancellationNotAllowed` exception.
- Returning a boolean to indicate successful cancellation.

**Main implementation:** `src/courier_client/client.py`

**Custom exceptions:** `src/courier_client/errors.py`

**API endpoints:**
- `PUT /shipments/{awb}/address`
- `DELETE /shipments/{awb}`