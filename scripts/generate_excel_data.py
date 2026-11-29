"""(Re)generate test_data/excel/test_data.xlsx.

Testers normally edit the workbook directly in Excel/LibreOffice; this script
exists so the workbook can be rebuilt from code review-friendly Python and
so its structure is documented in one place.

    python scripts/generate_excel_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "test_data" / "excel" / "test_data.xlsx"

SHEETS: dict[str, list[list[str]]] = {
    "users": [
        ["key", "username", "password", "display_name", "tier"],
        ["standard", "standard_user", "Secret@123", "Standard User", "standard"],
        ["premium", "premium_user", "Premium@456", "Premium Customer", "premium"],
        ["locked", "locked_out_user", "Secret@123", "Locked User", "standard"],
    ],
    "invalid_logins": [
        ["key", "username", "password", "expected_error", "description"],
        ["empty_username", "", "Secret@123", "Username is required", "Username left blank"],
        ["empty_password", "standard_user", "", "Password is required", "Password left blank"],
        ["wrong_password", "standard_user", "wrong-pass", "Invalid username or password", "Valid user, wrong password"],
        ["unknown_user", "ghost_user", "Secret@123", "Invalid username or password", "User does not exist"],
        [
            "case_sensitive",
            "Standard_User",
            "Secret@123",
            "Invalid username or password",
            "Usernames are case-sensitive",
        ],
        [
            "sql_injection",
            "' OR '1'='1",
            "' OR '1'='1",
            "Invalid username or password",
            "SQL injection attempt is rejected",
        ],
        [
            "locked_user",
            "locked_out_user",
            "Secret@123",
            "This account has been locked. Please contact support.",
            "Locked account",
        ],
    ],
    "checkout_customers": [
        [
            "key",
            "first_name",
            "last_name",
            "email",
            "address",
            "city",
            "postal_code",
            "country",
            "payment_method",
            "card_number",
        ],
        [
            "card_customer",
            "Ayesha",
            "Khan",
            "ayesha.khan@example.com",
            "12 Mall Road",
            "Lahore",
            "54000",
            "Pakistan",
            "card",
            "4111 1111 1111 1111",
        ],
        [
            "cod_customer",
            "John",
            "Smith",
            "john.smith@example.com",
            "221B Baker Street",
            "London",
            "10001",
            "United Kingdom",
            "cod",
            "",
        ],
        [
            "dynamic_customer",
            "Test",
            "Runner",
            "${unique_email}",
            "1 Automation Ave",
            "Berlin",
            "10115",
            "Germany",
            "card",
            "5500 0000 0000 0004",
        ],
    ],
    "invalid_checkout": [
        ["key", "field", "value", "expected_error"],
        ["missing_first_name", "first_name", "", "First name is required"],
        ["missing_last_name", "last_name", "", "Last name is required"],
        ["invalid_email", "email", "not-an-email", "Enter a valid email address"],
        ["missing_city", "city", "", "City is required"],
        ["short_postal_code", "postal_code", "123", "Postal code must be 5 digits"],
        ["alpha_postal_code", "postal_code", "54A00", "Postal code must be 5 digits"],
        ["short_card_number", "card_number", "4111 1111", "Card number must be 16 digits"],
    ],
    "search_terms": [
        ["key", "term", "expected_count", "expected_product"],
        ["exact_name", "Yoga Mat", "1", "Yoga Mat"],
        ["partial_word", "testing", "2", "The Art of Software Testing"],
        ["case_insensitive", "MUG", "1", "Ceramic Coffee Mug"],
        ["description_match", "water", "3", "Stainless Steel Water Bottle"],
        ["no_match", "xyz-not-a-product", "0", ""],
    ],
}

HEADER_FILL = PatternFill("solid", fgColor="1F6FEB")
HEADER_FONT = Font(bold=True, color="FFFFFF")


def build(output: Path = OUTPUT) -> Path:
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, rows in SHEETS.items():
        sheet = workbook.create_sheet(name)
        for row in rows:
            sheet.append(row)
        for cell in sheet[1]:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center")
        for idx, column in enumerate(zip(*rows, strict=True), start=1):
            width = max(len(str(v)) for v in column) + 3
            sheet.column_dimensions[get_column_letter(idx)].width = min(width, 60)
        sheet.freeze_panes = "A2"
        # Store postal codes / card numbers as text so Excel keeps leading zeros.
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.number_format = "@"
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)
    return output


if __name__ == "__main__":
    path = build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUT)
    print(f"Wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
