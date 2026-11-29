# Test data management

## 1. Model

Every source exposes **entities** (a sheet, a table, a Redis key space, a file) containing
**records**: flat dictionaries of strings with a unique `key` field.

```python
test_data.get("users", "premium", source="database")
# {'key': 'premium', 'username': 'premium_user', 'password': 'Premium@456',
#  'display_name': 'Premium Customer', 'tier': 'premium'}
```

Values are normalised to `str` (`None` → `""`, Excel `54000.0` → `"54000"`), so steps behave the
same regardless of the source. When a step does not name a source, `data.default_source`
(`excel`) is used; change it with `--data-source` or `DATA_SOURCE`.

## 2. Sources

### Excel - `test_data/excel/test_data.xlsx`

One worksheet per entity, header in row 1, a `key` column.

| Sheet | Used by |
|---|---|
| `users` | login from Excel |
| `invalid_logins` | looping negative login scenario (expected error per row) |
| `checkout_customers` | checkout form data (includes a `${unique_email}` row) |
| `invalid_checkout` | checkout validation: field, invalid value, expected error |
| `search_terms` | search term + expected count + expected product |

Edit the workbook directly in Excel/LibreOffice, or change `scripts/generate_excel_data.py` and run
`python scripts/generate_excel_data.py` to rebuild it. Cells are stored as text so postal codes
and card numbers keep leading zeros.

### Database - `test_data/database/`

`schema.sql` (tables) and `seed.sql` (rows) are plain, portable SQL. The provider uses
SQLAlchemy, so the URL decides the engine:

| Where | `DB_URL` |
|---|---|
| Local default | `sqlite:///test_data/database/test_data.db` (created automatically) |
| CI / Docker | `postgresql+psycopg://qa:qa@localhost:5432/qa_test_data` |

Tables: `users`, `checkout_customers`, `products_catalog` (expected catalogue, used to verify
that the UI shows the right names and prices). Custom read-only queries are possible:

```python
db = test_data.provider("database")
db.query("SELECT * FROM users WHERE tier = :tier", tier="premium")
```

### Redis - `test_data/redis/seed.json`

Seeded into hashes:

```text
qa:users:standard            HASH  username=standard_user password=... tier=standard
qa:users:__keys__            SET   {standard, premium, locked}
qa:contact_messages:general  HASH  name=... email=... subject=... message=... newsletter=true
```

`RedisDataProvider.put(entity, record)` writes new records at run time, e.g. for data created by
another system. Scenarios tagged `@redis` are skipped when Redis is down (failed in CI).

### JSON - `test_data/json/<entity>.json`

A list of records or a `{key: record}` map. Used for `ui_messages` - expected UI texts kept out
of step code so copy changes are a one-line data change.

### CSV - `test_data/csv/<entity>.csv`

Header row + rows. Used for `categories` (expected product count per category).

## 3. Seeding

The database and Redis are seeded **automatically once per run** (`data.auto_seed: true`) by the
`pytest_sessionstart` hook, in the xdist controller before workers start. Seeding is idempotent.
Manual seeding:

```bash
python scripts/seed_test_data.py              # both
python scripts/seed_test_data.py --database   # or --redis
```

## 4. Dynamic values

Records may contain placeholders that are resolved when the record is read:

| Placeholder | Example result |
|---|---|
| `${unique_email}` | `qa.user.20261129153012.4821@example.com` |
| `${timestamp}` | `20261129153012` |
| `${random_digits:5}` | `40917` |
| `${random_string:8}` | `kqzrwmpa` |

Use them for fields that must be unique per run. Implemented in `framework/data/generators.py`.

## 5. Adding a new data source

```python
# framework/data/mongo_provider.py
from pymongo import MongoClient

from framework.data.base import DataProvider, normalise
from framework.data.registry import register_provider


@register_provider("mongo")
class MongoDataProvider(DataProvider):
    def __init__(self, url: str):
        self.db = MongoClient(url).get_default_database()

    @classmethod
    def from_settings(cls, settings):
        return cls(settings.mongo_url)  # add mongo_url to DataSettings + default.yaml

    def get_all(self, entity):
        return [normalise({k: v for k, v in doc.items() if k != "_id"}) for doc in self.db[entity].find()]
```

1. Import the module in `framework/data/__init__.py` so it registers itself.
2. Add its settings to `config/default.yaml` and `DataSettings`.
3. Use it from Gherkin immediately: `When I log in as the "standard" user from "mongo"`.

No step, page or feature code changes.

## 6. Good practices

* Keep **inputs and expected results together** in the same row (see `invalid_checkout`).
* Use meaningful `key`s (`short_postal_code`, not `row7`) - they appear in scenario names.
* Never put real personal data or real card numbers in test data (the card numbers used are
  public test numbers).
* Treat data files as code: change them in pull requests and review them.
