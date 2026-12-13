"""
Purpose: Configure safe and readable logging for the courier client.
Milestone: M09 - Command Line Tool and Logging
"""

import logging
import sys

# All package loggers use this name and propagate to this package logger.
LOGGER_NAME = "courier_client"

# Keep the log format short and readable in a terminal.
_LOG_FORMAT = "%(levelname)s %(message)s"

# A marker stored on our handler prevents duplicate handlers.
_HANDLER_MARKER = "_courier_client_handler"


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure the package logger once and return it."""

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)

    # Reuse the existing package handler when logging is configured again.
    has_handler = any(
        getattr(handler, _HANDLER_MARKER, False) for handler in logger.handlers
    )

    if not has_handler:
        # Send logs to stderr so normal command output stays on stdout.
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        setattr(handler, _HANDLER_MARKER, True)
        logger.addHandler(handler)

    # Do not configure or forward to the root logger.
    logger.propagate = False

    return logger
