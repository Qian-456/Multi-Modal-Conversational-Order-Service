import pytest
import os
import sqlite3
from common_core.database import init_db, populate_test_data, get_order

DB_FILE = "test_pop.db"

@pytest.fixture(scope="function")
def setup_db():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    init_db(DB_FILE)
    yield
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)

def test_populate_test_data(setup_db):
    populate_test_data(DB_FILE)
    
    # Check 5 orders
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT count(*) FROM orders")
    count = cursor.fetchone()[0]
    conn.close()
    
    assert count == 5
    
    # Verify one specific order
    order = get_order(DB_FILE, "ORD001")
    assert order is not None
    assert order["status"] == "Pending"
