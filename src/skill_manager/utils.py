"""Small shared helpers."""
from __future__ import annotations

import re
from datetime import datetime, timezone


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def is_git_url(value: str) -> bool:
    if not value:
        return False
    if re.match(r"^(https?://|git@|ssh://|git://|file://)", value.strip()):
        return True
    return value.strip().endswith(".git")


def envelope_ok(data, warnings: list | None = None) -> dict:
    return {"status": "ok", "data": data, "warnings": warnings or [], "error_code": None}


def envelope_error(code: str, message: str, details=None) -> dict:
    return {
        "status": "error",
        "data": {"message": message, **({"details": details} if details is not None else {})},
        "warnings": [],
        "error_code": code,
    }
