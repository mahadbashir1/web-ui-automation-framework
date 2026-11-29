# Writing and running tests

## 1. Anatomy of a test

| Piece | Location | Example |
|---|---|---|
| Feature file | `tests/features/<feature>.feature` | `checkout.feature` |
| Binding module | `tests/test_<feature>.py` | `scenarios("checkout.feature")` |
| Step definitions | `tests/step_defs/<domain>_steps.py` | `checkout_steps.py` |
| Page objects | `framework/pages/` | `CheckoutPage` |
| Test data | `test_data/` | `checkout_customers` sheet / table / Redis hash |

Step modules are registered globally in the root `conftest.py`, so **every step can be used in
every feature**.

## 2. Gherkin conventions

* Write from the user's point of view in business language: *"I proceed to checkout"*, not
  *"I click the button with id checkout-button"*.
* `Given` = state, `When` = action, `Then` = observable outcome. One `When` block per scenario
  where possible.
* Use `Background` for steps every scenario of a feature starts with (e.g. logging in).
* Put test data **in quotes** so steps can be parsed reliably: `the cart contains "Yoga Mat"`.
* Scenario titles must be unique within a feature; include the outline placeholder in the
  title (`... - <case>`) so every generated test has a readable name.

### Tags

| Tag | Meaning |
|---|---|
| `@smoke` / `@regression` | Suite membership (smoke runs on every platform; regression is everything) |
| `@login`, `@search`, `@cart`, `@checkout`, `@contact` | Feature area (set at feature level) |
| `@e2e`, `@negative`, `@security`, `@forms` | Kind of test |
| `@data_driven` | Driven by external data |
| `@excel`, `@database`, `@redis`, `@csv` | Data source used - `@redis`/`@database` are skipped (locally) or failed (CI) when the source is down |
| `@severity_blocker` ... `@severity_trivial` | Allure severity |
| `@story_<name>` | Allure story, e.g. `@story_place_order` → "Place Order" |
| `@wip` | Work in progress - excluded from CI |

All tags must be registered in `pytest.ini` (`--strict-markers` rejects unknown tags).

## 3. Data-driven scenarios

### 3.1 Scenario Outline with inline Examples

```gherkin
Scenario Outline: Login is rejected for invalid input - <case>
  When I log in with username "<username>" and password "<password>"
  Then I should see the login error "<error>"

  Examples: Missing fields
    | case           | username      | password   | error                |
    | empty username |               | Secret@123 | Username is required |

  Examples: Wrong credentials
    | case           | username      | password   | error                        |
    | wrong password | standard_user | wrong-pass | Invalid username or password |
```

Each row becomes its own test. Several `Examples` blocks group rows by meaning.

### 3.2 Tagged Examples - one scenario, several data sources

```gherkin
Scenario Outline: Sign in with the "<user>" user stored in <source>
  When I log in as the "<user>" user from "<source>"
  Then I should be redirected to the products page

  @excel
  Examples: Excel workbook
    | source | user     |
    | excel  | standard |

  @redis
  Examples: Redis key-value store
    | source | user     |
    | redis  | standard |
```

Tags on an `Examples` block apply only to its rows: `pytest -m redis` runs just the Redis rows.

### 3.3 Outline whose rows point into a data file

```gherkin
Scenario Outline: Search terms maintained in Excel - <key>
  When I search using the "<key>" search term from the Excel workbook
  Then the results should match the expectations for that search term

  Examples:
    | key        |
    | exact_name |
    | no_match   |
```

The Excel row holds the term *and* the expected results, so testers can change expectations
without touching Gherkin.

### 3.4 One scenario looping over every row of a sheet

```gherkin
Scenario: Every invalid credential set in the Excel workbook is rejected
  When I attempt to log in with every credential set in the "invalid_logins" sheet
  Then each attempt should show its expected error message
```

Adding a row to the sheet adds a check; each attempt is a separate sub-step in Allure and a
PASS/FAIL table is attached.

### 3.5 Data tables

```gherkin
When I fill in the contact form with:
  | field   | value                  |
  | name    | Ali Hassan             |
  | email   | ali.hassan@example.com |
```

The step receives the table as `datatable: list[list[str]]` (first row = header).

## 4. Writing step definitions

```python
from pytest_bdd import given, parsers, then, when
from playwright.sync_api import expect


@when(parsers.parse('I add "{product}" to the cart'))
def add_product(shop, product):
    shop.products_page.add_to_cart(product)


@then(parsers.parse("the cart badge should show {count:d}"))
def cart_badge_shows(shop, count):
    expect(shop.products_page.header.cart_badge).to_have_text(str(count))
```

Rules:

1. **No selectors in steps.** Add a method or locator to the page object instead.
2. **Reuse before you write.** Search `tests/step_defs/` first - many steps are generic
   (`I am on the {page} page`, `I should see the "{message}" message`).
3. **Use the right parser.** `parsers.parse` for normal text; `parsers.re` when a value may be
   empty (`"(?P<value>[^"]*)"`) or a part is optional (`(?: from "(?P<source>[^"]+)")?`).
4. **Share state through `ctx`**, the per-scenario context: `ctx.customer = ...` in a `When`,
   read it in a `Then`.
5. **Assert with Playwright `expect()` for UI state** (it retries until the timeout) and with
   plain `assert` for computed values (totals, sorting).
6. **Get data from `test_data`**, never hard-code it in Python.

Available fixtures inside steps:

| Fixture | What it is |
|---|---|
| `shop` | `ShopApp` facade - `shop.login_page`, `shop.cart_page`, ... `shop.page` (raw Playwright page) |
| `test_data` | `TestDataManager` - `get()`, `get_all()` from any source |
| `ctx` | `ScenarioContext` - per-scenario key/value store |
| `settings` | Resolved configuration |

## 5. Adding a page object

```python
# framework/pages/wishlist_page.py
from framework.pages.base_page import BasePage


class WishlistPage(BasePage):
    path = "/wishlist"
    root_test_id = "wishlist-page"

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.items = page.get_by_test_id("wishlist-item")

    def item_names(self) -> list[str]:
        return self.texts_of(self.items.get_by_test_id("item-name"))
```

Then expose it in `ShopApp`:

```python
@cached_property
def wishlist_page(self) -> WishlistPage:
    return WishlistPage(self.page, self.base_url)
```

`shop.page_by_name("wishlist")` and the generic `I am on the wishlist page` step now work.

## 6. Running and selecting tests

```bash
pytest                                        # everything
pytest -m smoke                               # by tag
pytest -m "checkout and not redis"            # tag expression
pytest tests/test_cart.py                     # one feature
pytest -k "premium"                           # by name
pytest --browser webkit --device "iPhone 13"  # browser + device
pytest -n auto                                # parallel
pytest --headed --slowmo 500                  # watch it
```

## 7. Debugging a failing scenario

| Technique | How |
|---|---|
| Watch the browser | `pytest -k <name> --headed --slowmo 500` |
| Step through with the Playwright Inspector | `PWDEBUG=1 pytest -k <name>` |
| Replay a failure | Traces of failed tests are kept in `reports/playwright/<test>/trace.zip`: `playwright show-trace <trace.zip>` |
| See every step visually | `pytest --screenshot-policy every_step` then open the Allure report |
| Live logs in the terminal | `pytest -o log_cli=true` |
| Check what a step matched | The Allure step shows the parsed step parameters |
| Find undefined steps | `pytest --generate-missing --feature tests/features` (outline steps with typed placeholders such as `<count>` may be listed even though they bind at run time) |
