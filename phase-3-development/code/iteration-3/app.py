"""
app.py - The web pages of the Greenway Corner Shop online store
================================================================
ITERATION 3 of 5: adds search, sort and the basket to iteration 2.

WHY are we doing this?
    This is the part of the system that customers use.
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
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import database
from merge_sort import merge_sort
from search import search_products
from validation import (MAX_QUANTITY, validate_email, validate_password, validate_phone,
                        validate_quantity, validate_required)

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


def calculate_subtotal(items):
    """Add up quantity x price. (Moved to checkout_rules.py in iteration 4.)"""
    subtotal = 0
    for item in items:
        subtotal += item["quantity"] * item["price_pence"]
    return subtotal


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
                           minimum=500, free_from=2000)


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
    email = ""
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = database.get_user_by_email(email)
        if user is not None and check_password_hash(user["password_hash"], password):
            # Clear anything left from a previous user, then remember who
            # is logged in.
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Welcome, {user['full_name']}", "success")
            return redirect(url_for("products"))
        # Same message whether the email or the password was wrong, so it
        # does not tell anyone which emails are registered.
        error = "Email or password is incorrect"
    return render_template("login.html", email=email, error=error)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out", "success")
    return redirect(url_for("products"))


# ===========================================================================
# Error pages (design 2.7)
# ===========================================================================

@app.errorhandler(404)
def page_not_found(error):
    return render_template("error.html", title="Page not found",
                           message="Sorry, we could not find that page."), 404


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
