"""
create_database.py - Build the designed database and test its rules
===================================================================

WHY are we doing this?
    A database design can look right on paper and still be wrong. Building it
    early, with a little sample data, shows whether the tables link together
    and whether the database refuses bad data. Mistakes are much cheaper to
    fix now than after the website has been built on top.

WHAT does it do?
    1. Creates design_test.db from the SQL commands in schema.sql.
    2. Adds a few sample rows to every table.
    3. Joins three tables together to print one order as a receipt.
    4. Tries to add five pieces of bad data, and checks each is refused.

HOW does it do it?
    - executescript() runs every command in schema.sql.
    - "PRAGMA foreign_keys = ON" tells SQLite to enforce foreign keys. It is
      OFF by default, so it must be sent every time we connect.
    - Bad data makes SQLite raise an IntegrityError. We catch it, because for
      these tests an error is the result we WANT.

HOW to run it:
    python3 create_database.py       (Mac)
    python create_database.py        (Windows)
"""

import sqlite3
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
SCHEMA_FILE = FOLDER / "schema.sql"
DATABASE_FILE = FOLDER / "design_test.db"


def create_database():
    """Create an empty database from schema.sql and return the connection."""
    DATABASE_FILE.unlink(missing_ok=True)     # start fresh on every run
    connection = sqlite3.connect(DATABASE_FILE)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    return connection


def add_sample_data(connection):
    """Add made-up rows. Parent tables are filled before child tables."""
    connection.execute(
        "INSERT INTO User (FullName, Email, PasswordHash, Phone) VALUES (?, ?, ?, ?)",
        ("Test Customer", "test@example.com", "(hash goes here)", "01632 960001"),
    )
    connection.executemany(
        "INSERT INTO Category (Name) VALUES (?)", [("Fresh",), ("Bakery",)]
    )
    connection.executemany(
        "INSERT INTO Product (CategoryID, Name, PackSize, PricePence, Stock) "
        "VALUES (?, ?, ?, ?, ?)",
        [
            (1, "Semi-skimmed milk", "2 pints", 145, 20),
            (1, "Free range eggs", "6", 210, 8),
            (2, "Wholemeal bread", "800g", 135, 12),
        ],
    )
    connection.executemany(
        "INSERT INTO DeliveryZone (District, FeePence) VALUES (?, ?)",
        [("AG1", 250), ("AG2", 250), ("AG3", 250)],
    )
    connection.execute(
        "INSERT INTO CustomerOrder (UserID, Method, Address, Postcode, DeliveryFeePence) "
        "VALUES (?, ?, ?, ?, ?)",
        (1, "delivery", "1 Example Road", "AG1 2BX", 250),
    )
    connection.executemany(
        "INSERT INTO OrderItem (OrderID, ProductID, Quantity, UnitPricePence) "
        "VALUES (?, ?, ?, ?)",
        [(1, 1, 2, 145), (1, 3, 1, 135)],
    )
    connection.commit()


def print_receipt(connection, order_id):
    """Use JOIN to collect one order's details from three tables."""
    # Each JOIN follows a foreign key to the matching row in another table.
    rows = connection.execute(
        """
        SELECT Product.Name, OrderItem.Quantity, OrderItem.UnitPricePence,
               CustomerOrder.DeliveryFeePence
        FROM CustomerOrder
        JOIN OrderItem ON OrderItem.OrderID = CustomerOrder.OrderID
        JOIN Product   ON Product.ProductID = OrderItem.ProductID
        WHERE CustomerOrder.OrderID = ?
        ORDER BY Product.Name
        """,
        (order_id,),
    ).fetchall()

    print(f"Order {order_id}")
    total = rows[0][3]                        # start with the delivery fee
    for name, quantity, unit_price, _fee in rows:
        line_total = quantity * unit_price
        total += line_total
        print(f"  {quantity} x {name:<20}{line_total:>5}p")
    print(f"  {'Delivery':<24}{rows[0][3]:>5}p")
    print(f"  {'Total':<24}{total:>5}p\n")


def test_bad_data(connection):
    """Try five invalid commands. Return how many were NOT refused."""
    tests = [
        ("Duplicate email, different case",
         "INSERT INTO User (FullName, Email, PasswordHash, Phone) "
         "VALUES ('Copy', 'TEST@example.com', 'x', '01632 960002')"),
        ("Product in a category that does not exist",
         "INSERT INTO Product (CategoryID, Name, PackSize, PricePence) "
         "VALUES (99, 'Mystery item', '1', 100)"),
        ("Stock below zero",
         "UPDATE Product SET Stock = -1 WHERE ProductID = 1"),
        ("Delivery order with no address",
         "INSERT INTO CustomerOrder (UserID, Method) VALUES (1, 'delivery')"),
        ("Deleting a product that has been ordered",
         "DELETE FROM Product WHERE ProductID = 1"),
    ]
    print("Bad data tests (every one should be refused)")
    failures = 0
    for description, sql in tests:
        try:
            connection.execute(sql)
            print(f"  [FAIL] {description}: the database allowed it")
            failures += 1
        except sqlite3.IntegrityError as error:
            print(f"  [PASS] {description}\n         {error}")
        connection.rollback()                 # undo anything that got through
    return failures


def main():
    connection = create_database()
    try:
        add_sample_data(connection)
        print_receipt(connection, 1)
        failures = test_bad_data(connection)
    finally:
        connection.close()
    print(f"\n{failures} rule(s) failed. Database saved as {DATABASE_FILE.name}")


if __name__ == "__main__":
    main()
