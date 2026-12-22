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
    - next_status()         the next step for an order (used by admin pages)

HOW does it do it?
    - Prices are whole pence, so totals are always exact.
    - The rules are constants at the top, not numbers hidden in the code.
    - check_order() collects ALL the problems instead of stopping at the
      first, so the customer can fix everything in one go.

    Changed from the Phase 2 prototype: the delivery districts and fees are
    no longer typed into this file. They are read from the DeliveryZone
    table and passed in as `zones`, a dictionary like {"AG1": 250}. So the
    shop can change its area without anyone editing the code.

HOW to run it:
    app.py uses this file. To try it on its own: python3 checkout_rules.py
"""

from validation import validate_postcode

MINIMUM_DELIVERY_PENCE = 500         # smallest order for delivery: 5 pounds
FREE_DELIVERY_PENCE = 2000           # free delivery from 20 pounds

# The steps an order goes through. Delivery and collection differ at step 3.
STATUS_STEPS = {
    "delivery": ["Received", "Packed", "Out for delivery", "Completed"],
    "collection": ["Received", "Packed", "Ready to collect", "Completed"],
}


def calculate_subtotal(basket):
    """Add up quantity x price for every item in the basket."""
    subtotal = 0
    for item in basket:
        subtotal += item["quantity"] * item["price_pence"]
    return subtotal


def delivery_fee(subtotal, method, district, zones):
    """Return the fee in pence. The district must already be checked."""
    if method == "collection" or subtotal >= FREE_DELIVERY_PENCE:
        return 0
    return zones[district]


def check_order(basket, method, postcode, zones):
    """Return a list of error messages. An empty list means it is accepted."""
    if not basket:
        return ["Your basket is empty"]

    errors = []
    for item in basket:
        if item["stock"] == 0:
            errors.append(f"Sorry, {item['name']} is out of stock")
        elif item["quantity"] > item["stock"]:
            errors.append(f"Only {item['stock']} of {item['name']} in stock")

    if method == "delivery":
        tidy_postcode, error = validate_postcode(postcode)
        if error:
            errors.append(error)
        elif tidy_postcode.split()[0] not in zones:
            errors.append("Sorry, we do not deliver to that postcode")
        if calculate_subtotal(basket) < MINIMUM_DELIVERY_PENCE:
            errors.append("The minimum order for delivery is £5.00")
    return errors


def next_status(current_status, method):
    """Return the status after current_status, or None if it is finished."""
    steps = STATUS_STEPS[method]
    position = steps.index(current_status)
    if position == len(steps) - 1:
        return None                  # already Completed
    return steps[position + 1]


def main():
    zones = {"AG1": 250, "AG2": 250, "AG3": 250}
    eggs = {"name": "Free range eggs", "price_pence": 210, "quantity": 3, "stock": 2}
    milk = {"name": "Semi-skimmed milk", "price_pence": 145, "quantity": 4, "stock": 20}

    print("3 eggs (only 2 in stock), delivered outside the area:")
    for error in check_order([eggs], "delivery", "AG9 1AA", zones):
        print("  -", error)

    subtotal = calculate_subtotal([milk])
    print("\n4 milk, delivered to AG1 2BX:")
    print("  Errors:  ", check_order([milk], "delivery", "AG1 2BX", zones))
    print("  Subtotal:", subtotal, "pence")
    print("  Delivery:", delivery_fee(subtotal, "delivery", "AG1", zones), "pence")

    print("\nAfter 'Packed', a collection order is:", next_status("Packed", "collection"))


if __name__ == "__main__":
    main()
