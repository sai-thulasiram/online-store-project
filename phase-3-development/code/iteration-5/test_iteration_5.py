"""
test_iteration_5.py - Automatic tests for iteration 5 and every earlier one
===========================================================================

WHY are we doing this?
    Each iteration is tested before the next one starts. Running the tests
    of EARLIER iterations again as well (regression testing) shows at once
    if new code has broken something that used to work.

WHAT does it do?
    Runs tests B1 to B15 from the test plan (report section 2.9.2), plus the
    tests B16 to B20 that were added during development. It prints PASS or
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
    python3 test_iteration_5.py
"""

import re
import tempfile
from pathlib import Path

import database
import setup_database
from app import app

ADMIN_EMAIL = "owner@greenway.test"
ADMIN_PASSWORD = "test-password-1"     # only used in the temporary test database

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
    setup_database.create_database(ADMIN_EMAIL, ADMIN_PASSWORD)


def new_client():
    """A new pretend browser, with its own empty session."""
    return app.test_client()


def page(response):
    return response.get_data(as_text=True)


def product_id(name):
    return database.fetch_one("SELECT ProductID FROM Product WHERE Name = ?", (name,))["ProductID"]


def stock_of(name):
    return database.fetch_one("SELECT Stock FROM Product WHERE Name = ?", (name,))["Stock"]


def count_orders():
    return database.fetch_one("SELECT COUNT(*) AS n FROM CustomerOrder")["n"]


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


def customer(name, email):
    """Register and log in a new customer. Returns their pretend browser."""
    client = new_client()
    register(client, name, email)
    login(client, email)
    return client


def admin():
    client = new_client()
    login(client, ADMIN_EMAIL, ADMIN_PASSWORD)
    return client


def add(client, pid, quantity):
    return client.post(f"/basket/add/{pid}", data={"quantity": str(quantity)},
                       follow_redirects=True)


def subtotal_shown(client):
    """The subtotal on the basket page, e.g. "£4.25" (or "" if none)."""
    match = re.search(r'id="subtotal">(.*?)<', page(client.get("/basket")))
    return match.group(1) if match else ""


def order_with_collection(client):
    """Go through checkout with collection. Returns the final response."""
    client.post("/checkout", data={"method": "collection"})
    return client.post("/checkout/confirm")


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


# ---------------------------------------------------------------------------
# Iteration 4: checkout, my orders
# ---------------------------------------------------------------------------

def iteration_4_tests():
    print("\nIteration 4: checkout and orders")
    fresh_database()
    milk = product_id("Semi-skimmed milk")
    eggs = product_id("Free range eggs")

    # B9 (postcodes): a basket of 4 milk (£5.80) delivered to each postcode.
    client = customer("Ann Lee", "ann@example.com")
    add(client, milk, 4)
    postcode_tests = [
        ("AG1 2BX", None),
        ("ag2 4dt", None),
        ("AG9 1AA", "we do not deliver"),
        ("12345", "Enter a valid UK postcode"),
        ("", "Enter your postcode"),
    ]
    postcodes_ok = True
    for postcode, expected_error in postcode_tests:
        response = client.post("/checkout", data={"method": "delivery",
                                                  "address": "1 Test Road", "postcode": postcode})
        if expected_error is None:
            postcodes_ok = postcodes_ok and response.status_code == 302
        else:
            postcodes_ok = postcodes_ok and expected_error in page(response)
    check("B9a", "Postcodes AG1 2BX, ag2 4dt accepted; AG9 1AA, 12345, blank refused",
          postcodes_ok)

    # B9 (totals): one item whose price is set to each boundary value.
    database.change("""INSERT INTO Product (CategoryID, Name, PackSize, PricePence, Stock)
                       VALUES (1, 'Test item', '1', 100, 50)""")
    client = customer("Ben Ode", "ben@example.com")
    add(client, product_id("Test item"), 1)
    totals_ok = True
    for price, expected in [(499, "minimum order"), (500, "£2.50"), (1999, "£2.50"), (2000, "Free")]:
        database.change("UPDATE Product SET PricePence = ? WHERE Name = 'Test item'", (price,))
        response = client.post("/checkout", data={"method": "delivery", "address": "1 Test Road",
                                                  "postcode": "AG1 2BX"}, follow_redirects=True)
        found = re.search(r'id="fee">(.*?)<', page(response))
        shown = found.group(1) if found else page(response)
        totals_ok = totals_ok and expected in shown
    check("B9b", "Subtotal £4.99 refused; fee £2.50 at £5.00 and £19.99; free at £20.00",
          totals_ok)

    # B10: the last box of eggs is in two customers' baskets.
    database.change("UPDATE Product SET Stock = 1 WHERE ProductID = ?", (eggs,))
    first = customer("Cat One", "cat@example.com")
    second = customer("Dan Two", "dan@example.com")
    for client in (first, second):
        add(client, eggs, 1)
        client.post("/checkout", data={"method": "collection"})
    first_result = first.post("/checkout/confirm")
    second_result = second.post("/checkout/confirm", follow_redirects=True)
    check("B10", "Last item: first order works, second is refused naming the item, stock 0",
          "/orders/" in first_result.headers.get("Location", "")
          and "Free range eggs" in page(second_result) and stock_of("Free range eggs") == 0)

    # B20: the stock check inside place_order(), called directly. The second
    # item has too little stock, so NOTHING must be saved (transaction).
    database.change("UPDATE Product SET Stock = 5 WHERE ProductID = ?", (milk,))
    orders_before = count_orders()
    items = [{"id": milk, "name": "Semi-skimmed milk", "quantity": 2, "price_pence": 145},
             {"id": eggs, "name": "Free range eggs", "quantity": 1, "price_pence": 210}]
    order_id, error = database.place_order(1, items, "collection", None, None, 0)
    check("B20", "place_order() with too little stock saves nothing (milk stays at 5)",
          order_id is None and "Free range eggs" in error and count_orders() == orders_before
          and stock_of("Semi-skimmed milk") == 5)

    # B11: order 2 of a product with stock 12.
    database.change("UPDATE Product SET Stock = 12 WHERE ProductID = ?", (milk,))
    client = customer("Eve Four", "eve@example.com")
    orders_before = count_orders()
    add(client, milk, 2)
    order_with_collection(client)
    check("B11", "One new order is saved and stock falls from 12 to 10",
          count_orders() == orders_before + 1 and stock_of("Semi-skimmed milk") == 10)

    # B12: customer B types the address of customer A's order.
    a_order = database.fetch_one("SELECT MAX(OrderID) AS id FROM CustomerOrder")["id"]
    other = customer("Fay Five", "fay@example.com")
    own = client.get(f"/orders/{a_order}")
    check("B12", "Another customer's order shows Not found; the owner can see it",
          other.get(f"/orders/{a_order}").status_code == 404 and own.status_code == 200)

    # B18: fill the basket first, then log in at checkout.
    client = new_client()
    register(client, "Gus Six", "gus@example.com")
    add(client, milk, 1)
    response = client.get("/checkout", follow_redirects=True)
    response = client.post("/login?next=checkout", data={"email": "gus@example.com",
                                                         "password": "password123"},
                           follow_redirects=True)
    check("B18", "Basket is kept after logging in at checkout (added in iteration 4)",
          "Checkout" in page(response) and "Basket (1)" in page(response))


# ---------------------------------------------------------------------------
# Iteration 5: admin pages
# ---------------------------------------------------------------------------

ADMIN_ADDRESSES = ["/admin/orders", "/admin/orders?show=completed", "/admin/products",
                   "/admin/products/new", "/admin/products/1", "/admin/products/1/remove",
                   "/admin/sales"]


def iteration_5_tests():
    print("\nIteration 5: admin pages")
    fresh_database()

    # B13: every admin address, logged out and as a customer.
    protected = True
    for client in (new_client(), customer("Hal Seven", "hal@example.com")):
        for address in ADMIN_ADDRESSES:
            response = client.get(address)
            if response.status_code != 302 or "/login" not in response.headers["Location"]:
                protected = False
        for address in ["/admin/orders/1/next", "/admin/products/1/stock",
                        "/admin/products/1/remove", "/admin/products/1/restore"]:
            response = client.post(address, data={"stock": "0"})
            if response.status_code != 302 or "/login" not in response.headers["Location"]:
                protected = False
    check("B13", "Every admin page sends logged-out users and customers to log in",
          protected and stock_of("Apples") == 30)

    # B14: add, edit, restock and remove a product.
    staff = admin()
    shop = new_client()
    dairy = database.fetch_one("SELECT CategoryID FROM Category WHERE Name = 'Dairy and eggs'")["CategoryID"]
    form = {"name": "Oat milk", "category_id": str(dairy), "pack_size": "1 litre",
            "description": "", "price": "1.80", "stock": "5"}
    staff.post("/admin/products/new", data=form)
    oat = product_id("Oat milk")
    added = "£1.80" in card(page(shop.get("/")), oat)
    staff.post(f"/admin/products/{oat}", data=dict(form, price="1.95"))
    edited = "£1.95" in card(page(shop.get("/")), oat)
    staff.post(f"/admin/products/{oat}/stock", data={"stock": "0"})
    restocked = "Out of stock" in card(page(shop.get("/")), oat)
    staff.post(f"/admin/products/{oat}/remove")
    removed = card(page(shop.get("/")), oat) == ""
    staff.post(f"/admin/products/{oat}/restore")
    restored = card(page(shop.get("/")), oat) != ""
    check("B14", "Add, edit, stock change, remove and put back all show on the shop page",
          added and edited and restocked and removed and restored,
          f"added={added} edited={edited} stock={restocked} removed={removed} back={restored}")

    # B15: the owner moves an order on; the customer sees it.
    client = customer("Ivy Eight", "ivy@example.com")
    add(client, product_id("Bananas"), 1)
    order_with_collection(client)
    order = database.fetch_one("SELECT MAX(OrderID) AS id FROM CustomerOrder")["id"]
    listed = f"Order {order}" in page(staff.get("/admin/orders"))
    staff.post(f"/admin/orders/{order}/next")
    check("B15", "The owner sees the order, marks it Packed, and the customer sees Packed",
          listed and "Packed" in page(client.get(f"/orders/{order}")))

    # B19: a price typed with one digit of pence.
    staff.post("/admin/products/new", data=dict(form, name="Rice milk", price="1.5"))
    saved = database.fetch_one("SELECT PricePence FROM Product WHERE Name = 'Rice milk'")
    check("B19", "Price 1.5 is saved as 150p, not 105p (added in iteration 5)",
          saved is not None and saved["PricePence"] == 150,
          f"saved as {saved}")


ALL_TESTS = [iteration_1_tests, iteration_2_tests, iteration_3_tests,
             iteration_4_tests, iteration_5_tests]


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
