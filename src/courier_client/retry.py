"""
Retry handling and request logging for temporary FastShip API failures.
Milestone: M09 - Command Line Tool and Logging
"""

import logging
import random
import time
import uuid
from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import urlsplit

import requests

RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
RETRYABLE_EXCEPTIONS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
)
MAX_ATTEMPTS = 3

_LOGGER = logging.getLogger(__name__)


def _get_retry_delay(response: requests.Response | None, attempt: int) -> float:
    """Calculate delay using Retry-After or exponential backoff."""

    retry_after = response.headers.get("Retry-After") if response else None

    if retry_after:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            pass

    base_delay = 0.5 * (2**attempt)
    jitter: float = random.uniform(0, base_delay * 0.2)

    return float(base_delay + jitter)


def _sanitize_path(url: str) -> str:
    """Return only the URL path so query values are never logged."""

    return urlsplit(url).path or "/"


def _log_attempt(
    request_id: str,
    method: str,
    path: str,
    status: str,
    duration_ms: float,
) -> None:
    """Log one HTTP attempt without exposing sensitive request data."""

    _LOGGER.info(
        "Request ID=%s METHOD=%s PATH=%s STATUS=%s DURATION=%.0fms",
        request_id,
        method,
        path,
        status,
        duration_ms,
    )


def request_with_retry(
    session: requests.Session,
    method: str,
    url: str,
    timeout: tuple[float, float],
    sleep: Callable[[float], None] = time.sleep,
    request_id: str | None = None,
    log_path: str | None = None,
    **kwargs: Any,
) -> requests.Response:
    """Retry temporary request failures and log every attempt."""

    method = method.upper()

    # Generate one request ID per logical request, shared by every attempt.
    request_id = request_id or uuid.uuid4().hex[:12]
    path = log_path or _sanitize_path(url)

    # Copy caller headers and add the request ID without mutating the input.
    headers_value = kwargs.pop("headers", None)
    headers = dict(headers_value) if isinstance(headers_value, Mapping) else {}
    headers["X-Request-ID"] = request_id

    has_idempotency_key = any(str(key).lower() == "idempotency-key" for key in headers)

    retry_allowed = method in {"GET", "PUT", "DELETE"} or (
        method == "POST" and has_idempotency_key
    )

    for attempt in range(MAX_ATTEMPTS):
        started = time.perf_counter()

        try:
            response = session.request(
                method,
                url,
                timeout=timeout,
                headers=headers,
                **kwargs,
            )
        except RETRYABLE_EXCEPTIONS:
            duration_ms = (time.perf_counter() - started) * 1000

            # No HTTP response exists, so report a clear network status.
            _log_attempt(
                request_id,
                method,
                path,
                "NETWORK_ERROR",
                duration_ms,
            )

            if not retry_allowed or attempt == MAX_ATTEMPTS - 1:
                raise

            delay = _get_retry_delay(None, attempt)
        else:
            duration_ms = (time.perf_counter() - started) * 1000

            # Log every response, including retryable and final failures.
            _log_attempt(
                request_id,
                method,
                path,
                str(response.status_code),
                duration_ms,
            )

            if response.status_code not in RETRYABLE_STATUS_CODES or not retry_allowed:
                return response

            if attempt == MAX_ATTEMPTS - 1:
                return response

            delay = _get_retry_delay(response, attempt)

        sleep(delay)

    raise RuntimeError("Unexpected retry execution state")
