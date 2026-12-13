# Courier Client

Courier Client is a Python library and command line tool for the FastShip
courier API. It supports creating, tracking, updating, cancelling, and lazily
listing shipments. The project also provides centralized HTTP error handling,
retries, pagination, and safe request logging.

- **Version:** 1.0.0
- **Default API endpoint:** `https://api.fastship.example/v1`

The default endpoint is the workbook example endpoint. It is a placeholder, not
a live production service.

## Objectives

- Learn HTTP communication with Python and the Requests library.
- Build a reusable, authenticated FastShip API client.
- Convert API responses into typed Python dataclasses.
- Map HTTP and network failures to clear custom exceptions.
- Add safe timeout, retry, and pagination behaviour.
- Provide a simple `argparse` command line tool.
- Log HTTP attempts without exposing tokens or personal data.

## Main Features

- Authenticated `requests.Session` based client.
- Bearer token authentication using `FASTSHIP_TOKEN`.
- Shipment creation with idempotency keys.
- Shipment tracking with typed `Tracking` and `TrackingEvent` objects.
- Delivery address updates.
- Shipment cancellation, including HTTP 204 handling.
- Centralized exception hierarchy through `CourierError`.
- Timeout and retry handling with exponential backoff and jitter.
- Lazy shipment pagination through `iter_shipments()`.
- `courier` CLI with `track`, `cancel`, and `list` commands.
- Per-request logging with request ID, method, path, status, and duration.

## Technology Stack

- Python 3.10+
- Requests
- python-dotenv
- argparse (Python standard library)
- setuptools

## Project Structure

```text
courier-client-hemang/
├── .env.example
├── .gitignore
├── README.md
├── http_basics.py
├── pyproject.toml
├── requirements-dev.txt
└── src/
    └── courier_client/
        ├── __init__.py
        ├── client.py
        ├── cli.py
        ├── errors.py
        ├── logging_config.py
        ├── models.py
        └── retry.py
```

The local `.env` and `.venv/` are not tracked by Git.

## Prerequisites

- Windows 10 or later
- Python 3.10 or newer
- Git
- A FastShip API token for a real environment

Check Python:

```bat
py --version
```

## Installation and Setup on Windows

Clone the repository and enter the project folder:

```bat
git clone https://github.com/Hemang71006/courier-client-hemang.git
cd courier-client-hemang
```

Create and activate a virtual environment:

```bat
py -m venv .venv
.venv\Scripts\activate.bat
```

For PowerShell, activate with:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip and install the project in editable mode:

```bat
python -m pip install --upgrade pip
pip install -e .
```

Editable mode installs the `courier` command and uses the source files directly.

Optional development tools:

```bat
pip install -e ".[dev]"
```

## Environment Configuration

Create the local environment file from the template:

```bat
copy .env.example .env
```

Set the token in `.env`:

```text
FASTSHIP_TOKEN=your_token_here
```

`FASTSHIP_TOKEN` is the only supported token variable. The client,
`.env.example`, and this README use the same name.

`.env` contains a secret and must not be committed. Only `.env.example` belongs
in the repository.

## Python Client Usage

Import the client and models:

```python
from decimal import Decimal

from courier_client import FastShipClient, ShipmentRequest
```

### Initialize the client

```python
client = FastShipClient()
```

`FastShipClient()` reads `FASTSHIP_TOKEN` from the environment and uses the
default workbook endpoint. Values can also be provided explicitly:

```python
client = FastShipClient(
    base_url="https://api.fastship.example/v1",
    token="your_token_here",
)
```

### Create a shipment

```python
shipment = client.create_shipment(
    ShipmentRequest(
        order_id="ORD-1001",
        consignee="Aarav Sharma",
        phone="9999999999",
        pincode="560001",
        weight_g=500,
        cod_amount=Decimal("0"),
    ),
    idempotency_key="order-1001-create",
)

print(shipment.awb, shipment.status, shipment.eta)
```

### Track a shipment

```python
tracking = client.track("FS123456789")

print(tracking.awb, tracking.status)

for event in tracking.events:
    print(event.ts, event.location, event.note)
```

### Update a delivery address

```python
result = client.update_address(
    "FS123456789",
    {
        "line1": "12 Example Street",
        "city": "Bengaluru",
        "pincode": "560001",
    },
)

print(result)
```

### Cancel a shipment

```python
if client.cancel("FS123456789"):
    print("Shipment cancelled")
```

### List shipments lazily

```python
for shipment in client.iter_shipments(status="IN_TRANSIT"):
    print(shipment.awb, shipment.status, shipment.eta)
```

### Enable logging in Python

The CLI configures logging automatically. For direct Python use:

```python
from courier_client.logging_config import configure_logging

configure_logging()
```

## CLI Command Reference

```text
courier track <awb>
courier cancel <awb>
courier list [--status STATUS]
```

Show help:

```bat
courier --help
courier track --help
courier cancel --help
courier list --help
```

### Track a shipment

```bat
courier track FS123456789
```

Output:

```text
FS123456789 IN_TRANSIT Arrived at Bengaluru Hub (2026-11-22 18:10 UTC)
```

If there are no tracking events:

```text
FS123456789 IN_TRANSIT No tracking events available.
```

### Cancel a shipment

```bat
courier cancel FS123456789
```

Output:

```text
Shipment FS123456789 cancelled successfully.
```

### List shipments

```bat
courier list --status IN_TRANSIT
```

Output:

```text
FS123456789 IN_TRANSIT 2026-11-22
```

The status filter is optional:

```bat
courier list
```

If no shipments are returned:

```text
No shipments found.
```

## Exit Codes

| Exit code | Meaning |
| --------- | ------- |
| `0` | Successful operation |
| `1` | Courier/API error or client configuration error |
| `2` | Invalid command or missing/invalid arguments |

Examples:

- `courier track` without an AWB returns exit code 2.
- `courier bogus` returns exit code 2.
- Successful operations return exit code 0.
- `CourierError` failures return exit code 1.

## Authentication and Security

- The token is read from `FASTSHIP_TOKEN`.
- The token is sent as a Bearer token in the `Authorization` header.
- `.env` is ignored by Git and must never be committed.
- Tokens are never printed by the CLI.
- Tokens and authorization headers are never logged.
- Request and response bodies are never logged.
- Full phone numbers and query parameter values are never logged.
- Verbose HTTP wire logging is not enabled.

## HTTP Error Handling

All API requests pass through the centralized `_request()` method.

| HTTP status | Exception |
| ----------- | --------- |
| `400` | `BadRequest` |
| `401`, `403` | `AuthenticationError` |
| `404` | `ShipmentNotFound` |
| `409` with `ALREADY_PICKED_UP` | `CancellationNotAllowed` |
| Other `409` | `ConflictError` |
| `422` | `ValidationFailed` |
| `429` | `RateLimited` |
| `500`, `502`, `503`, `504` | `ServerError` |
| Other unsuccessful status | `ServerError` |
| Timeout | `UpstreamTimeout` |
| Connection failure | `UpstreamUnavailable` |

All of these inherit from `CourierError`. The CLI catches this base class and
prints a readable `Error:` message without a traceback.

## Retry Mechanism

- Maximum of three attempts per logical request.
- Retries HTTP `429`, `502`, `503`, and `504`.
- Retries connection errors and timeouts.
- Uses exponential backoff starting at 0.5 seconds.
- Adds random jitter to spread out retries.
- Respects the `Retry-After` header when it contains seconds.
- Retries `GET`, `PUT`, and `DELETE`.
- Retries `POST` only when an `Idempotency-Key` is present.
- Does not retry ordinary client errors such as `400`, `401`, `404`, or `422`.

## Lazy Pagination

`iter_shipments(status=None, page_size=100)` is a generator.

- Requests `GET /shipments` with `page` and `page_size`.
- Adds the optional `status` filter.
- Reads records from the `items` field.
- Follows the `next_page` value.
- Stops when `next_page` is `null`.
- Yields one `Shipment` at a time.
- Converts each ETA string into a Python `date`.
- Does not load all shipments into memory.

## Request Logging and Request ID

Every HTTP attempt produces one log entry:

```text
INFO Request ID=abc123 METHOD=GET PATH=/shipments/FS123456789 STATUS=200 DURATION=125ms
```

The log contains:

- HTTP method
- Sanitized request path
- HTTP status code, or `NETWORK_ERROR` when no response exists
- Duration in milliseconds using `time.perf_counter()`
- Request ID

Request ID behaviour:

- One unique ID is generated for each logical API request.
- The same ID is used for every retry attempt.
- The ID is sent in the `X-Request-ID` header.
- Every attempt log uses the same ID.

Logging configuration:

- `configure_logging()` configures the `courier_client` logger at INFO.
- Logs go to stderr; normal command output stays on stdout.
- The root logger is not configured.
- Calling `configure_logging()` again does not add duplicate handlers.

## Milestones

### M01 - HTTP Basics

Explored HTTP requests, status codes, headers, JSON POST data, and timeouts.

### M02 - Authenticated FastShip Client

Built the reusable authenticated client with a `requests.Session`, Bearer token,
default headers, environment configuration, and timeouts.

### M03 - Create Shipment

Added `POST /shipments`, JSON payloads, idempotency keys, and typed `Shipment`
responses.

### M04 - Track Shipment

Added `GET /shipments/{awb}`, HTTP 404 handling, timestamp parsing, and typed
tracking events.

### M05 - Update and Cancel Shipment

Added address updates and cancellation, including HTTP 204 handling for
cancellation with no response body.

### M06 - Status Codes to Exceptions

Added the `CourierError` hierarchy, centralized `_request()` handling, HTTP
status mapping, and network error handling.

### M07 - Timeout and Retry Handling

Added retries for temporary HTTP and network failures with backoff, jitter,
`Retry-After` support, and idempotency-aware POST retries.

### M08 - Pagination Iterator

Added lazy `iter_shipments()` pagination with status filtering and `next_page`
traversal.

### M09 - Command Line Tool and Logging

Added the `courier` CLI with `track`, `cancel`, and `list`, correct exit codes,
UTC output, request logging, request IDs, and the console script entry point.

## Learning Outcomes

- Sending authenticated HTTP requests with a reusable session.
- Structuring a small Python package into focused modules.
- Using dataclasses for typed API data.
- Designing exception handling around HTTP status codes.
- Retrying safely without duplicating non-idempotent requests.
- Streaming paginated data with generators.
- Building a CLI with the standard library.
- Separating stdout output from stderr logs.
- Protecting secrets and personal information in logs.

## Scope and Limitations

- The default endpoint is a placeholder and does not reach a live courier
  service.
- The CLI supports only `track`, `cancel`, and `list`. Creation and address
  updates are available through the Python API.
- Authentication uses a single static Bearer token.
- Token refresh and OAuth flows are out of scope.
- Pagination depends on the `next_page` value returned by the API.
