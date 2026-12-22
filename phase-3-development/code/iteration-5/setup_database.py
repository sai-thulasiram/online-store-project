"""
setup_database.py - Create the shop's database (run this once)
==============================================================

WHY are we doing this?
    The website needs a database with tables and some products before it can
    show anything. Nobody can register as staff on the website (design
    2.4.4), so the owner's admin account is also created here.

WHAT does it do?
    1. Deletes any old shop.db (after asking) and builds a new one from
       schema.sql.
    2. Adds the categories, about 30 sample products and the three delivery
       districts.
    3. Asks for an email and password for Mr Mehta's admin account.

HOW does it do it?
    - executescript() runs every command in schema.sql in one go.
    - executemany() runs one INSERT for every row in a list.
    - The password is hashed with werkzeug before it is saved, exactly as
      on the register page. getpass() hides the password as it is typed.
    - create_database() does the work and main() asks the questions. The
      test programs call create_database() directly with a test password.

HOW to run it:
    python3 setup_database.py
"""

import getpass
from pathlib import Path

from werkzeug.security import generate_password_hash

import database
from validation import validate_email, validate_password

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"

CATEGORIES = ["Bakery", "Cupboard", "Dairy and eggs", "Drinks",
              "Fruit and veg", "Household", "Snacks"]

# (category, name, pack size, description, price in pence, stock)
PRODUCTS = [
    ("Fruit and veg", "Apples", "6 pack", "British Gala apples", 99, 30),
    ("Fruit and veg", "Bananas", "5 pack", "", 99, 25),
    ("Fruit and veg", "Potatoes", "2.5 kg", "White potatoes", 189, 15),
    ("Fruit and veg", "Carrots", "1 kg", "", 65, 20),
    ("Fruit and veg", "Onions", "1 kg", "Brown onions", 85, 0),
    ("Dairy and eggs", "Semi-skimmed milk", "2 pints", "British milk", 145, 12),
    ("Dairy and eggs", "Free range eggs", "6 pack", "Medium eggs", 210, 2),
    ("Dairy and eggs", "Cheddar cheese", "400 g", "Mature cheddar", 375, 8),
    ("Dairy and eggs", "Butter", "250 g", "Salted", 225, 10),
    ("Dairy and eggs", "Natural yoghurt", "500 g", "", 120, 6),
    ("Bakery", "Wholemeal bread", "800 g", "Sliced loaf", 135, 14),
    ("Bakery", "White bread", "800 g", "Sliced loaf", 125, 9),
    ("Bakery", "Crumpets", "6 pack", "", 95, 0),
    ("Cupboard", "Basmati rice", "1 kg", "", 250, 10),
    ("Cupboard", "Pasta", "500 g", "Fusilli", 89, 18),
    ("Cupboard", "Baked beans", "415 g", "In tomato sauce", 85, 24),
    ("Cupboard", "Chopped tomatoes", "400 g", "", 60, 20),
    ("Cupboard", "Tea bags", "80 pack", "", 250, 11),
    ("Cupboard", "Instant coffee", "100 g", "", 399, 7),
    ("Drinks", "Orange juice", "1 litre", "Smooth", 160, 10),
    ("Drinks", "Still water", "6 x 500 ml", "", 199, 12),
    ("Drinks", "Cola", "2 litre", "", 189, 15),
    ("Snacks", "Milk chocolate bar", "100 g", "", 150, 20),
    ("Snacks", "Ready salted crisps", "6 pack", "", 175, 14),
    ("Snacks", "Digestive biscuits", "400 g", "", 110, 16),
    ("Household", "Washing-up liquid", "450 ml", "", 125, 9),
    ("Household", "Toilet roll", "9 pack", "", 450, 6),
    ("Household", "Bin bags", "20 pack", "", 199, 8),
]

DELIVERY_ZONES = [("AG1", 250), ("AG2", 250), ("AG3", 250)]


def create_database(admin_email, admin_password):
    """Build a fresh database with sample data and one admin account."""
    database_file = Path(database.DATABASE_FILE)
    if database_file.exists():
        database_file.unlink()                       # delete the old file

    connection = database.get_connection()           # this creates a new file
    connection.executescript(SCHEMA_FILE.read_text())

    for name in CATEGORIES:
        connection.execute("INSERT INTO Category (Name) VALUES (?)", (name,))

    # Look up each category's new ID, so products can refer to it.
    category_ids = {}
    for row in connection.execute("SELECT CategoryID, Name FROM Category"):
        category_ids[row["Name"]] = row["CategoryID"]

    product_rows = []
    for category, name, pack_size, description, price, stock in PRODUCTS:
        product_rows.append((category_ids[category], name, pack_size, description, price, stock))
    connection.executemany("""
        INSERT INTO Product (CategoryID, Name, PackSize, Description, PricePence, Stock)
        VALUES (?, ?, ?, ?, ?, ?)
    """, product_rows)

    connection.executemany("INSERT INTO DeliveryZone (District, FeePence) VALUES (?, ?)",
                           DELIVERY_ZONES)

    connection.execute("""
        INSERT INTO User (FullName, Email, PasswordHash, Phone, Role)
        VALUES ('R. Mehta', ?, ?, '01632960000', 'admin')
    """, (admin_email, generate_password_hash(admin_password)))

    connection.commit()
    connection.close()


def main():
    print("Greenway Corner Shop - database setup\n")
    if Path(database.DATABASE_FILE).exists():
        answer = input("shop.db already exists. Type yes to delete it and start again: ")
        if answer.strip().lower() != "yes":
            print("Nothing was changed.")
            return

    # Keep asking until the email and password pass validation.
    while True:
        email, error = validate_email(input("Admin email: "))
        if error is None:
            break
        print("  " + error)
    while True:
        password, error = validate_password(
            getpass.getpass("Admin password (8 or more characters, hidden as you type): "))
        if error is None:
            break
        print("  " + error)

    create_database(email, password)
    print(f"\nCreated {database.DATABASE_FILE}")
    print(f"{len(PRODUCTS)} products in {len(CATEGORIES)} categories. Admin login: {email}")
    print("Now run:  python3 app.py")


if __name__ == "__main__":
    main()
