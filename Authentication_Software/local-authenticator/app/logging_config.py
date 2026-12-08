"""Redacted structured logging to stderr/file only (never stdout, which belongs to Native Messaging)."""

from la_logging import RedactingFormatter, get_logger

__all__ = ["RedactingFormatter", "get_logger"]
