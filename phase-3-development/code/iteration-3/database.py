"""
database.py - Every SQL query the store uses
============================================

WHY are we doing this?
    If SQL were spread through all the pages, a change to one table would
    mean hunting through every file. Keeping every query here means the rest
    of the program never needs to know how the data is stored.

WHAT does it do?
    Small functions such as get_products() or add_user(). Each one opens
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
