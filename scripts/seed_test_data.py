"""Seed the test-data database and/or Redis.

    python scripts/seed_test_data.py              # both
    python scripts/seed_test_data.py --database   # only the database
    python scripts/seed_test_data.py --redis --env ci

Connection details come from the normal configuration (config/*.yaml, DB_URL, REDIS_URL).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from framework.config import load_settings
from framework.data.seeding import seed_database, seed_redis
from framework.utils.logger import configure_logging


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", default=None, help="configuration environment (default: $TEST_ENV or local)")
    parser.add_argument("--database", action="store_true", help="seed the relational database")
    parser.add_argument("--redis", action="store_true", help="seed Redis")
    args = parser.parse_args()
    both = not (args.database or args.redis)

    settings = load_settings(args.env)
    configure_logging("INFO")
    if args.database or both:
        print(f"Database: {seed_database(settings.data)} statements executed")
    if args.redis or both:
        print(f"Redis: {seed_redis(settings.data)} records loaded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
