import pytest
import os
from common_core.database import init_db, insert_test_order
from tools import query_order

DB_FILE = "orders.db"

@pytest.fixture(scope="function")
def setup_db():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    init_db(DB_FILE)
    insert_test_order(DB_FILE, "test_123", "shipped", "apple, banana")
    yield
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)

def test_query_order_found(setup_db):
    result = query_order.invoke({"order_id": "test_123"})
    assert "shipped" in result
    assert "apple" in result

def test_query_order_not_found(setup_db):
    result = query_order.invoke({"order_id": "non_existent"})
    assert "not found" in result.lower()
