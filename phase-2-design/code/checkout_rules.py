"""
checkout_rules.py - The shop's rules for accepting an order
===========================================================

WHY are we doing this?
    The shop has exact rules: where it delivers, what delivery costs, the
    smallest order, and never selling more than is in stock. Keeping them in
    one file, away from the web pages, makes them easy to test and change.

WHAT does it do?
    - calculate_subtotal()  adds up the basket
    - delivery_fee()        works out the fee
    - check_order()         returns a list of every problem with an order

HOW does it do it?
    - Prices are whole pence, so totals are always exact.
    - The rules are constants at the top, not numbers hidden in the code.
    - check_order() collects ALL the problems instead of stopping at the
      first, so the customer can fix everything in one go.

HOW to run it:
    python3 checkout_rules.py        (validation.py must be in the same folder)
"""

from validation import validate_postcode

MINIMUM_DELIVERY_PENCE = 500         # smallest order for delivery: 5 pounds
FREE_DELIVERY_PENCE = 2000           # free delivery from 20 pounds

# District -> fee in pence. In Phase 3 this comes from the DeliveryZone table.
DELIVERY_ZONES = {"AG1": 250, "AG2": 250, "AG3": 250}


def calculate_subtotal(basket):
    """Add up quantity x price for every item in the basket."""
    subtotal = 0
    for item in basket:
        subtotal += item["quantity"] * item["price_pence"]
    return subtotal


def delivery_fee(subtotal, method, district=None):
    """Return the fee in pence. The district must already be checked."""
    if method == "collection" or subtotal >= FREE_DELIVERY_PENCE:
        return 0
    return DELIVERY_ZONES[district]


def check_order(basket, method, postcode=""):
    """Return a list of error messages. An empty list means it is accepted."""
    if not basket:
        return ["Your basket is empty"]

    errors = []
    for item in basket:
        if item["quantity"] > item["stock"]:
            errors.append(f"Only {item['stock']} of {item['name']} in stock")

    if method == "delivery":
        tidy_postcode, error = validate_postcode(postcode)
        if error:
            errors.append(error)
        elif tidy_postcode.split()[0] not in DELIVERY_ZONES:
            errors.append("Sorry, we do not deliver to that postcode")
        if calculate_subtotal(basket) < MINIMUM_DELIVERY_PENCE:
            errors.append("The minimum order for delivery is £5.00")
    return errors


def main():
    eggs = {"name": "Free range eggs", "price_pence": 210, "quantity": 3, "stock": 2}
    milk = {"name": "Semi-skimmed milk", "price_pence": 145, "quantity": 4, "stock": 20}

    print("3 eggs (only 2 in stock), delivered outside the area:")
    for error in check_order([eggs], "delivery", "AG9 1AA"):
        print("  -", error)

    subtotal = calculate_subtotal([milk])
    print("\n4 milk, delivered to AG1 2BX:")
    print("  Errors:  ", check_order([milk], "delivery", "AG1 2BX"))
    print("  Subtotal:", subtotal, "pence")
    print("  Delivery:", delivery_fee(subtotal, "delivery", "AG1"), "pence")


if __name__ == "__main__":
    main()
