"""Small, dependency-free helpers shared by pages and steps."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

_MONEY_RE = re.compile(r"-?\$?\s*([\d,]+(?:\.\d+)?)")


def parse_money(text: str) -> Decimal:
    """Convert UI money strings such as ``$1,234.50`` or ``-$4.00`` to Decimal."""
    cleaned = text.strip()
    if cleaned.upper() == "FREE":
        return Decimal("0.00")
    match = _MONEY_RE.search(cleaned)
    if not match:
        raise ValueError(f"Not a money value: {text!r}")
    try:
        value = Decimal(match.group(1).replace(",", ""))
    except InvalidOperation as exc:  # pragma: no cover - regex guarantees digits
        raise ValueError(f"Not a money value: {text!r}") from exc
    return -value if cleaned.startswith("-") else value


def parse_int(text: str) -> int:
    match = re.search(r"\d+", text)
    if not match:
        raise ValueError(f"No integer found in {text!r}")
    return int(match.group())


def to_bool(value: object) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on", "checked"}


def mask(value: str) -> str:
    return "*" * len(value) if value else ""
