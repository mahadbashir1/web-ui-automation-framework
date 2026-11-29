"""QA Shop - a small e-commerce web application used as the System Under Test (SUT).

The application is intentionally self-contained (Flask + Jinja templates + a little
vanilla JavaScript) so that the UI test suite is deterministic, runs offline and
does not depend on the availability of a third-party website.

Features exercised by the automated tests:
    * Login / logout with validation and a locked-out account
    * Product catalogue with search, category filter and sorting
    * Product details page
    * Shopping cart (AJAX add-to-cart, remove items, totals)
    * Checkout form with server-side validation and order confirmation
    * Contact form with validation and a reference number on success

Run it manually with:  python -m demo_app  (defaults to http://127.0.0.1:5000)
"""

from __future__ import annotations

import json
import re
import secrets
import time
from functools import wraps
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

DATA_DIR = Path(__file__).parent / "data"

FREE_SHIPPING_THRESHOLD = 100.00
SHIPPING_FEE = 5.99
PREMIUM_DISCOUNT_RATE = 0.10

SORT_OPTIONS = {
    "name_asc": ("Name (A to Z)", lambda p: p["name"].lower(), False),
    "name_desc": ("Name (Z to A)", lambda p: p["name"].lower(), True),
    "price_asc": ("Price (low to high)", lambda p: p["price"], False),
    "price_desc": ("Price (high to low)", lambda p: p["price"], True),
}

COUNTRIES = ["Pakistan", "United States", "United Kingdom", "Germany", "Canada"]
CONTACT_SUBJECTS = ["General enquiry", "Order support", "Feedback"]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def _load_json(name: str) -> list[dict[str, Any]]:
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def create_app(config: dict[str, Any] | None = None) -> Flask:
    """Application factory used both by ``python -m demo_app`` and the test fixtures."""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secrets.token_hex(16),
        CART_API_DELAY_SECONDS=0.3,  # simulates network latency for the AJAX cart call
    )
    if config:
        app.config.update(config)

    products: list[dict[str, Any]] = _load_json("products.json")
    users = {u["username"]: u for u in _load_json("users.json")}
    product_by_id = {p["id"]: p for p in products}
    categories = sorted({p["category"] for p in products})
    orders: dict[str, dict[str, Any]] = {}
    messages: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------------ helpers
    def current_user() -> dict[str, Any] | None:
        username = session.get("username")
        return users.get(username) if username else None

    def login_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user():
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)

        return wrapper

    def get_cart() -> dict[str, int]:
        return session.setdefault("cart", {})

    def cart_count() -> int:
        return sum(get_cart().values())

    def cart_lines() -> list[dict[str, Any]]:
        lines = []
        for pid, qty in get_cart().items():
            product = product_by_id.get(int(pid))
            if product:
                lines.append({"product": product, "quantity": qty, "line_total": round(product["price"] * qty, 2)})
        return lines

    def cart_totals(user: dict[str, Any] | None) -> dict[str, float]:
        subtotal = round(sum(line["line_total"] for line in cart_lines()), 2)
        discount = round(subtotal * PREMIUM_DISCOUNT_RATE, 2) if user and user["tier"] == "premium" else 0.0
        shipping = 0.0 if subtotal == 0 or subtotal >= FREE_SHIPPING_THRESHOLD else SHIPPING_FEE
        total = round(subtotal - discount + shipping, 2)
        return {"subtotal": subtotal, "discount": discount, "shipping": shipping, "total": total}

    def add_to_cart(product_id: int, quantity: int) -> None:
        if product_id not in product_by_id:
            abort(404)
        cart = get_cart()
        key = str(product_id)
        cart[key] = min(cart.get(key, 0) + quantity, product_by_id[product_id]["stock"])
        session.modified = True

    @app.context_processor
    def inject_globals():
        return {"user": current_user(), "cart_count": cart_count() if current_user() else 0}

    @app.template_filter("money")
    def money(value: float) -> str:
        return f"${value:,.2f}"

    # ------------------------------------------------------------------ routes
    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/")
    def index():
        return redirect(url_for("products_list" if current_user() else "login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        username = ""
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = users.get(username)
            if not username:
                error = "Username is required"
            elif not password:
                error = "Password is required"
            elif not user or user["password"] != password:
                error = "Invalid username or password"
            elif user["status"] == "locked":
                error = "This account has been locked. Please contact support."
            else:
                session.clear()
                session["username"] = username
                target = request.args.get("next") or url_for("products_list")
                if not target.startswith("/"):
                    target = url_for("products_list")
                return redirect(target)
        return render_template("login.html", error=error, username=username)

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login", logged_out=1))

    @app.get("/products")
    @login_required
    def products_list():
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "")
        sort = request.args.get("sort", "name_asc")
        if sort not in SORT_OPTIONS:
            sort = "name_asc"

        result = products
        if query:
            q = query.lower()
            result = [p for p in result if q in p["name"].lower() or q in p["description"].lower()]
        if category:
            result = [p for p in result if p["category"] == category]
        _, key, reverse = SORT_OPTIONS[sort]
        result = sorted(result, key=key, reverse=reverse)

        return render_template(
            "products.html",
            products=result,
            query=query,
            category=category,
            categories=categories,
            sort=sort,
            sort_options={k: v[0] for k, v in SORT_OPTIONS.items()},
        )

    @app.get("/products/<int:product_id>")
    @login_required
    def product_details(product_id: int):
        product = product_by_id.get(product_id) or abort(404)
        return render_template("product.html", product=product)

    @app.post("/api/cart")
    @login_required
    def api_add_to_cart():
        payload = request.get_json(silent=True) or {}
        try:
            product_id = int(payload.get("product_id"))
            quantity = max(1, int(payload.get("quantity", 1)))
        except (TypeError, ValueError):
            return jsonify(error="Invalid payload"), 400
        time.sleep(app.config["CART_API_DELAY_SECONDS"])
        add_to_cart(product_id, quantity)
        return jsonify(cart_count=cart_count(), product=product_by_id[product_id]["name"])

    @app.post("/cart/add")
    @login_required
    def form_add_to_cart():
        try:
            product_id = int(request.form.get("product_id", ""))
            quantity = max(1, int(request.form.get("quantity", "1")))
        except ValueError:
            abort(400)
        add_to_cart(product_id, quantity)
        return redirect(url_for("cart"))

    @app.post("/cart/remove/<int:product_id>")
    @login_required
    def remove_from_cart(product_id: int):
        get_cart().pop(str(product_id), None)
        session.modified = True
        return redirect(url_for("cart"))

    @app.get("/cart")
    @login_required
    def cart():
        user = current_user()
        return render_template("cart.html", lines=cart_lines(), totals=cart_totals(user))

    @app.route("/checkout", methods=["GET", "POST"])
    @login_required
    def checkout():
        user = current_user()
        if not cart_lines():
            return redirect(url_for("cart"))
        form = {
            "first_name": "",
            "last_name": "",
            "email": "",
            "address": "",
            "city": "",
            "postal_code": "",
            "country": "",
            "payment_method": "card",
            "card_number": "",
        }
        errors: dict[str, str] = {}
        if request.method == "POST":
            form.update({k: request.form.get(k, "").strip() for k in form})
            if not form["first_name"]:
                errors["first_name"] = "First name is required"
            if not form["last_name"]:
                errors["last_name"] = "Last name is required"
            if not EMAIL_RE.match(form["email"]):
                errors["email"] = "Enter a valid email address"
            if not form["address"]:
                errors["address"] = "Address is required"
            if not form["city"]:
                errors["city"] = "City is required"
            if not re.fullmatch(r"\d{5}", form["postal_code"]):
                errors["postal_code"] = "Postal code must be 5 digits"
            if form["country"] not in COUNTRIES:
                errors["country"] = "Please select a country"
            if form["payment_method"] not in ("card", "cod"):
                errors["payment_method"] = "Please select a payment method"
            elif form["payment_method"] == "card":
                digits = form["card_number"].replace(" ", "")
                if not re.fullmatch(r"\d{16}", digits):
                    errors["card_number"] = "Card number must be 16 digits"
            if not errors:
                order_id = f"ORD-{secrets.randbelow(900000) + 100000}"
                orders[order_id] = {
                    "id": order_id,
                    "customer": f"{form['first_name']} {form['last_name']}",
                    "email": form["email"],
                    "lines": cart_lines(),
                    "totals": cart_totals(user),
                    "payment_method": form["payment_method"],
                    "username": user["username"],
                }
                session["cart"] = {}
                session.modified = True
                return redirect(url_for("order_complete", order_id=order_id))
        return render_template(
            "checkout.html",
            form=form,
            errors=errors,
            countries=COUNTRIES,
            lines=cart_lines(),
            totals=cart_totals(user),
        ), (422 if errors else 200)

    @app.get("/orders/<order_id>")
    @login_required
    def order_complete(order_id: str):
        order = orders.get(order_id)
        if not order or order["username"] != session.get("username"):
            abort(404)
        return render_template("order_complete.html", order=order)

    @app.route("/contact", methods=["GET", "POST"])
    def contact():
        form = {"name": "", "email": "", "subject": "", "message": "", "newsletter": ""}
        errors: dict[str, str] = {}
        reference = None
        if request.method == "POST":
            form.update({k: request.form.get(k, "").strip() for k in form})
            if len(form["name"]) < 2:
                errors["name"] = "Please enter your name"
            if not EMAIL_RE.match(form["email"]):
                errors["email"] = "Enter a valid email address"
            if form["subject"] not in CONTACT_SUBJECTS:
                errors["subject"] = "Please choose a subject"
            if len(form["message"]) < 20:
                errors["message"] = "Message must be at least 20 characters"
            if not errors:
                reference = f"MSG-{secrets.randbelow(9000) + 1000}"
                messages[reference] = dict(form)
        return render_template(
            "contact.html", form=form, errors=errors, subjects=CONTACT_SUBJECTS, reference=reference
        ), (422 if errors else 200)

    @app.errorhandler(404)
    def not_found(_):
        return render_template("404.html"), 404

    return app
