"""
database.py - Every SQL query the store uses
============================================

WHY are we doing this?
    If SQL were spread through all the pages, a change to one table would
    mean hunting through every file. Keeping every query here means the rest
    of the program never needs to know how the data is stored.

WHAT does it do?
    Small functions such as get_products() or place_order(). Each one opens
    the database, runs one job, closes the database and returns ordinary
    Python values (dictionaries and lists).

HOW does it do it?
    - get_connection() is the ONLY place a connection is opened. It always
      switches on foreign keys, because SQLite leaves them off by default
      (found when the Phase 2 prototype was tested).
    - Every value from a user is passed as a PARAMETER: a ? in the SQL and
      the value in a tuple. SQLite then treats it as data, never as part of
      the command, so SQL injection is impossible (N2).
    - Column names are renamed with AS, e.g. "PricePence AS price_pence", so
      Python code can write product["price_pence"]. These are the same
      names the search and merge sort functions were designed with.
    - Changes are saved with commit(). If anything goes wrong, rollback()
      undoes everything since the last commit.

HOW to run it:
    It is used by app.py and setup_database.py, not run on its own.
"""

import sqlite3
from pathlib import Path

# shop.db is kept in the same folder as this file. The test programs change
# this to a temporary file so that tests never touch the real data.
DATABASE_FILE = Path(__file__).resolve().parent / "shop.db"


def get_connection():
    """Open the database with foreign keys on and rows usable like dicts."""
    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row      # row["Name"] instead of row[2]
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def fetch_all(sql, parameters=()):
    """Run a SELECT and return every row as a list of dictionaries."""
    connection = get_connection()
    rows = connection.execute(sql, parameters).fetchall()
    connection.close()
    return [dict(row) for row in rows]


def fetch_one(sql, parameters=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    connection = get_connection()
    row = connection.execute(sql, parameters).fetchone()
    connection.close()
    if row is None:
        return None
    return dict(row)


def change(sql, parameters=()):
    """Run one INSERT, UPDATE or DELETE and save it.

    Returns the number of rows changed, so the caller can tell if it worked.
    """
    connection = get_connection()
    try:
        cursor = connection.execute(sql, parameters)
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()          # runs even if there was an error


# ---------------------------------------------------------------------------
# Categories and products (iteration 1)
# ---------------------------------------------------------------------------

def get_categories():
    """Every category, A to Z, for the links at the top of the shop."""
    return fetch_all("SELECT CategoryID AS id, Name AS name FROM Category ORDER BY Name")


def get_category(category_id):
    return fetch_one("SELECT CategoryID AS id, Name AS name FROM Category WHERE CategoryID = ?",
                     (category_id,))


def get_products(category_id=None):
    """Products customers can see (IsActive = 1), with their category name.

    JOIN joins each product to its category row, so the category name comes
    back in the same query. If category_id is given, only that category.
    """
    sql = """
        SELECT Product.ProductID AS id, Product.Name AS name,
               Product.PackSize AS pack_size, Product.Description AS description,
               Product.PricePence AS price_pence, Product.Stock AS stock,
               Category.Name AS category
        FROM Product
        JOIN Category ON Product.CategoryID = Category.CategoryID
        WHERE Product.IsActive = 1
    """
    if category_id is None:
        return fetch_all(sql + " ORDER BY Product.Name")
    return fetch_all(sql + " AND Product.CategoryID = ? ORDER BY Product.Name", (category_id,))


def get_product(product_id):
    """One product, including hidden ones (the caller checks is_active)."""
    return fetch_one("""
        SELECT ProductID AS id, CategoryID AS category_id, Name AS name,
               PackSize AS pack_size, Description AS description,
               PricePence AS price_pence, Stock AS stock, IsActive AS is_active
        FROM Product WHERE ProductID = ?
    """, (product_id,))


# ---------------------------------------------------------------------------
# Users (iteration 2)
# ---------------------------------------------------------------------------

def add_user(full_name, email, password_hash, phone):
    """Save a new customer. Returns False if the email is already used.

    The UNIQUE rule on Email (with COLLATE NOCASE, so case does not matter)
    makes SQLite refuse a duplicate. That raises IntegrityError, which is
    caught here and turned into False for the register page.
    """
    try:
        change("INSERT INTO User (FullName, Email, PasswordHash, Phone) VALUES (?, ?, ?, ?)",
               (full_name, email, password_hash, phone))
        return True
    except sqlite3.IntegrityError:
        return False


USER_COLUMNS = """UserID AS id, FullName AS full_name, Email AS email,
                  PasswordHash AS password_hash, Phone AS phone,
                  Address AS address, Postcode AS postcode, Role AS role"""


def get_user_by_email(email):
    return fetch_one("SELECT " + USER_COLUMNS + " FROM User WHERE Email = ?", (email,))


def get_user_by_id(user_id):
    return fetch_one("SELECT " + USER_COLUMNS + " FROM User WHERE UserID = ?", (user_id,))


def update_user_address(user_id, address, postcode):
    """Remember the delivery address so it is filled in next time."""
    change("UPDATE User SET Address = ?, Postcode = ? WHERE UserID = ?",
           (address, postcode, user_id))


# ---------------------------------------------------------------------------
# Orders (iteration 4)
# ---------------------------------------------------------------------------

def get_delivery_zones():
    """Return {district: fee in pence}, e.g. {"AG1": 250, ...}."""
    rows = fetch_all("SELECT District, FeePence FROM DeliveryZone")
    zones = {}
    for row in rows:
        zones[row["District"]] = row["FeePence"]
    return zones


def place_order(user_id, items, method, address, postcode, fee_pence):
    """Save an order and reduce the stock: all of it, or none of it.

    Returns (order_id, None) if it worked, or (None, message) if not.
    This is the placeOrder algorithm from design section 2.4.6.
    """
    connection = get_connection()
    try:
        # Python starts a TRANSACTION automatically at the first INSERT.
        # Nothing is saved for good until commit() at the end.
        cursor = connection.execute("""
            INSERT INTO CustomerOrder (UserID, Method, Address, Postcode, DeliveryFeePence)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, method, address, postcode, fee_pence))
        order_id = cursor.lastrowid         # the OrderID SQLite just made

        for item in items:
            # Only take the stock away if there is enough of it. If another
            # customer bought the last one a moment ago, no row matches the
            # WHERE, so rowcount is 0 and stock can never go below zero.
            cursor = connection.execute("""
                UPDATE Product SET Stock = Stock - ?
                WHERE ProductID = ? AND Stock >= ? AND IsActive = 1
            """, (item["quantity"], item["id"], item["quantity"]))
            if cursor.rowcount == 0:
                connection.rollback()        # undo the order and any stock changes
                return None, f"Sorry, there is not enough {item['name']} left. Nothing has been ordered."
            # The price is copied into OrderItem, so a later price change does
            # not change what this customer paid.
            connection.execute("""
                INSERT INTO OrderItem (OrderID, ProductID, Quantity, UnitPricePence)
                VALUES (?, ?, ?, ?)
            """, (order_id, item["id"], item["quantity"], item["price_pence"]))

        connection.commit()                  # save everything at once
        return order_id, None
    except sqlite3.Error:
        connection.rollback()
        raise                                # app.py shows the error page
    finally:
        connection.close()


ORDER_COLUMNS = """CustomerOrder.OrderID AS id, CustomerOrder.OrderedAt AS ordered_at,
                   CustomerOrder.Method AS method, CustomerOrder.Address AS address,
                   CustomerOrder.Postcode AS postcode,
                   CustomerOrder.DeliveryFeePence AS fee_pence,
                   CustomerOrder.Status AS status"""


def get_orders_for_user(user_id):
    """A customer's orders, newest first, with the cost of the goods.

    GROUP BY makes one result row per order. SUM adds up quantity x price
    for all the items in that order. The total is worked out, not stored,
    so it can never disagree with the items (design 2.3).
    """
    return fetch_all("""
        SELECT """ + ORDER_COLUMNS + """,
               SUM(OrderItem.Quantity * OrderItem.UnitPricePence) AS subtotal_pence
        FROM CustomerOrder
        JOIN OrderItem ON CustomerOrder.OrderID = OrderItem.OrderID
        WHERE CustomerOrder.UserID = ?
        GROUP BY CustomerOrder.OrderID
        ORDER BY CustomerOrder.OrderID DESC
    """, (user_id,))


def get_order(order_id, user_id=None):
    """One order. If user_id is given, only if it belongs to that customer.

    A customer who types someone else's order number gets None, which the
    page shows as "not found" (design 2.7, test B12).
    """
    if user_id is None:
        return fetch_one("SELECT " + ORDER_COLUMNS + " FROM CustomerOrder WHERE OrderID = ?",
                         (order_id,))
    return fetch_one("SELECT " + ORDER_COLUMNS
                     + " FROM CustomerOrder WHERE OrderID = ? AND UserID = ?",
                     (order_id, user_id))


def get_order_items(order_id):
    """The products in one order, with the price that was paid."""
    return fetch_all("""
        SELECT Product.Name AS name, Product.PackSize AS pack_size,
               OrderItem.Quantity AS quantity, OrderItem.UnitPricePence AS price_pence
        FROM OrderItem
        JOIN Product ON OrderItem.ProductID = Product.ProductID
        WHERE OrderItem.OrderID = ?
        ORDER BY Product.Name
    """, (order_id,))


# ---------------------------------------------------------------------------
# Admin pages (iteration 5)
# ---------------------------------------------------------------------------

def get_admin_orders(completed):
    """Orders for Mr Mehta, with the customer's name and phone.

    Unfinished orders come oldest first, because those are the next jobs to
    do (his request in the design review). Completed orders come newest first.
    """
    sql = ("SELECT " + ORDER_COLUMNS + """, User.FullName AS customer, User.Phone AS phone
           FROM CustomerOrder JOIN User ON CustomerOrder.UserID = User.UserID""")
    if completed:
        return fetch_all(sql + " WHERE Status = 'Completed' ORDER BY CustomerOrder.OrderID DESC")
    return fetch_all(sql + " WHERE Status != 'Completed' ORDER BY CustomerOrder.OrderID")


def set_order_status(order_id, old_status, new_status):
    """Move an order on one step. Returns True if it changed.

    "AND Status = old_status" means that if the button is pressed twice by
    accident, the second press matches no row and nothing happens, instead
    of skipping a step.
    """
    return change("UPDATE CustomerOrder SET Status = ? WHERE OrderID = ? AND Status = ?",
                  (new_status, order_id, old_status)) == 1


def get_all_products():
    """Every product, including hidden ones, for the admin products page."""
    return fetch_all("""
        SELECT Product.ProductID AS id, Product.Name AS name,
               Product.PackSize AS pack_size, Product.PricePence AS price_pence,
               Product.Stock AS stock, Product.IsActive AS is_active,
               Category.Name AS category
        FROM Product
        JOIN Category ON Product.CategoryID = Category.CategoryID
        ORDER BY Product.IsActive DESC, Category.Name, Product.Name
    """)


def add_product(values):
    """Save a new product. values is a dictionary from the product form."""
    change("""
        INSERT INTO Product (CategoryID, Name, PackSize, Description, PricePence, Stock)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (values["category_id"], values["name"], values["pack_size"],
          values["description"], values["price_pence"], values["stock"]))


def update_product(product_id, values):
    change("""
        UPDATE Product
        SET CategoryID = ?, Name = ?, PackSize = ?, Description = ?, PricePence = ?, Stock = ?
        WHERE ProductID = ?
    """, (values["category_id"], values["name"], values["pack_size"],
          values["description"], values["price_pence"], values["stock"], product_id))


def set_stock(product_id, stock):
    change("UPDATE Product SET Stock = ? WHERE ProductID = ?", (stock, product_id))


def set_product_active(product_id, is_active):
    """Hide (0) or show (1) a product. Products are never deleted, because
    old orders still point to them (design 2.3)."""
    change("UPDATE Product SET IsActive = ? WHERE ProductID = ?", (is_active, product_id))


def get_sales_summary():
    """Totals and the ten best-selling products (R16).

    The best sellers query JOINs each order item to its product, groups the
    rows by product and uses SUM to add up the units and the money.
    """
    best_sellers = fetch_all("""
        SELECT Product.Name AS name,
               SUM(OrderItem.Quantity) AS units,
               SUM(OrderItem.Quantity * OrderItem.UnitPricePence) AS sales_pence
        FROM OrderItem
        JOIN Product ON OrderItem.ProductID = Product.ProductID
        GROUP BY Product.ProductID
        ORDER BY units DESC, Product.Name
        LIMIT 10
    """)
    orders = fetch_one("SELECT COUNT(*) AS number, SUM(DeliveryFeePence) AS fees FROM CustomerOrder")
    goods = fetch_one("SELECT SUM(Quantity * UnitPricePence) AS total FROM OrderItem")
    # SUM gives None (NULL) when there are no rows, so "or 0" turns it into 0.
    totals = {
        "orders": orders["number"],
        "fees_pence": orders["fees"] or 0,
        "goods_pence": goods["total"] or 0,
    }
    return totals, best_sellers
