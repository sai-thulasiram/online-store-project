"""
run_test_plan.py - Run the algorithm tests from the Design test plan
====================================================================

WHY are we doing this?
    The Design section must say what test data will be used and why. Keeping
    the plan in a file means the same tests can be run again after every
    change, so we notice at once if a change breaks something that worked.

WHAT does it do?
    It reads test_plan.csv, runs every test, and compares the expected result
    (written BEFORE running) with the actual result.

HOW does it do it?
    - Each row names the part being tested ("search", "sort", "fee", ...).
    - run_test() calls the matching function and turns the answer into text.
    - If actual == expected the test passes.

HOW to run it:
    python3 run_test_plan.py
"""

import csv
from pathlib import Path

from checkout_rules import check_order, delivery_fee
from merge_sort import merge_sort
from search import search_products
from validation import validate_quantity

TEST_FILE = Path(__file__).resolve().parent / "test_plan.csv"

PRODUCTS = [
    {"name": "Semi-skimmed milk", "price_pence": 145},
    {"name": "Apples", "price_pence": 99},
    {"name": "Bananas", "price_pence": 99},
    {"name": "Milk chocolate bar", "price_pence": 150},
]


def make_item(price_pence=1000, quantity=1, stock=10):
    """Return a basket item. Only the value being tested needs to be given."""
    return {"name": "Free range eggs", "price_pence": price_pence,
            "quantity": quantity, "stock": stock}


def list_names(products):
    return "; ".join(product["name"] for product in products) or "(none)"


def list_errors(errors):
    return "; ".join(errors) or "accepted"


def run_test(function, text):
    """Run one test and return the actual result as text."""
    if function == "search":
        return list_names(search_products(PRODUCTS, text))
    if function == "sort":
        field, direction = text.split()
        return list_names(merge_sort(PRODUCTS, field, direction == "down"))
    if function == "quantity":
        value, error = validate_quantity(text)
        return error or str(value)
    if function == "postcode":
        return list_errors(check_order([make_item()], "delivery", text))
    if function == "minimum":
        return list_errors(check_order([make_item(int(text))], "delivery", "AG1 2BX"))
    if function == "fee":
        return str(delivery_fee(int(text), "delivery", "AG1"))
    if function == "stock":
        quantity, stock = text.split(" of ")
        item = make_item(quantity=int(quantity), stock=int(stock))
        return list_errors(check_order([item], "collection"))
    raise ValueError(f"Unknown function in test plan: {function}")


def main():
    with open(TEST_FILE, newline="", encoding="utf-8-sig") as file:
        tests = list(csv.DictReader(file))

    passed = 0
    for test in tests:
        actual = run_test(test["Function"], test["Input"])
        if actual == test["Expected"]:
            passed += 1
            print(f"[PASS] {test['TestID']:<4} {test['Function']:<9} {test['Input']!r}")
        else:
            print(f"[FAIL] {test['TestID']:<4} {test['Function']:<9} {test['Input']!r}")
            print(f"       expected: {test['Expected']}")
            print(f"       actual:   {actual}")
    print(f"\n{passed} of {len(tests)} tests passed")


if __name__ == "__main__":
    main()
