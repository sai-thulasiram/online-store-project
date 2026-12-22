"""
performance_test.py - Is the site fast enough with the real number of products?
===============================================================================

WHY are we doing this?
    Requirement N4 says pages must load within 2 seconds on the shop's
    laptop (test C4). The sample database has only 28 products, but the
    shop sells about 450, so we must test with 450. We also check whether
    choosing merge sort instead of bubble sort really mattered.

WHAT does it do?
    1. Builds a temporary database with 450 products.
    2. Times the products page 20 times (all products, a search and a sort)
       and prints the average and the slowest time.
    3. Sorts lists of 450 and 4,500 prices with merge sort and with bubble
       sort, and compares the times.

HOW does it do it?
    - time.perf_counter() reads a very accurate clock. Time taken =
      clock after - clock before.
    - The page is requested through Flask's test client, so this measures
      the Python, SQL and template work, but not the network. On a real
      phone the page would also take time to travel over the internet.
    - Each test is repeated and averaged, because one timing can be thrown
      off by something else the computer happens to be doing.

HOW to run it:
    python3 performance_test.py
"""

import random
import sys
import tempfile
import time
from pathlib import Path

APP_FOLDER = Path(__file__).resolve().parent.parent.parent / "phase-3-development" / "code" / "iteration-5"
sys.path.insert(0, str(APP_FOLDER))      # use the finished application's code

import database
import setup_database
from app import app
from merge_sort import merge_sort

TARGET_SECONDS = 2.0
REPEATS = 20


def add_products_up_to(total):
    """Add made-up products until the shop has `total` active products."""
    current = database.fetch_one("SELECT COUNT(*) AS n FROM Product")["n"]
    rows = []
    for number in range(current + 1, total + 1):
        rows.append((1 + number % 7, f"Test product {number:03d}", "1 pack",
                     random.randint(30, 1500), random.randint(0, 40)))
    connection = database.get_connection()
    connection.executemany("""INSERT INTO Product (CategoryID, Name, PackSize, PricePence, Stock)
                              VALUES (?, ?, ?, ?, ?)""", rows)
    connection.commit()
    connection.close()


def time_page(client, address):
    """Request a page REPEATS times. Returns (average, slowest) in seconds."""
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        response = client.get(address)
        times.append(time.perf_counter() - start)
        assert response.status_code == 200
    return sum(times) / len(times), max(times)


def bubble_sort(values):
    """Bubble sort, written only to compare with merge sort. O(n squared)."""
    values = values[:]
    for end in range(len(values) - 1, 0, -1):
        for i in range(end):
            if values[i] > values[i + 1]:
                values[i], values[i + 1] = values[i + 1], values[i]
    return values


def main():
    random.seed(1)                       # same "random" products every run
    app.config["TESTING"] = True
    with tempfile.TemporaryDirectory() as folder:
        database.DATABASE_FILE = Path(folder) / "performance.db"
        setup_database.create_database("owner@greenway.test", "performance-test")
        add_products_up_to(450)
        count = database.fetch_one("SELECT COUNT(*) AS n FROM Product")["n"]
        print(f"Products in the test database: {count}\n")

        client = app.test_client()
        print(f"Page timings ({REPEATS} requests each, target under {TARGET_SECONDS} s)")
        for label, address in [("All products", "/"),
                               ("Search 'milk'", "/?q=milk"),
                               ("Sort by price, high to low", "/?sort=price_high"),
                               ("One category", "/?category=3")]:
            average, slowest = time_page(client, address)
            verdict = "PASS" if slowest < TARGET_SECONDS else "FAIL"
            print(f"  [{verdict}] {label:<28} average {average:.3f} s, slowest {slowest:.3f} s")

    print("\nSorting prices: merge sort O(n log n) against bubble sort O(n squared)")
    for size in [450, 4500]:
        prices = [{"price_pence": random.randint(30, 1500)} for _ in range(size)]
        plain = [item["price_pence"] for item in prices]
        start = time.perf_counter()
        merge_sort(prices, "price_pence")
        merge_time = time.perf_counter() - start

        start = time.perf_counter()
        bubble_sort(plain)
        bubble_time = time.perf_counter() - start
        print(f"  {size:>5} items: merge sort {merge_time:.4f} s, bubble sort {bubble_time:.4f} s "
              f"({bubble_time / merge_time:.0f} times slower)")


if __name__ == "__main__":
    main()
