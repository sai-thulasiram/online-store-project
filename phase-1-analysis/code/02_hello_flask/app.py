"""
02_hello_flask/app.py - The smallest possible Flask website
============================================================

WHY are we doing this?
    In the Analysis we have to justify the software we plan to use. The best
    way to know Flask is a sensible choice is to try it. This tiny "prototype"
    (sometimes called a spike) proves three things before we commit to it:
        - we can run a web server on our own computer,
        - Python code can send data to a web page,
        - a page can show a list of items, which is what a shop catalogue is.

WHAT does it do?
    It starts a small website with two pages:
        /        the home page, showing a short list of sample products
        /about   a simple page with a sentence about the shop

HOW does it do it?
    - Flask links a web address (a "route") to a Python function.
      When the browser asks for that address, Flask runs the function and
      sends back whatever the function returns.
    - render_template() takes an HTML file from the "templates" folder and
      fills in the gaps (marked with {{ }} and {% %}) with our Python data.
      This keeps Python code and HTML layout in separate files.

HOW to run it:
    1. Open a terminal in this folder (02_hello_flask).
    2. Run:  python3 app.py   (Mac)   or   python app.py   (Windows)
    3. Open a browser at http://127.0.0.1:5000
    4. Press Ctrl+C in the terminal to stop the server.

NOTE: the products below are made-up sample data stored in a Python list.
      In Phase 3 they will come from the database instead.
"""

from flask import Flask, render_template

# Create the web application. __name__ tells Flask where this file is,
# so it can find the "templates" folder next to it.
app = Flask(__name__)

# Sample data: a list of dictionaries. Each dictionary is one product.
# Prices are stored in PENCE as whole numbers (integers), not pounds.
# Why? Decimal numbers like 0.1 cannot be stored exactly by a computer,
# so adding up prices in pounds can give answers like 2.9999999.
# Whole numbers of pence are always exact.
SAMPLE_PRODUCTS = [
    {"name": "Semi-skimmed milk 2 pints", "price_pence": 145},
    {"name": "Wholemeal bread 800g", "price_pence": 135},
    {"name": "Free range eggs x6", "price_pence": 210},
    {"name": "Bananas x5", "price_pence": 99},
]


def pence_to_pounds(pence):
    """Turn a whole number of pence into text like '£1.45'."""
    # // is integer division and % is the remainder (MOD).
    # 145 // 100 = 1 pound, 145 % 100 = 45 pence.
    # :02d pads the pence to two digits, so 5 pence shows as "05".
    return f"£{pence // 100}.{pence % 100:02d}"


# Make the function available inside the HTML templates as well.
app.jinja_env.globals["pence_to_pounds"] = pence_to_pounds


@app.route("/")
def home():
    """Home page: show the list of sample products."""
    # Pass the shop name and the product list into the template.
    # Inside home.html they are used by the names on the left of the = sign.
    return render_template(
        "home.html",
        shop_name="Practice Shop",
        products=SAMPLE_PRODUCTS,
    )


@app.route("/about")
def about():
    """About page: returns plain text without a template, to show the
    simplest thing a route can do."""
    return "This is a practice website built with Flask for Phase 1."


# Only start the server when this file is run directly.
# debug=True restarts the server whenever we save a change and shows
# detailed error messages in the browser. It must be turned OFF if a
# website is ever put on the real internet, because those messages
# reveal how the code works.
if __name__ == "__main__":
    app.run(debug=True)
