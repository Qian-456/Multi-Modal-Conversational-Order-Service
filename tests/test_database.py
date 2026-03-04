import pytest
import sqlite3
import os
import asyncio
import time
from common_core.database import init_db, insert_test_order, get_order, aget_order
from common_core.resilience import ResilienceManager

DB_FILE = "test_orders.db"

@pytest.fixture(scope="function")
def setup_db():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    init_db(DB_FILE)
    yield
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)

def test_init_db(setup_db):
    assert os.path.exists(DB_FILE)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='orders';")
    assert cursor.fetchone() is not None
    conn.close()

def test_insert_and_get_order(setup_db):
    order_id = "12345"
    status = "shipped"
    items = "item1, item2"
    insert_test_order(DB_FILE, order_id, status, items)
    
    order = get_order(DB_FILE, order_id)
    assert order is not None
    assert order['order_id'] == order_id
    assert order['status'] == status
    assert order['items'] == items

def test_get_nonexistent_order(setup_db):
    order = get_order(DB_FILE, "nonexistent")
    assert order is None

@pytest.mark.asyncio
async def test_aget_order_success(setup_db):
    order_id = "ASYNC001"
    status = "Pending"
    items = "Async Item"
    insert_test_order(DB_FILE, order_id, status, items)
    
    order = await aget_order(DB_FILE, order_id)
    assert order is not None
    assert order['order_id'] == order_id
    assert order['status'] == status

@pytest.mark.asyncio
async def test_aget_order_circuit_breaker_open(setup_db):
    # Simulate circuit breaker open
    breaker = ResilienceManager.get_or_create_circuit_breaker("database_ops")
    breaker.state = "OPEN"
    breaker.last_failure_time = time.time()
    
    result = await aget_order(DB_FILE, "any_id")
    assert result == {"error": "The system database is currently abnormal. Please check its status or try again later."}
    
    # Reset breaker
    breaker.state = "CLOSED"
