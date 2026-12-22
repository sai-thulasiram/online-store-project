"""
merge_sort.py - Sorting products by price or name
=================================================

WHY are we doing this?
    Customers want to see the cheapest item first, or find items A to Z.
    Python has a built-in sort, but writing our own shows how sorting works.

WHAT does it do?
    merge_sort() returns a NEW sorted list. It can sort by any field, upwards
    or downwards. The original list is not changed.

HOW does it do it?
    - Divide: split the list in half, again and again, until each part has one
      item (or none). A list of one item is already sorted.
    - Conquer: merge pairs of sorted lists by repeatedly taking whichever
      front item should come first.
    - The function calls itself on each half. This is RECURSION. The "base
      case" (a list of 0 or 1 items) is what makes it stop.
    - It is O(n log n). Bubble sort is O(n^2), far slower for long lists.

HOW to run it:
    app.py uses this file. To try it on its own: python3 merge_sort.py
"""


def merge_sort(items, field, descending=False):
    """Return a new list of dictionaries sorted by the given field."""
    if len(items) <= 1:                       # base case: nothing to sort
        return items[:]                       # [:] makes a copy
    middle = len(items) // 2
    left = merge_sort(items[:middle], field, descending)
    right = merge_sort(items[middle:], field, descending)
    return merge(left, right, field, descending)


def merge(left, right, field, descending):
    """Join two sorted lists into one sorted list."""
    result = []
    i = 0                                     # position in the left list
    j = 0                                     # position in the right list
    while i < len(left) and j < len(right):
        left_value = sort_value(left[i], field)
        right_value = sort_value(right[j], field)
        if descending:
            right_goes_first = right_value > left_value
        else:
            right_goes_first = right_value < left_value
        # If the values are equal, the LEFT item is taken first, so items
        # with equal values stay in the order they were in.
        if right_goes_first:
            result.append(right[j])
            j += 1
        else:
            result.append(left[i])
            i += 1
    # One list has run out. The rest of the other is already in order.
    return result + left[i:] + right[j:]


def sort_value(item, field):
    """Return the value to compare. Text is compared in lower case."""
    value = item[field]
    # Without this, "apples" would come after "Zebra", because capital
    # letters have lower character codes than small letters.
    return value.lower() if isinstance(value, str) else value


def main():
    products = [
        {"name": "Semi-skimmed milk", "price_pence": 145},
        {"name": "apples", "price_pence": 99},
        {"name": "Free range eggs", "price_pence": 210},
        {"name": "Bananas", "price_pence": 99},
    ]
    for title, field, descending in [
        ("Price, low to high", "price_pence", False),
        ("Price, high to low", "price_pence", True),
        ("Name, A to Z", "name", False),
    ]:
        print(title)
        for product in merge_sort(products, field, descending):
            print(f"  {product['name']:<20}{product['price_pence']:>4}p")


if __name__ == "__main__":
    main()
