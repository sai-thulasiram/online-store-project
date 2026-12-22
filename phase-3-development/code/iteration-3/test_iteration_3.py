"""
test_iteration_3.py - Automatic tests for iteration 3 and every earlier one
===========================================================================

WHY are we doing this?
    Each iteration is tested before the next one starts. Running the tests
    of EARLIER iterations again as well (regression testing) shows at once
    if new code has broken something that used to work.

WHAT does it do?
    Runs tests B1 to B8 from the test plan (report section 2.9.2), plus the
    tests B16 and B17 that were added during development. It prints PASS or
    FAIL for each one.

HOW does it do it?
    - A new database is made in a temporary folder for each iteration's
      tests, so the real shop.db is never touched and tests cannot affect
      each other.
    - app.test_client() is a pretend browser. client.get("/basket") asks
      for a page and client.post(...) sends a form, without a real browser
      or server. We then look for the expected text in the page.
    - The expected results were written in the test plan BEFORE the code.

HOW to run it:
    python3 test_iteration_3.py
"""

import re
import tempfile
from pathlib import Path

import database
import setup_database
from app import app

results = []                           # (test ID, description, passed)


# ---------------------------------------------------------------------------
# Helper functions, so each test reads like the test plan
# ---------------------------------------------------------------------------

def check(test_id, description, passed, detail=""):
    """Record and print one result. detail explains a failure."""
    results.append((test_id, description, passed))
    print(f"[{'PASS' if passed else 'FAIL'}] {test_id:<4} {description}")
    if not passed and detail:
        print(f"           {detail}")


def fresh_database():
    """Make a new test database with the sample products."""
    setup_database.create_database()


def new_client():
    """A new pretend browser, with its own empty session."""
    return app.test_client()


def page(response):
    return response.get_data(as_text=True)


def product_id(name):
    return database.fetch_one("SELECT ProductID FROM Product WHERE Name = ?", (name,))["ProductID"]


def stock_of(name):
    return database.fetch_one("SELECT Stock FROM Product WHERE Name = ?", (name,))["Stock"]


def card(html, pid):
    """The part of the products page for one product card."""
    start = html.find(f'id="product-{pid}"')
    if start == -1:
        return ""
    return html[start:html.find("</article>", start)]


def names_on_page(html):
    """Product names on the products page (each card's <h2>)."""
    return re.findall(r'<article class="card"[^>]*>\s*<h2>(.*?)</h2>', html)


def register(client, name, email, password="password123", phone="07700 900123"):
    return client.post("/register", data={"full_name": name, "email": email,
                                          "phone": phone, "password": password},
                       follow_redirects=True)


def login(client, email, password="password123"):
    return client.post("/login", data={"email": email, "password": password},
                       follow_redirects=True)


def add(client, pid, quantity):
    return client.post(f"/basket/add/{pid}", data={"quantity": str(quantity)},
                       follow_redirects=True)


def subtotal_shown(client):
    """The subtotal on the basket page, e.g. "£4.25" (or "" if none)."""
    match = re.search(r'id="subtotal">(.*?)<', page(client.get("/basket")))
    return match.group(1) if match else ""


# ---------------------------------------------------------------------------
# Iteration 1: database, categories, product list
# ---------------------------------------------------------------------------

def iteration_1_tests():
    print("\nIteration 1: categories and products")
    fresh_database()
    client = new_client()

    # B1: each category page shows exactly that category's products.
    all_match = True
    for category in database.get_categories():
        expected = sorted(p["name"] for p in database.get_products(category["id"]))
        shown = sorted(names_on_page(page(client.get(f"/?category={category['id']}"))))
        if shown != expected:
            all_match = False
    price_text = card(page(client.get("/")), product_id("Milk chocolate bar"))
    check("B1", "Each category shows only its products, price shown as £1.50",
          all_match and "£1.50" in price_text)

    # B2: the boundary between "In stock" and "Out of stock".
    apples = product_id("Apples")
    database.change("UPDATE Product SET Stock = 1 WHERE ProductID = ?", (apples,))
    in_stock = "In stock" in card(page(client.get("/")), apples)
    database.change("UPDATE Product SET Stock = 0 WHERE ProductID = ?", (apples,))
    out_of_stock = "Out of stock" in card(page(client.get("/")), apples)
    check("B2", "Stock 1 shows In stock; stock 0 shows Out of stock", in_stock and out_of_stock)


# ---------------------------------------------------------------------------
# Iteration 2: register, log in, log out
# ---------------------------------------------------------------------------

def iteration_2_tests():
    print("\nIteration 2: accounts")
    fresh_database()
    client = new_client()

    first = page(register(client, "Sam Patel", "sam@example.com"))
    second = page(register(client, "Sam Again", "SAM@EXAMPLE.COM"))
    check("B3", "Second registration with the same email (in capitals) is refused",
          "Please log in" in first and "already registered" in second)

    right = page(login(new_client(), "sam@example.com", "password123"))
    wrong = page(login(new_client(), "sam@example.com", "wrong-password"))
    blank = page(login(new_client(), "sam@example.com", ""))
    check("B4", "Only the correct password logs in",
          "Log out" in right and "incorrect" in wrong and "incorrect" in blank
          and "Log out" not in wrong and "Log out" not in blank)

    stored = database.get_user_by_email("sam@example.com")["password_hash"]
    check("B5", "The User table holds a hash, not the password",
          "password123" not in stored and stored.startswith(("scrypt:", "pbkdf2:")),
          f"stored value starts: {stored[:20]}")

    response = login(new_client(), "' OR '1'='1", "' OR '1'='1")
    check("B6", "SQL injection in the login box is refused without an error page",
          response.status_code == 200 and "incorrect" in page(response))

    response = register(new_client(), "Phone Test", "phone@example.com", phone="abc")
    check("B17", "A phone number of letters is refused (added in iteration 2)",
          "using digits" in page(response) and database.get_user_by_email("phone@example.com") is None)


# ---------------------------------------------------------------------------
# Iteration 3: search, sort, basket
# ---------------------------------------------------------------------------

def iteration_3_tests():
    print("\nIteration 3: basket")
    fresh_database()
    milk = product_id("Semi-skimmed milk")        # 145p
    bread = product_id("Wholemeal bread")         # 135p

    client = new_client()
    add(client, milk, 2)
    add(client, bread, 1)
    first = subtotal_shown(client)
    client.post(f"/basket/update/{milk}", data={"quantity": "3"})
    second = subtotal_shown(client)
    client.post(f"/basket/remove/{bread}")
    third = subtotal_shown(client)
    check("B7", "Totals £4.25, then £5.70, then £4.35",
          (first, second, third) == ("£4.25", "£5.70", "£4.35"),
          f"got {first}, {second}, {third}")

    refused = True
    for bad in ["0", "-1", "abc", "1000"]:
        before = subtotal_shown(client)
        response = client.post(f"/basket/update/{milk}", data={"quantity": bad},
                               follow_redirects=True)
        add_response = add(client, bread, bad)
        if (subtotal_shown(client) != before or "Quantity must" not in page(response)
                or "Quantity must" not in page(add_response)):
            refused = False
    check("B8", "Quantities 0, -1, abc and 1000 are refused; basket unchanged", refused)

    client = new_client()
    add(client, milk, 2)
    add(client, milk, 1)
    check("B16", "Adding the same product twice adds up: 2 + 1 = 3 (£4.35)",
          subtotal_shown(client) == "£4.35", f"got {subtotal_shown(client)}")


ALL_TESTS = [iteration_1_tests, iteration_2_tests, iteration_3_tests]


def run_all():
    """Run every test on a temporary database. Returns the results list."""
    results.clear()
    app.config["TESTING"] = True
    real_database = database.DATABASE_FILE
    with tempfile.TemporaryDirectory() as folder:
        database.DATABASE_FILE = Path(folder) / "test.db"
        try:
            for tests in ALL_TESTS:
                tests()
        finally:
            database.DATABASE_FILE = real_database
    return results


def main():
    run_all()
    passed = sum(1 for _id, _description, ok in results if ok)
    print(f"\n{passed} of {len(results)} tests passed")


if __name__ == "__main__":
    main()
