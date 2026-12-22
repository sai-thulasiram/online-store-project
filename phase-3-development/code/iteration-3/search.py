"""
search.py - Finding products by name
====================================

WHY are we doing this?
    Customers want to find an item without browsing every category. They may
    type only part of a word, use capitals, or put words in a different order.

WHAT does it do?
    search_products() returns every product whose name contains ALL the words
    typed. binary_search() finds one product by its exact ID. Comparing them
    shows why the right algorithm depends on the job.

HOW does it do it?
    - Linear search: look at every product in turn. It is O(n): twice as many
      products means twice as many checks.
    - Binary search: look at the middle item and throw away half the list each
      time. It is O(log n), so much faster, but it needs a sorted list and an
      EXACT value. "milk" could be anywhere inside a name, so binary search
      cannot be used for a partial match.

HOW to run it:
    app.py uses this file. To try it on its own: python3 search.py
"""


def search_products(products, search_text):
    """Return the products whose names contain every word in search_text."""
    # lower() makes the search ignore case. split() cuts the text into words
    # and ignores extra spaces.
    words = search_text.lower().split()
    matches = []
    for product in products:
        name = product["name"].lower()
        found_all = True
        for word in words:
            if word not in name:
                found_all = False
                break                 # one word is missing: stop checking
        if found_all:
            matches.append(product)
    return matches                    # blank text has no words, so all match


def binary_search(sorted_ids, target):
    """Return (position, number of checks). Position is -1 if not found."""
    low = 0
    high = len(sorted_ids) - 1
    checks = 0
    while low <= high:
        middle = (low + high) // 2
        checks += 1
        if sorted_ids[middle] == target:
            return middle, checks
        if sorted_ids[middle] < target:
            low = middle + 1          # target is in the top half
        else:
            high = middle - 1         # target is in the bottom half
    return -1, checks


def main():
    products = [
        {"name": "Semi-skimmed milk"},
        {"name": "Wholemeal bread"},
        {"name": "Milk chocolate bar"},
        {"name": "Free range eggs"},
    ]
    for text in ["MILK", "mil", "milk semi", "zzz"]:
        names = [product["name"] for product in search_products(products, text)]
        print(f"{text!r:<12} -> {names if names else 'No products found'}")

    ids = list(range(1, 451))         # 450 product IDs, already in order
    position, checks = binary_search(ids, 450)
    print(f"\nFinding ID 450 in 450 products: linear search needs 450 checks, "
          f"binary search needed {checks}")


if __name__ == "__main__":
    main()
