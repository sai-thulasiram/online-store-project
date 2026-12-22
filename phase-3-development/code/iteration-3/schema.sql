-- schema.sql - The database design for the online store, written in SQL
-- =====================================================================
-- WHY:  The tables from the Design section. setup_database.py runs this file
--       to build shop.db, so the database can always be rebuilt from nothing.
-- WHAT: Creates six tables and the links (foreign keys) between them.
-- HOW:  Tables are created in order: a table must exist before another table
--       can refer to it. Category comes before Product, and so on.
--
-- Money is always stored in whole pence. Yes/no values are stored as 1 or 0,
-- because SQLite has no separate Boolean type.

-- One row per person who can log in (customers and shop staff).
CREATE TABLE User (
    UserID        INTEGER PRIMARY KEY AUTOINCREMENT,
    FullName      TEXT NOT NULL,
    Email         TEXT NOT NULL UNIQUE COLLATE NOCASE,   -- A@b.com = a@b.com
    PasswordHash  TEXT NOT NULL,                         -- never the password
    Phone         TEXT NOT NULL,
    Address       TEXT,                                  -- optional
    Postcode      TEXT,                                  -- optional
    Role          TEXT NOT NULL DEFAULT 'customer'
                  CHECK (Role IN ('customer', 'admin'))
);

-- One row per group of products, like an aisle in the shop.
CREATE TABLE Category (
    CategoryID    INTEGER PRIMARY KEY AUTOINCREMENT,
    Name          TEXT NOT NULL UNIQUE
);

-- One row per product. Each product belongs to one category.
CREATE TABLE Product (
    ProductID     INTEGER PRIMARY KEY AUTOINCREMENT,
    CategoryID    INTEGER NOT NULL,
    Name          TEXT NOT NULL,
    PackSize      TEXT NOT NULL,
    Description   TEXT NOT NULL DEFAULT '',
    PricePence    INTEGER NOT NULL CHECK (PricePence > 0),
    Stock         INTEGER NOT NULL DEFAULT 0 CHECK (Stock >= 0),
    IsActive      INTEGER NOT NULL DEFAULT 1 CHECK (IsActive IN (0, 1)),
    FOREIGN KEY (CategoryID) REFERENCES Category (CategoryID)
);

-- One row per postcode district the shop delivers to.
CREATE TABLE DeliveryZone (
    District      TEXT PRIMARY KEY,                      -- e.g. 'AG1'
    FeePence      INTEGER NOT NULL CHECK (FeePence >= 0)
);

-- One row per order. ORDER is a reserved word in SQL (as in ORDER BY),
-- so the table is called CustomerOrder.
CREATE TABLE CustomerOrder (
    OrderID           INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID            INTEGER NOT NULL,
    OrderedAt         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Method            TEXT NOT NULL CHECK (Method IN ('delivery', 'collection')),
    Address           TEXT,
    Postcode          TEXT,
    DeliveryFeePence  INTEGER NOT NULL DEFAULT 0 CHECK (DeliveryFeePence >= 0),
    Status            TEXT NOT NULL DEFAULT 'Received'
                      CHECK (Status IN ('Received', 'Packed', 'Out for delivery',
                                        'Ready to collect', 'Completed')),
    FOREIGN KEY (UserID) REFERENCES User (UserID),
    -- A delivery must have somewhere to go.
    CHECK (Method = 'collection' OR (Address IS NOT NULL AND Postcode IS NOT NULL))
);

-- One row per product in an order. This is the "link table" that turns the
-- many-to-many link between orders and products into two one-to-many links.
CREATE TABLE OrderItem (
    OrderID         INTEGER NOT NULL,
    ProductID       INTEGER NOT NULL,
    Quantity        INTEGER NOT NULL CHECK (Quantity > 0),
    UnitPricePence  INTEGER NOT NULL CHECK (UnitPricePence > 0),  -- price paid
    PRIMARY KEY (OrderID, ProductID),      -- composite key: both fields together
    FOREIGN KEY (OrderID) REFERENCES CustomerOrder (OrderID),
    FOREIGN KEY (ProductID) REFERENCES Product (ProductID)
);
