import sqlite3
import os

def init_db(db_file="orders.db"):
    """Initialize the database and create the orders table if it doesn't exist."""
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            status TEXT,
            items TEXT
        )
    """)
    conn.commit()
    conn.close()

def populate_test_data(db_file="orders.db"):
    """Populate the database with 5 test orders if the table is empty."""
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Check if we already have data
    cursor.execute("SELECT count(*) FROM orders")
    count = cursor.fetchone()[0]
    
    if count == 0:
        orders = [
            ("ORD001", "Pending", "Laptop, Mouse"),
            ("ORD002", "Shipped", "Monitor"),
            ("ORD003", "Delivered", "Keyboard"),
            ("ORD004", "Cancelled", "Headphones"),
            ("ORD005", "Processing", "Webcam, Mic")
        ]
        cursor.executemany("INSERT INTO orders (order_id, status, items) VALUES (?, ?, ?)", orders)
        conn.commit()
        print(f"Populated {len(orders)} test orders.")
    
    conn.close()

def insert_test_order(db_file, order_id, status, items):
    """Insert a test order into the database."""
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO orders (order_id, status, items) VALUES (?, ?, ?)", (order_id, status, items))
    conn.commit()
    conn.close()

def get_order(db_file, order_id):
    """Retrieve an order from the database by order_id."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row  # To return dictionary-like objects
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None
