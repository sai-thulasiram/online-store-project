"""
final_tests.py - Testing the finished system (after development)
================================================================

WHY are we doing this?
    Development testing checked each iteration as it was built. Now the
    whole finished system is tested again, plus things that only make sense
    at the end: strange input (robustness), security and the database rules.
    The results are the evidence for the Evaluation.

WHAT does it do?
    Part 1  Algorithm tests A1 to A27 (test plan 2.9.1), on the FINAL code.
    Part 2  Development tests B1 to B20, all run again (regression test C1).
    Part 3  Robustness tests R1 to R8: long text, symbols, HTML, SQL, blanks (C5).
    Part 4  Security tests S1 to S6.
    Part 5  Database tests D1 to D7: insert, read, update, and the rules
            that stop bad data (constraints and foreign keys).
    Every result is printed and also saved in test_results.csv, ready to
    copy into the report.

HOW does it do it?
    - The finished application is in phase-3-development/code/iteration-5.
      sys.path tells Python to look in that folder for app.py and the rest.
    - Like the development tests, it uses a temporary database and Flask's
      pretend browser (test_client), so nothing real is changed.
    - For each test: the expected result was written first (in the test
      plan, or in the table below), then compared with what actually happens.

HOW to run it:
    python3 final_tests.py
"""

import csv
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
APP_FOLDER = TRAINING / "phase-3-development" / "code" / "iteration-5"
TEST_PLAN = TRAINING / "phase-2-design" / "code" / "test_plan.csv"
RESULTS_FILE = HERE / "test_results.csv"

# Tell Python to look in the final application's folder, so that the
# imports below find app.py, database.py and the rest. They must come AFTER
# this line, which is why they are not at the very top of the file.
sys.path.insert(0, str(APP_FOLDER))

import database
import setup_database
import test_iteration_5
from app import app
from checkout_rules import check_order, delivery_fee
from merge_sort import merge_sort
from search import search_products
from validation import validate_quantity

ZONES = {"AG1": 250, "AG2": 250, "AG3": 250}
rows = []                                # every result, for the CSV file


def record(test_id, kind, description, data, expected, actual, passed):
    rows.append({"ID": test_id, "Type": kind, "Description": description,
                 "Test data": data, "Expected": expected, "Actual": actual,
                 "Result": "Pass" if passed else "FAIL"})
    print(f"[{'PASS' if passed else 'FAIL'}] {test_id:<4} {description}")
    if not passed:
        print(f"           expected: {expected}\n           actual:   {actual}")


# ---------------------------------------------------------------------------
# Part 1: algorithm tests (unit tests) from the Design test plan
# ---------------------------------------------------------------------------

PRODUCTS = [
    {"name": "Semi-skimmed milk", "price_pence": 145},
    {"name": "Apples", "price_pence": 99},
    {"name": "Bananas", "price_pence": 99},
    {"name": "Milk chocolate bar", "price_pence": 150},
]


def make_item(price_pence=1000, quantity=1, stock=10):
    return {"name": "Free range eggs", "price_pence": price_pence,
            "quantity": quantity, "stock": stock}


def as_text(values):
    return "; ".join(values) or "(none)"


def run_algorithm_test(part, text):
    """Same tests as phase 2's run_test_plan.py, but on the final functions."""
    if part == "search":
        return as_text(p["name"] for p in search_products(PRODUCTS, text))
    if part == "sort":
        field, direction = text.split()
        return as_text(p["name"] for p in merge_sort(PRODUCTS, field, direction == "down"))
    if part == "quantity":
        value, error = validate_quantity(text)
        return error or str(value)
    if part == "postcode":
        errors = check_order([make_item()], "delivery", text, ZONES)
        return as_text(errors).replace("(none)", "accepted")
    if part == "minimum":
        errors = check_order([make_item(int(text))], "delivery", "AG1 2BX", ZONES)
        return as_text(errors).replace("(none)", "accepted")
    if part == "fee":
        return str(delivery_fee(int(text), "delivery", "AG1", ZONES))
    if part == "stock":
        quantity, stock = text.split(" of ")
        errors = check_order([make_item(quantity=int(quantity), stock=int(stock))],
                             "collection", "", ZONES)
        return as_text(errors).replace("(none)", "accepted")
    raise ValueError(part)


def part_1():
    print("\nPart 1: algorithm tests (unit testing)")
    with open(TEST_PLAN, newline="", encoding="utf-8-sig") as file:
        for test in csv.DictReader(file):
            actual = run_algorithm_test(test["Function"], test["Input"])
            record(test["TestID"], "Unit", test["Reason"], test["Input"] or "(blank)",
                   test["Expected"], actual, actual == test["Expected"])


# ---------------------------------------------------------------------------
# Part 2: every development test again (regression testing)
# ---------------------------------------------------------------------------

def part_2():
    print("\nPart 2: development tests B1 to B20 again (regression testing)")
    for test_id, description, passed in test_iteration_5.run_all():
        record(test_id, "System", description, "see test plan 2.9.2",
               "as in test plan", "as expected" if passed else "different", passed)


# ---------------------------------------------------------------------------
# Part 3: robustness (C5)
# ---------------------------------------------------------------------------

LONG_TEXT = "x" * 1000
HTML_TEXT = "<script>alert('hi')</script>"
SQL_TEXT = "'; DROP TABLE Product; --"


def fresh():
    setup_database.create_database(test_iteration_5.ADMIN_EMAIL, test_iteration_5.ADMIN_PASSWORD)


def part_3():
    print("\nPart 3: robustness (strange and extreme input)")
    fresh()
    guest = app.test_client()
    customer = test_iteration_5.customer("Rob Test", "rob@example.com")
    staff = test_iteration_5.admin()

    # R1: 1,000 characters in every box of every form. Nothing may crash.
    forms = [
        (guest, "/register", {"full_name": LONG_TEXT, "email": LONG_TEXT,
                              "phone": LONG_TEXT, "password": LONG_TEXT}),
        (guest, "/login", {"email": LONG_TEXT, "password": LONG_TEXT}),
        (guest, "/?q=" + LONG_TEXT, None),
        (customer, "/basket/add/1", {"quantity": LONG_TEXT}),
        (customer, "/checkout", {"method": "delivery", "address": LONG_TEXT, "postcode": LONG_TEXT}),
        (staff, "/admin/products/new", {"name": LONG_TEXT, "category_id": LONG_TEXT,
                                        "pack_size": LONG_TEXT, "price": LONG_TEXT,
                                        "stock": LONG_TEXT, "description": LONG_TEXT}),
    ]
    codes = []
    for client, address, data in forms:
        response = client.get(address) if data is None else client.post(address, data=data)
        codes.append(response.status_code)
    record("R1", "Robustness", "1,000 characters in every box", "'x' x 1000",
           "a message or a normal page; no crash (no code 500)",
           f"status codes {codes}", 500 not in codes)

    # R2: whitespace only is treated as blank.
    response = guest.post("/register", data={"full_name": "   ", "email": "   ",
                                              "phone": "   ", "password": "        "})
    text = response.get_data(as_text=True)
    record("R2", "Robustness", "Spaces only in the register form", "'   '",
           "Enter your name; Enter your email address; Enter your phone number",
           "messages shown" if "Enter your name" in text and "Enter your email" in text else text[:80],
           "Enter your name" in text and "Enter your email address" in text
           and "Enter your phone number" in text)

    # R3: HTML typed into a name is shown as text, not run.
    guest2 = app.test_client()
    test_iteration_5.register(guest2, HTML_TEXT, "html@example.com")
    # The name is shown in the "Welcome, ..." message after logging in.
    page = test_iteration_5.login(guest2, "html@example.com").get_data(as_text=True)
    record("R3", "Robustness", "HTML in a name is shown as plain text", HTML_TEXT,
           "&lt;script&gt; in the page, never <script>",
           "escaped" if "&lt;script&gt;" in page and "<script>" not in page else "NOT escaped",
           "&lt;script&gt;" in page and "<script>" not in page)

    # R4: SQL in the search box and the login box is just text.
    page = guest.get("/?q=" + SQL_TEXT).get_data(as_text=True)
    still_there = database.fetch_one("SELECT COUNT(*) AS n FROM Product")["n"] > 0
    record("R4", "Robustness", "SQL typed into search", SQL_TEXT,
           "No products found; Product table still there",
           "no products found" if "No products found" in page else "products listed",
           "No products found" in page and still_there)

    # R5: made-up values in the address bar.
    codes = [guest.get(address).status_code for address in
             ["/?category=abc", "/?category=999", "/?sort=hack", "/orders/abc", "/nothing-here"]]
    record("R5", "Robustness", "Made-up addresses and values",
           "?category=abc, ?category=999, ?sort=hack, /orders/abc, /nothing-here",
           "a page or Page not found (200, 404 or a redirect); no crash",
           f"status codes {codes}", 500 not in codes)

    # R6: an ID too big for the database.
    codes = []
    for method, address in [("get", "/orders/" + "9" * 25), ("post", "/basket/add/" + "9" * 25)]:
        try:
            codes.append(getattr(customer, method)(address, data={"quantity": "1"}).status_code)
        except Exception as error:            # a crash: record it instead of stopping
            codes.append(type(error).__name__)
    record("R6", "Robustness", "An ID with 25 digits", "9" * 25,
           "Page not found (404)", f"{codes}", codes == [404, 404])

    # R7: a product removed while it is in a basket.
    test_iteration_5.add(customer, 1, 1)
    database.set_product_active(1, 0)
    page = customer.get("/basket").get_data(as_text=True)
    record("R7", "Robustness", "Product removed by the shop while in a basket", "product 1 hidden",
           "taken out of the basket with a message", "message shown"
           if "no longer sold" in page else "no message", "no longer sold" in page)
    database.set_product_active(1, 1)

    # R8: the database cannot be opened. The error page must be shown.
    app.config["TESTING"] = False          # let Flask use the error page
    app.logger.disabled = True             # don't print the (expected) error in the terminal
    real = database.DATABASE_FILE
    database.DATABASE_FILE = Path(real).parent      # a folder, not a database file
    response = guest.get("/")
    database.DATABASE_FILE = real
    app.logger.disabled = False
    app.config["TESTING"] = True
    text = response.get_data(as_text=True)
    record("R8", "Robustness", "Database cannot be opened", "database path is a folder",
           "'Something went wrong' page (500), no Python error shown",
           f"{response.status_code}, " + ("error page" if "Something went wrong" in text else "other"),
           response.status_code == 500 and "Something went wrong" in text
           and "Traceback" not in text)


# ---------------------------------------------------------------------------
# Part 4: security
# ---------------------------------------------------------------------------

def part_4():
    print("\nPart 4: security")
    fresh()
    customer = test_iteration_5.customer("Sue Secure", "sue@example.com")

    # S1: five wrong passwords never log in.
    client = app.test_client()
    logged_in = False
    for attempt in ["password", "Password123", "password12", "", "sue@example.com"]:
        page = test_iteration_5.login(client, "sue@example.com", attempt).get_data(as_text=True)
        logged_in = logged_in or "Log out" in page
    record("S1", "Security", "Five wrong passwords", "password, Password123, ...",
           "never logged in", "logged in!" if logged_in else "never logged in", not logged_in)

    # S2: the same password gives different hashes for two people (salt).
    test_iteration_5.register(app.test_client(), "Tom Same", "tom@example.com")
    hash_1 = database.get_user_by_email("sue@example.com")["password_hash"]
    hash_2 = database.get_user_by_email("tom@example.com")["password_hash"]
    record("S2", "Security", "Two users with the same password", "password123 twice",
           "two different hashes", "different" if hash_1 != hash_2 else "the same",
           hash_1 != hash_2)

    # S3: a made-up session cookie does not log anyone in.
    forger = app.test_client()
    forger.set_cookie("session", "eyJ1c2VyX2lkIjoxfQ.fake.signature")   # says user_id 1
    response = forger.get("/admin/orders")
    record("S3", "Security", "A forged session cookie claiming to be user 1", "fake cookie",
           "sent to log in (302)", f"{response.status_code} to {response.headers.get('Location')}",
           response.status_code == 302 and "/login" in response.headers.get("Location", ""))

    # S4: after logging out, private pages need logging in again.
    customer.get("/logout")
    response = customer.get("/orders")
    record("S4", "Security", "My orders after logging out", "/orders",
           "sent to log in (302)", f"{response.status_code}",
           response.status_code == 302 and "/login" in response.headers.get("Location", ""))

    # S5: a customer cannot use the admin buttons, even by sending the form.
    customer = test_iteration_5.customer("Sue Again", "sue2@example.com")
    response = customer.post("/admin/products/1/stock", data={"stock": "0"})
    record("S5", "Security", "Customer sends the admin stock form", "stock = 0 for product 1",
           "refused; stock unchanged", f"{response.status_code}, stock {test_iteration_5.stock_of('Apples')}",
           response.status_code == 302 and test_iteration_5.stock_of("Apples") == 30)

    # S6: the password never appears in a page sent back to the browser.
    page = app.test_client().post("/register", data={"full_name": "", "email": "x@example.com",
                                                     "phone": "07700900123",
                                                     "password": "MySecretPass1"}).get_data(as_text=True)
    record("S6", "Security", "Register form with an error", "password MySecretPass1",
           "password not sent back", "not in page" if "MySecretPass1" not in page else "in page",
           "MySecretPass1" not in page)


# ---------------------------------------------------------------------------
# Part 5: database tests
# ---------------------------------------------------------------------------

def refused(sql, parameters=()):
    """Try a change that SHOULD break a rule. Returns the error text, or ''."""
    try:
        database.change(sql, parameters)
        return ""
    except sqlite3.IntegrityError as error:
        return str(error)


def part_5():
    print("\nPart 5: database tests")
    fresh()

    database.add_product({"category_id": 1, "name": "Test loaf", "pack_size": "400 g",
                          "description": "", "price_pence": 99, "stock": 3})
    row = database.fetch_one("SELECT PricePence, Stock FROM Product WHERE Name = 'Test loaf'")
    record("D1", "Database", "INSERT then SELECT a product", "Test loaf, 99p, stock 3",
           "row found with 99 and 3", str(row), row == {"PricePence": 99, "Stock": 3})

    pid = test_iteration_5.product_id("Test loaf")
    database.set_stock(pid, 7)
    record("D2", "Database", "UPDATE a product's stock", "stock 3 -> 7", "7",
           str(test_iteration_5.stock_of("Test loaf")), test_iteration_5.stock_of("Test loaf") == 7)

    error = refused("INSERT INTO Product (CategoryID, Name, PackSize, PricePence) VALUES (999, 'X', '1', 100)")
    record("D3", "Database", "Product in a category that does not exist", "CategoryID 999",
           "FOREIGN KEY constraint failed", error or "accepted", "FOREIGN KEY" in error)

    error = refused("UPDATE Product SET Stock = -1 WHERE ProductID = ?", (pid,))
    record("D4", "Database", "Stock below zero", "-1", "CHECK constraint failed",
           error or "accepted", "CHECK" in error)

    database.add_user("A", "same@example.com", "hash", "07700900123")
    added_again = database.add_user("B", "SAME@example.com", "hash", "07700900123")
    record("D5", "Database", "Same email twice, different case", "same@ / SAME@",
           "second refused", "refused" if not added_again else "accepted", not added_again)

    client = test_iteration_5.customer("Del Test", "del@example.com")
    test_iteration_5.add(client, pid, 1)
    test_iteration_5.order_with_collection(client)
    error = refused("DELETE FROM Product WHERE ProductID = ?", (pid,))
    record("D6", "Database", "DELETE a product that has been ordered", "Test loaf",
           "FOREIGN KEY constraint failed (old orders are protected)", error or "deleted",
           "FOREIGN KEY" in error)

    totals, best = database.get_sales_summary()
    record("D7", "Database", "GROUP BY / SUM sales query after one order", "1 x Test loaf",
           "1 order, goods £0.99, Test loaf top with 1 unit",
           f"{totals['orders']} order, goods {totals['goods_pence']}p, top {best[0]['name']} x{best[0]['units']}",
           totals["orders"] == 1 and totals["goods_pence"] == 99 and best[0]["name"] == "Test loaf")


def main():
    app.config["TESTING"] = True
    with tempfile.TemporaryDirectory() as folder:
        part_1()
        part_2()                             # makes its own temporary database
        database.DATABASE_FILE = Path(folder) / "final_test.db"
        part_3()
        part_4()
        part_5()

    with open(RESULTS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    passed = sum(1 for row in rows if row["Result"] == "Pass")
    print(f"\n{passed} of {len(rows)} tests passed. Results saved in {RESULTS_FILE.name}")


if __name__ == "__main__":
    main()
