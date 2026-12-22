"""
app.py - The web pages of the Greenway Corner Shop online store
================================================================

WHY are we doing this?
    This is the part of the system that customers and Mr Mehta actually use.
    Flask turns each web address (like /basket) into a call to one of the
    Python functions below.

WHAT does it do?
    Each function with @app.route above it is one page or one button press.
    It reads what the user typed, asks the other files to check it and to
    read or save data, then chooses which template (HTML page) to show.

HOW does it do it?
    - The functions here are kept short. The real work is in other files:
        database.py        every SQL query
        validation.py      checks on what users type
        search.py          finding products by name
        merge_sort.py      sorting products
        checkout_rules.py  delivery area, fees, minimum order, stock
    - The SESSION is a small cookie that the browser sends back with every
      request. Flask signs it, so the user cannot change it. It remembers:
        session["user_id"]   who is logged in
        session["basket"]    {product ID as text: quantity}
    - After a form is saved, the function REDIRECTS to another page. This
      stops the form being sent twice if the user presses refresh.
    - flash() stores a one-off message ("Added to basket") that is shown at
      the top of the next page.

HOW to run it:
    python3 setup_database.py     (once, to create shop.db)
    python3 app.py
    Then open http://127.0.0.1:5000 in a browser. Press Ctrl+C to stop.
"""

import secrets
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import database
from checkout_rules import (FREE_DELIVERY_PENCE, MINIMUM_DELIVERY_PENCE,
                            calculate_subtotal, check_order, delivery_fee, next_status)
from merge_sort import merge_sort
from search import search_products
from validation import (MAX_QUANTITY, validate_email, validate_password, validate_phone,
                        validate_postcode, validate_price, validate_quantity,
                        validate_required, validate_stock)

app = Flask(__name__)

# The secret key is used to sign the session cookie. A new random key is made
# each time the program starts, so it is never written in the code where
# someone could read it. Side effect: everyone is logged out and baskets are
# emptied when the program restarts (a limitation, see the evaluation).
app.secret_key = secrets.token_hex(32)

# The browser only sends the cookie with form posts that come from this site.
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Sort choices on the products page: value in the address -> (field, descending)
SORT_OPTIONS = {
    "name": ("name", False),
    "price_low": ("price_pence", False),
    "price_high": ("price_pence", True),
}


# ===========================================================================
# Helper functions used by many pages
# ===========================================================================

def get_current_user():
    """Return the logged-in user as a dictionary, or None."""
    if "user_id" not in session:
        return None
    return database.get_user_by_id(session["user_id"])


def is_admin():
    """True only for staff. The role is read from the database every time,
    so it is always up to date (design 2.4.5)."""
    user = get_current_user()
    return user is not None and user["role"] == "admin"


def send_to_login():
    """Where admin pages send anyone who is not staff (SC15)."""
    flash("Please log in as staff to see that page", "error")
    return redirect(url_for("login"))


def get_basket():
    """The basket: {product ID: quantity}.

    The keys are TEXT ("5", not 5). The session is saved as JSON, and JSON
    keys are always text. In iteration 3, adding a second product crashed
    (test B7): the basket held "6" (text, back from the session) and 11 (a
    new number), and Flask cannot save a mix of the two. So text keys are
    used everywhere.
    """
    return session.get("basket", {})


def save_basket(basket):
    session["basket"] = basket


def get_basket_items():
    """Turn the basket into a list of products, each with a "quantity".

    Prices and stock are read from the database now, never kept in the
    session, so they are always current. Products the shop has removed are
    taken out of the basket, and their names are returned in `removed`.
    """
    basket = get_basket()
    items = []
    removed = []
    for product_id in list(basket):          # list() because we may delete
        product = database.get_product(int(product_id))
        if product is None or not product["is_active"]:
            if product is not None:
                removed.append(product["name"])
            del basket[product_id]
            continue
        product["quantity"] = basket[product_id]
        items.append(product)
    save_basket(basket)
    return items, removed


def safe_back_address():
    """The page to go back to after "Add to basket".

    Only an address on this site (starting with one /) is allowed, so a trick
    form cannot send the customer to another website.
    """
    address = request.form.get("back", "")
    if address.startswith("/") and not address.startswith("//") and "\\" not in address:
        return address
    return url_for("products")


@app.context_processor
def add_common_values():
    """Values every template needs. Flask runs this before showing any page.

    The header shows the basket count on every page (U3) and who is logged
    in. If the database cannot be read, the page still shows (the error page
    depends on this).
    """
    try:
        user = get_current_user()
    except sqlite3.Error:
        user = None
    return {"basket_count": sum(get_basket().values()), "current_user": user}


@app.template_filter("pounds")
def pounds(pence):
    """Show pence as pounds: 150 -> "£1.50". In a template: {{ price|pounds }}.

    Iteration 1, test B1: dividing by 100 showed 150 as "1.5". Using // and
    % keeps it as whole numbers and :02d always gives two digits of pence.
    """
    return f"£{pence // 100}.{pence % 100:02d}"


@app.template_filter("nice_date")
def nice_date(text):
    """'2026-12-22 14:05:09' -> '22 Dec 2026, 14:05'."""
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y, %H:%M")


# ===========================================================================
# Iteration 1 and 3: products, search, sort
# ===========================================================================

@app.route("/")
def products():
    """The products page, with category, search and sort (screen 1)."""
    category_id = request.args.get("category", type=int)   # None if missing
    search_text = request.args.get("q", "").strip()[:50]
    sort_key = request.args.get("sort", "name")
    if sort_key not in SORT_OPTIONS:
        sort_key = "name"                      # ignore made-up values

    category = None
    if category_id is not None:
        category = database.get_category(category_id)
        if category is None:
            abort(404)

    # Read, then search, then sort: the output of each step is the input
    # of the next (design 2.4.7).
    product_list = database.get_products(category_id)
    product_list = search_products(product_list, search_text)
    field, descending = SORT_OPTIONS[sort_key]
    product_list = merge_sort(product_list, field, descending)

    return render_template("products.html", products=product_list,
                           categories=database.get_categories(), category=category,
                           search_text=search_text, sort_key=sort_key)


# ===========================================================================
# Iteration 3: basket
# ===========================================================================

@app.route("/basket/add/<int:product_id>", methods=["POST"])
def basket_add(product_id):
    product = database.get_product(product_id)
    if product is None or not product["is_active"]:
        abort(404)

    quantity, error = validate_quantity(request.form.get("quantity", ""))
    basket = get_basket()
    key = str(product_id)
    if error is None and product["stock"] == 0:
        error = f"Sorry, {product['name']} is out of stock"
    if error is None and basket.get(key, 0) + quantity > MAX_QUANTITY:
        error = f"You can have at most {MAX_QUANTITY} of one item"

    if error:
        flash(error, "error")
    else:
        basket[key] = basket.get(key, 0) + quantity
        save_basket(basket)
        flash(f"Added {quantity} x {product['name']} to your basket", "success")
    return redirect(safe_back_address())


@app.route("/basket")
def basket():
    """The basket page (screen 3)."""
    items, removed = get_basket_items()
    for name in removed:
        flash(f"{name} is no longer sold, so it has been taken out of your basket", "error")
    return render_template("basket.html", items=items, subtotal=calculate_subtotal(items),
                           minimum=MINIMUM_DELIVERY_PENCE, free_from=FREE_DELIVERY_PENCE)


@app.route("/basket/update/<int:product_id>", methods=["POST"])
def basket_update(product_id):
    basket = get_basket()
    key = str(product_id)
    if key in basket:
        quantity, error = validate_quantity(request.form.get("quantity", ""))
        if error:
            flash(error, "error")            # the basket is not changed (B8)
        else:
            basket[key] = quantity
            save_basket(basket)
            flash("Basket updated", "success")
    return redirect(url_for("basket"))


@app.route("/basket/remove/<int:product_id>", methods=["POST"])
def basket_remove(product_id):
    basket = get_basket()
    if str(product_id) in basket:
        del basket[str(product_id)]
        save_basket(basket)
        flash("Item removed from your basket", "success")
    return redirect(url_for("basket"))


# ===========================================================================
# Iteration 2: register, log in, log out
# ===========================================================================

@app.route("/register", methods=["GET", "POST"])
def register():
    """Register page (screen 2). Shows each error next to its box."""
    form = {}
    errors = {}
    if request.method == "POST":
        form = {
            "full_name": request.form.get("full_name", ""),
            "email": request.form.get("email", ""),
            "phone": request.form.get("phone", ""),
        }
        full_name, error = validate_required(form["full_name"], "your name", 60)
        if error:
            errors["full_name"] = error
        email, error = validate_email(form["email"])
        if error:
            errors["email"] = error
        phone, error = validate_phone(form["phone"])
        if error:
            errors["phone"] = error
        password, error = validate_password(request.form.get("password", ""))
        if error:
            errors["password"] = error

        if not errors:
            if database.add_user(full_name, email, generate_password_hash(password), phone):
                flash("Your account has been created. Please log in.", "success")
                return redirect(url_for("login"))
            errors["email"] = "That email is already registered"

    # The password is never sent back to the page, so it has to be retyped.
    return render_template("register.html", form=form, errors=errors)


@app.route("/login", methods=["GET", "POST"])
def login():
    # After logging in, go back to checkout or orders if that is where the
    # customer was going. Only these names are allowed (see safe_back_address).
    next_page = request.args.get("next", "")
    if next_page not in ("checkout", "orders"):
        next_page = "products"

    email = ""
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = database.get_user_by_email(email)
        if user is not None and check_password_hash(user["password_hash"], password):
            # Clear anything left from before, but keep the basket. Iteration
            # 4, test B18: clearing the whole session emptied the basket of a
            # customer who logged in at checkout.
            basket = get_basket()
            session.clear()
            session["user_id"] = user["id"]
            session["basket"] = basket
            flash(f"Welcome, {user['full_name']}", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_orders"))
            return redirect(url_for(next_page))
        # Same message whether the email or the password was wrong, so it
        # does not tell anyone which emails are registered.
        error = "Email or password is incorrect"
    return render_template("login.html", email=email, error=error, next_page=next_page)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out", "success")
    return redirect(url_for("products"))


# ===========================================================================
# Iteration 4: checkout and my orders
# ===========================================================================

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    """Delivery or collection, and the address (screen 4)."""
    user = get_current_user()
    if user is None:
        flash("Please log in or register to check out", "error")
        return redirect(url_for("login", next="checkout"))
    items, removed = get_basket_items()
    if not items:
        flash("Your basket is empty", "error")
        return redirect(url_for("basket"))

    # Fill the form with the address used last time, if there is one.
    form = {"method": "delivery", "address": user["address"] or "",
            "postcode": user["postcode"] or ""}
    errors = []
    if request.method == "POST":
        form = {
            "method": request.form.get("method", ""),
            "address": request.form.get("address", ""),
            "postcode": request.form.get("postcode", ""),
        }
        address = None
        postcode = None
        if form["method"] not in ("delivery", "collection"):
            errors.append("Choose delivery or collection")
        else:
            if form["method"] == "delivery":
                address, error = validate_required(form["address"], "your address", 120)
                if error:
                    errors.append(error)
                postcode, _error = validate_postcode(form["postcode"])
            # check_order() adds any stock, postcode and minimum order problems.
            errors += check_order(items, form["method"], form["postcode"],
                                  database.get_delivery_zones())
        if not errors:
            session["checkout"] = {"method": form["method"], "address": address,
                                   "postcode": postcode}
            return redirect(url_for("confirm"))

    return render_template("checkout.html", items=items, subtotal=calculate_subtotal(items),
                           form=form, errors=errors)


@app.route("/checkout/confirm", methods=["GET", "POST"])
def confirm():
    """Show the full total, then place the order (screen 5, U4)."""
    user = get_current_user()
    details = session.get("checkout")
    if user is None or details is None:
        return redirect(url_for("checkout"))
    items, removed = get_basket_items()
    if not items:
        return redirect(url_for("basket"))

    zones = database.get_delivery_zones()
    subtotal = calculate_subtotal(items)
    district = None
    if details["postcode"]:
        district = details["postcode"].split()[0]      # "AG1 2BX" -> "AG1"
    fee = delivery_fee(subtotal, details["method"], district, zones)

    if request.method == "POST":
        # Check the rules again: the basket or the stock may have changed
        # while the customer was reading this page.
        errors = check_order(items, details["method"], details["postcode"] or "", zones)
        if not errors:
            order_id, error = database.place_order(user["id"], items, details["method"],
                                                   details["address"], details["postcode"], fee)
            if error:
                errors.append(error)
        if errors:
            for error in errors:
                flash(error, "error")
            return redirect(url_for("basket"))

        if details["method"] == "delivery":
            database.update_user_address(user["id"], details["address"], details["postcode"])
        save_basket({})
        session.pop("checkout")
        flash(f"Thank you! Your order number is {order_id}.", "success")
        return redirect(url_for("order_detail", order_id=order_id))

    return render_template("confirm.html", items=items, subtotal=subtotal, fee=fee,
                           total=subtotal + fee, details=details)


@app.route("/orders")
def orders():
    """My orders (screen 6): this customer's orders only (SC14)."""
    user = get_current_user()
    if user is None:
        return redirect(url_for("login", next="orders"))
    return render_template("orders.html", orders=database.get_orders_for_user(user["id"]))


@app.route("/orders/<int:order_id>")
def order_detail(order_id):
    user = get_current_user()
    if user is None:
        return redirect(url_for("login", next="orders"))
    order = database.get_order(order_id, user["id"])
    if order is None:
        abort(404)               # also when the order belongs to someone else
    items = database.get_order_items(order_id)
    return render_template("order_detail.html", order=order, items=items,
                           subtotal=calculate_subtotal(items))


# ===========================================================================
# Iteration 5: admin pages. Every one starts with the is_admin() check.
# ===========================================================================

@app.route("/admin/orders")
def admin_orders():
    """Orders still to do, oldest first; completed ones behind a link (screen 7)."""
    if not is_admin():
        return send_to_login()
    show_completed = request.args.get("show") == "completed"
    order_list = database.get_admin_orders(show_completed)
    for order in order_list:
        # Not called "items": in a template, order.items would find the
        # dictionary's own items() method instead (iteration 5, test B15).
        order["item_list"] = database.get_order_items(order["id"])
        order["subtotal_pence"] = calculate_subtotal(order["item_list"])
        order["next_status"] = next_status(order["status"], order["method"])
    return render_template("admin_orders.html", orders=order_list,
                           show_completed=show_completed)


@app.route("/admin/orders/<int:order_id>/next", methods=["POST"])
def admin_next_status(order_id):
    """The one big button that moves an order to its next status."""
    if not is_admin():
        return send_to_login()
    order = database.get_order(order_id)
    if order is None:
        abort(404)
    new_status = next_status(order["status"], order["method"])
    if new_status and database.set_order_status(order_id, order["status"], new_status):
        flash(f"Order {order_id} is now: {new_status}", "success")
    return redirect(url_for("admin_orders"))


@app.route("/admin/products")
def admin_products():
    if not is_admin():
        return send_to_login()
    return render_template("admin_products.html", products=database.get_all_products())


def read_product_form(categories):
    """Check every box on the product form. Returns (values, errors)."""
    form = request.form
    values = {}
    errors = {}
    values["name"], error = validate_required(form.get("name", ""), "the product name", 60)
    if error:
        errors["name"] = error
    values["pack_size"], error = validate_required(form.get("pack_size", ""), "the pack size", 30)
    if error:
        errors["pack_size"] = error
    values["description"] = form.get("description", "").strip()[:200]   # optional
    values["price_pence"], error = validate_price(form.get("price", ""))
    if error:
        errors["price"] = error
    values["stock"], error = validate_stock(form.get("stock", ""))
    if error:
        errors["stock"] = error
    # The category must be one of the real ones in the list.
    values["category_id"] = form.get("category_id", type=int)
    if values["category_id"] not in [category["id"] for category in categories]:
        errors["category_id"] = "Choose a category"
    return values, errors


@app.route("/admin/products/new", methods=["GET", "POST"])
@app.route("/admin/products/<int:product_id>", methods=["GET", "POST"])
def admin_product_form(product_id=None):
    """Add a product (no product_id) or edit one (screen 8)."""
    if not is_admin():
        return send_to_login()
    categories = database.get_categories()
    product = None
    if product_id is not None:
        product = database.get_product(product_id)
        if product is None:
            abort(404)

    errors = {}
    if request.method == "POST":
        values, errors = read_product_form(categories)
        if not errors:
            if product is None:
                database.add_product(values)
                flash(f"{values['name']} has been added", "success")
            else:
                database.update_product(product_id, values)
                flash(f"{values['name']} has been saved", "success")
            return redirect(url_for("admin_products"))
        form = request.form                       # show what was typed
    elif product is None:
        form = {"name": "", "pack_size": "", "description": "", "price": "", "stock": "0",
                "category_id": ""}
    else:
        form = {"name": product["name"], "pack_size": product["pack_size"],
                "description": product["description"], "price": pounds(product["price_pence"])[1:],
                "stock": product["stock"], "category_id": product["category_id"]}
    return render_template("admin_product_form.html", product=product, form=form,
                           errors=errors, categories=categories)


@app.route("/admin/products/<int:product_id>/stock", methods=["POST"])
def admin_set_stock(product_id):
    """Quick stock change from the product list (added after review)."""
    if not is_admin():
        return send_to_login()
    product = database.get_product(product_id)
    if product is None:
        abort(404)
    stock, error = validate_stock(request.form.get("stock", ""))
    if error:
        flash(f"{product['name']}: {error}", "error")
    else:
        database.set_stock(product_id, stock)
        flash(f"{product['name']}: stock is now {stock}", "success")
    return redirect(url_for("admin_products"))


@app.route("/admin/products/<int:product_id>/remove", methods=["GET", "POST"])
def admin_remove_product(product_id):
    """Ask "are you sure?" (GET), then hide the product (POST)."""
    if not is_admin():
        return send_to_login()
    product = database.get_product(product_id)
    if product is None:
        abort(404)
    if request.method == "POST":
        database.set_product_active(product_id, 0)
        flash(f"{product['name']} has been removed from the shop. "
              "You can put it back from the product list.", "success")
        return redirect(url_for("admin_products"))
    return render_template("admin_remove.html", product=product)


@app.route("/admin/products/<int:product_id>/restore", methods=["POST"])
def admin_restore_product(product_id):
    if not is_admin():
        return send_to_login()
    product = database.get_product(product_id)
    if product is None:
        abort(404)
    database.set_product_active(product_id, 1)
    flash(f"{product['name']} is back in the shop", "success")
    return redirect(url_for("admin_products"))


@app.route("/admin/sales")
def admin_sales():
    """Sales summary: totals and best sellers (R16)."""
    if not is_admin():
        return send_to_login()
    totals, best_sellers = database.get_sales_summary()
    return render_template("admin_sales.html", totals=totals, best_sellers=best_sellers)


# ===========================================================================
# Error pages (design 2.7)
# ===========================================================================

@app.errorhandler(404)
def page_not_found(error):
    return render_template("error.html", title="Page not found",
                           message="Sorry, we could not find that page."), 404


@app.errorhandler(OverflowError)
def number_too_big(error):
    """An ID too big for SQLite (more than 19 digits), e.g. /orders/999...9.

    Added after final testing: test R6 showed that Flask accepts a number of
    any length, but SQLite cannot store one this big, so the page crashed.
    No product or order can have such an ID, so "not found" is correct.
    One handler here covers every page that takes an ID.
    """
    return page_not_found(error)


@app.errorhandler(500)
def server_error(error):
    # Flask has already written the details to the terminal (the log).
    return render_template("error.html", title="Something went wrong",
                           message="Sorry, something went wrong. Nothing has been saved. "
                                   "Please try again, or phone the shop."), 500


if __name__ == "__main__":
    if not Path(database.DATABASE_FILE).exists():
        sys.exit("shop.db was not found. Run  python3 setup_database.py  first.")
    # debug=True shows errors in the terminal and restarts when a file is saved.
    # It must be switched off if the site is ever put on the internet.
    app.run(debug=True)
