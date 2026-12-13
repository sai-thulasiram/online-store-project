"""
03_sqlite_basics.py - First steps with an SQL database
=======================================================

WHY are we doing this?
    The project must store data permanently (products, customers, orders),
    and the marking checklist expects a database used with SQL. Before the
    Analysis says "the solution will use an SQLite database", we should know
    what that involves. This script practises the four basic SQL operations
    that every later phase will use:
        CREATE (make a table), INSERT (add rows), SELECT (read rows),
        UPDATE (change rows)

WHAT does it do?
    1. Creates a practice database file called practice.db
    2. Creates a Product table
    3. Inserts some sample products
    4. Reads them back, sorted by price
    5. Searches for products containing a word
    6. Updates the stock of one product
    7. Shows why "parameterised queries" are used instead of joining strings

HOW does it do it?
    - Python's sqlite3 module opens (or creates) the database file.
    - We send SQL commands as text with cursor.execute().
    - Values from users are NEVER glued into the SQL text. Instead we write
      a ? placeholder and pass the values separately. sqlite3 then inserts
      them safely. This prevents an attack called SQL injection.

HOW to run it:
    python3 03_sqlite_basics.py      (Mac)
    python 03_sqlite_basics.py       (Windows)
    Then open practice.db in "DB Browser for SQLite" to see the table.
"""

import os
import sqlite3

# Build the database path next to this script, so it works no matter which
# folder the terminal is in.
DATABASE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "practice.db")


def create_fresh_database():
    """Delete any old practice database and create an empty Product table."""
    # Starting fresh each time means the output is the same on every run.
    if os.path.exists(DATABASE_FILE):
        os.remove(DATABASE_FILE)

    connection = sqlite3.connect(DATABASE_FILE)

    # Each column has a name, a data type and optional rules (constraints):
    #   PRIMARY KEY AUTOINCREMENT  - a unique ID number given automatically
    #   NOT NULL                   - this field must have a value
    #   CHECK (...)                - the value must pass this test
    # These rules are a form of validation done by the database itself.
    connection.execute("""
        CREATE TABLE Product (
            ProductID   INTEGER PRIMARY KEY AUTOINCREMENT,
            Name        TEXT    NOT NULL,
            PricePence  INTEGER NOT NULL CHECK (PricePence > 0),
            Stock       INTEGER NOT NULL CHECK (Stock >= 0)
        )
    """)
    connection.commit()   # commit() saves the change to the file
    return connection


def add_sample_products(connection):
    """Insert a few products using a parameterised query."""
    products = [
        ("Semi-skimmed milk 2 pints", 145, 20),
        ("Wholemeal bread 800g", 135, 12),
        ("Free range eggs x6", 210, 8),
        ("Bananas x5", 99, 30),
        ("Nature's Best porridge oats 1kg", 180, 5),
    ]
    # executemany runs the same INSERT once for each tuple in the list.
    # Each ? is replaced, in order, by a value from the tuple.
    connection.executemany(
        "INSERT INTO Product (Name, PricePence, Stock) VALUES (?, ?, ?)",
        products,
    )
    connection.commit()
    print(f"Inserted {len(products)} products.\n")


def show_all_products(connection):
    """Read every product, cheapest first, and print them as a table."""
    # ORDER BY sorts the results. Later, the project will also include a
    # sort algorithm written by hand, because that shows more skill than
    # using the database's built-in sort.
    rows = connection.execute(
        "SELECT ProductID, Name, PricePence, Stock FROM Product ORDER BY PricePence"
    ).fetchall()   # fetchall() returns a list of tuples, one per row

    print(f"{'ID':<4}{'Name':<34}{'Price':>8}{'Stock':>7}")
    for product_id, name, price_pence, stock in rows:
        price = f"£{price_pence // 100}.{price_pence % 100:02d}"
        print(f"{product_id:<4}{name:<34}{price:>8}{stock:>7}")
    print()


def search_products(connection, search_word):
    """Find products whose name contains search_word (any case)."""
    # LIKE with % means "any characters". So '%egg%' matches 'Free range eggs'.
    # The % signs are added in Python and the whole pattern is passed as a
    # parameter, so the user's text is still never part of the SQL itself.
    pattern = f"%{search_word}%"
    rows = connection.execute(
        "SELECT Name FROM Product WHERE Name LIKE ?", (pattern,)
    ).fetchall()
    # Note: (pattern,) with a comma is a tuple holding one item.
    # Without the comma it would just be a string in brackets.

    names = [row[0] for row in rows]
    print(f"Search for '{search_word}': {names if names else 'no matches'}")


def update_stock(connection, product_id, new_stock):
    """Change the stock level for one product."""
    cursor = connection.execute(
        "UPDATE Product SET Stock = ? WHERE ProductID = ?", (new_stock, product_id)
    )
    connection.commit()
    # rowcount tells us how many rows were changed (0 means the ID was wrong).
    print(f"Updated stock for product {product_id}: {cursor.rowcount} row changed.\n")


def why_parameters_matter(connection):
    """Show what goes wrong when SQL is built by joining strings."""
    print("Why parameterised queries matter")
    print("--------------------------------")
    user_input = "Nature's"   # contains an apostrophe, a normal thing to type

    # WRONG: gluing the user's text into the SQL.
    # The apostrophe in Nature's ends the SQL string early, so the command
    # breaks. A deliberately crafted input could do far worse, e.g. read
    # or delete other data. This is SQL injection.
    unsafe_sql = f"SELECT Name FROM Product WHERE Name LIKE '%{user_input}%'"
    print("Unsafe SQL:", unsafe_sql)
    try:
        connection.execute(unsafe_sql)
    except sqlite3.OperationalError as error:
        print("  -> Error:", error)

    # RIGHT: the same search with a ? placeholder works perfectly.
    print("Safe version:")
    search_products(connection, user_input)


def main():
    connection = create_fresh_database()
    try:
        add_sample_products(connection)
        show_all_products(connection)

        search_products(connection, "egg")
        search_products(connection, "BREAD")    # LIKE ignores case for A-Z
        search_products(connection, "cheese")   # no matches: an empty result
        print()

        update_stock(connection, 3, 0)          # eggs have sold out
        show_all_products(connection)

        why_parameters_matter(connection)
    finally:
        # finally runs even if an error happened above, so the database
        # file is always closed properly.
        connection.close()

    print(f"\nDatabase saved to: {DATABASE_FILE}")
    print("Open it in DB Browser for SQLite and look at the Product table.")


if __name__ == "__main__":
    main()
