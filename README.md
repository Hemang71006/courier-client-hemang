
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


## M06 - Status Codes to Exceptions

Implemented centralized HTTP and network error handling using a common exception hierarchy.

**Concepts covered:**
- Creating a common `CourierError` base exception.
- Mapping HTTP 400, 401, 403, 404, 409, 422, 429, and server errors to custom exceptions.
- Handling connection errors and request timeouts.
- Creating a central `_request()` method to handle API communication.
- Refactoring shipment creation, tracking, address updates, and cancellation to use `_request()`.
- Extracting error messages and validation field details from API responses.
- Handling invalid JSON error responses safely.
- Extracting the `Retry-After` value from HTTP 429 responses.
- Preserving specific cancellation conflict handling through `CancellationNotAllowed`.

**Main implementation:** `src/courier_client/client.py`

**Custom exceptions:** `src/courier_client/errors.py`

**Public exports:** `src/courier_client/__init__.py`

## M07 – Timeout and Retry Handling

- Added centralized retry handling in `retry.py`.
- Maximum of three attempts for temporary failures.
- Uses exponential backoff starting at 0.5 seconds.
- Adds random jitter to avoid repeated simultaneous retries.
- Retries HTTP 429, 502, 503, and 504 responses.
- Retries connection errors and request timeouts.
- Respects the server's `Retry-After` header when it contains seconds.
- Retries POST requests only when an `Idempotency-Key` is provided.
- Does not retry ordinary client errors.

## M08 – Pagination Iterator

- Implemented `iter_shipments(status=None, page_size=100)` as a generator.
- Uses the `GET /shipments` endpoint to retrieve shipment records.
- Supports optional status filtering.
- Supports configurable page size.
- Reads shipment records from the `items` response field.
- Uses `next_page` to fetch subsequent pages.
- Stops when `next_page` becomes `null`.
- Uses `yield` to return one shipment at a time.
- Converts API ETA strings into Python `date` objects.
- Supports lazy pagination without loading all shipments into memory.

**Example usage:**

```python
for shipment in client.iter_shipments(
    status="IN_TRANSIT",
    page_size=2,
):
    print(shipment.awb)
```

**Expected output:**

```text
FS1
FS2
FS3
```
