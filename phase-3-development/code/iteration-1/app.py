"""
app.py - The web pages of the Greenway Corner Shop online store
================================================================
ITERATION 1 of 5: the database, categories and the product list.

WHY are we doing this?
    This is the part of the system that customers use. In this first
    iteration it only shows the products, read from the database.
    Flask turns each web address (like / or /?category=3) into a call to
    one of the Python functions below.

WHAT does it do?
    Each function with @app.route above it is one page. It asks database.py
    for the data, then chooses which template (HTML page) to show.

HOW does it do it?
    - The functions here are kept short. The real work is in other files:
        database.py        every SQL query
    - render_template() fills a template with data. {{ product.name }} in
      the template is replaced by the product's name.

HOW to run it:
    python3 setup_database.py     (once, to create shop.db)
    python3 app.py
    Then open http://127.0.0.1:5000 in a browser. Press Ctrl+C to stop.
"""

import sys
from pathlib import Path

from flask import Flask, abort, render_template, request

import database

app = Flask(__name__)


@app.template_filter("pounds")
def pounds(pence):
    """Show pence as pounds: 150 -> "£1.50". In a template: {{ price|pounds }}.

    Iteration 1, test B1: dividing by 100 showed 150 as "1.5". Using // and
    % keeps it as whole numbers and :02d always gives two digits of pence.
    """
    return f"£{pence // 100}.{pence % 100:02d}"


# ===========================================================================
# Iteration 1: products
# ===========================================================================

@app.route("/")
def products():
    """The products page, by category (screen 1). Search and sort come in
    iteration 3."""
    category_id = request.args.get("category", type=int)   # None if missing

    category = None
    if category_id is not None:
        category = database.get_category(category_id)
        if category is None:
            abort(404)

    return render_template("products.html", products=database.get_products(category_id),
                           categories=database.get_categories(), category=category)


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
