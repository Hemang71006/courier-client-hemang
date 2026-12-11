
import os

import requests
from dotenv import load_dotenv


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
