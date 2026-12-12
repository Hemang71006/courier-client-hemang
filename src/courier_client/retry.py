
"""
Retry handling for temporary FastShip API failures.
"""

import random
import time

import requests


RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
RETRYABLE_EXCEPTIONS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
)


def _get_retry_delay(response, attempt):
    """Calculate delay using Retry-After or exponential backoff."""

    retry_after = response.headers.get("Retry-After") if response else None

    if retry_after:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            pass

    base_delay = 0.5 * (2 ** attempt)
    jitter = random.uniform(0, base_delay * 0.2)

    return base_delay + jitter


def request_with_retry(session, method, url, timeout, sleep=time.sleep, **kwargs):
    """Retry temporary request failures up to three attempts."""

    method = method.upper()
    max_attempts = 3

    headers = kwargs.get("headers") or {}
    has_idempotency_key = any(
        key.lower() == "idempotency-key"
        for key in headers
    )

    retry_allowed = (
        method in {"GET", "PUT", "DELETE"}
        or (method == "POST" and has_idempotency_key)
    )

    for attempt in range(max_attempts):
        try:
            response = session.request(
                method,
                url,
                timeout=timeout,
                **kwargs,
            )

            if (
                response.status_code not in RETRYABLE_STATUS_CODES
                or not retry_allowed
            ):
                return response

            if attempt == max_attempts - 1:
                return response

            delay = _get_retry_delay(response, attempt)

        except RETRYABLE_EXCEPTIONS:
            if not retry_allowed or attempt == max_attempts - 1:
                raise

            delay = _get_retry_delay(None, attempt)

        sleep(delay)

    raise RuntimeError("Unexpected retry execution state")
