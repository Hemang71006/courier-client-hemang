"""
Purpose: Provide the ``courier`` command line interface.
Milestone: M09 - Command Line Tool and Logging
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import datetime, timezone

from .client import DEFAULT_BASE_URL, FastShipClient
from .errors import CancellationNotAllowed, CourierError, ShipmentNotFound
from .logging_config import configure_logging


def _format_timestamp(value: datetime) -> str:
    """Convert a timestamp to UTC and format it clearly."""

    # Treat timestamps without a timezone as UTC before converting.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _create_client() -> FastShipClient:
    """Create a client using the workbook's default API endpoint."""

    # The client reads the FASTSHIP_TOKEN value from the environment.
    return FastShipClient(base_url=DEFAULT_BASE_URL)


def _build_parser() -> argparse.ArgumentParser:
    """Build the argument parser and its subcommands."""

    parser = argparse.ArgumentParser(
        prog="courier",
        description="Track, cancel, and list FastShip shipments.",
    )

    # Require a subcommand so a bare command is treated as invalid usage.
    subparsers = parser.add_subparsers(dest="command", required=True)

    track_parser = subparsers.add_parser(
        "track",
        help="track a shipment by AWB",
    )
    track_parser.add_argument("awb", help="shipment AWB number")

    cancel_parser = subparsers.add_parser(
        "cancel",
        help="cancel a shipment by AWB",
    )
    cancel_parser.add_argument("awb", help="shipment AWB number")

    list_parser = subparsers.add_parser(
        "list",
        help="list shipments, optionally filtered by status",
    )
    list_parser.add_argument(
        "--status",
        help="optional shipment status filter, for example IN_TRANSIT",
    )

    return parser


def _handle_track(args: argparse.Namespace, client: FastShipClient) -> int:
    """Track one shipment and print its latest event."""

    tracking = client.track(args.awb)

    if not tracking.events:
        print(f"{tracking.awb} {tracking.status} No tracking events available.")
        return 0

    # Use the latest event returned by the API.
    event = tracking.events[-1]

    # Join the note and location while skipping any empty values.
    details = " ".join(part for part in (event.note, event.location) if part)
    timestamp = _format_timestamp(event.ts)

    print(f"{tracking.awb} {tracking.status} {details} ({timestamp})")
    return 0


def _handle_cancel(args: argparse.Namespace, client: FastShipClient) -> int:
    """Cancel one shipment and report the result."""

    try:
        client.cancel(args.awb)
    except ShipmentNotFound:
        print(f"Error: Shipment {args.awb} was not found.", file=sys.stderr)
        return 1
    except CancellationNotAllowed:
        print(
            f"Error: Shipment {args.awb} can no longer be cancelled.",
            file=sys.stderr,
        )
        return 1

    print(f"Shipment {args.awb} cancelled successfully.")
    return 0


def _handle_list(args: argparse.Namespace, client: FastShipClient) -> int:
    """List shipments lazily using the pagination generator."""

    count = 0

    # Iterate the generator directly so shipments are not loaded all at once.
    for shipment in client.iter_shipments(status=args.status):
        print(f"{shipment.awb} {shipment.status} {shipment.eta.isoformat()}")
        count += 1

    if count == 0:
        print("No shipments found.")

    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line interface and return an exit code."""

    configure_logging()

    parser = _build_parser()

    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        # Return argparse's exit code instead of terminating the caller.
        return exc.code if isinstance(exc.code, int) else 2

    try:
        client = _create_client()
    except ValueError as exc:
        # Report configuration problems without showing a traceback.
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    try:
        if args.command == "track":
            return _handle_track(args, client)

        if args.command == "cancel":
            return _handle_cancel(args, client)

        return _handle_list(args, client)
    except CourierError as exc:
        # Courier failures are expected and should not show a traceback.
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
