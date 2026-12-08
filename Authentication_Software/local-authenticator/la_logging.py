"""Redacted structured logging to stderr/file only (never stdout)."""

from __future__ import annotations

import logging
import re
import sys

_REDACT_PATTERNS = [
    (re.compile(r"(private_key|secret|raw_sram|sk_lae|sk_host|bearer)\s*[:=]\s*\S+", re.I), r"\1=[REDACTED]"),
]


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pat, repl in _REDACT_PATTERNS:
            msg = pat.sub(repl, msg)
        return msg


def get_logger(name: str = "btp3.la") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(RedactingFormatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
