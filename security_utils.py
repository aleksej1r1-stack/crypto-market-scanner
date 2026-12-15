"""Redact API credentials and token-like values from diagnostic messages."""
from __future__ import annotations

import os
import re

SECRET_ENV_NAMES = (
    "CMC_API_KEY",
    "HELIUS_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "GH_TOKEN",
    "GITHUB_TOKEN",
)


def redact_secrets(value, *, limit=240):
    text = str(value)
    for name in SECRET_ENV_NAMES:
        secret = os.environ.get(name, "")
        if secret:
            text = text.replace(secret, "[REDACTED]")
    text = re.sub(
        r"(?i)(api[_-]?key|token|secret)(\s*[:=]\s*|%3D)([^&\s,;\"']+)",
        r"\1\2[REDACTED]",
        text,
    )
    text = re.sub(
        r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._~+/=-]+",
        r"\1[REDACTED]",
        text,
    )
    return text[:limit]
