"""Dynamic test-data placeholders.

Static data files can contain tokens that are resolved at runtime, so one data
row can be re-used without collisions (e.g. unique e-mails per run):

    ${unique_email}      -> qa.user.20261129153012.4821@example.com
    ${timestamp}         -> 20261129153012
    ${random_digits:5}   -> 40917
    ${random_string:8}   -> kqzrwmpa
"""

from __future__ import annotations

import random
import re
import string
from datetime import datetime

_TOKEN_RE = re.compile(r"\$\{(\w+)(?::(\d+))?\}")


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d%H%M%S")


def random_digits(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def random_string(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=length))


def unique_email(prefix: str = "qa.user", domain: str = "example.com") -> str:
    return f"{prefix}.{timestamp()}.{random_digits(4)}@{domain}"


_GENERATORS = {
    "timestamp": lambda _: timestamp(),
    "unique_email": lambda _: unique_email(),
    "random_digits": lambda n: random_digits(int(n or 6)),
    "random_string": lambda n: random_string(int(n or 8)),
}


def resolve(value: str) -> str:
    """Replace every ``${token}`` in ``value``; unknown tokens are left untouched."""

    def _sub(match: re.Match[str]) -> str:
        name, arg = match.group(1), match.group(2)
        generator = _GENERATORS.get(name)
        return generator(arg) if generator else match.group(0)

    return _TOKEN_RE.sub(_sub, value)


def resolve_record(record: dict[str, str]) -> dict[str, str]:
    return {k: resolve(v) if isinstance(v, str) else v for k, v in record.items()}
