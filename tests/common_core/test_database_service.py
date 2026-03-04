import pytest
import pytest_asyncio
import os
import aiosqlite
from common_core.database import DatabaseService, get_db_service, aget_order

DB_FILE = "test_service_orders.db"

@pytest_asyncio.fixture
async def db_service():
    if os.path.exists(DB_FILE):
        try:
            os.remove(DB_FILE)
        except PermissionError:
            pass # Might be locked
    
    service = DatabaseService(DB_FILE)
    await service.connect()
    yield service
    await service.disconnect()
    
    if os.path.exists(DB_FILE):
        try:
            os.remove(DB_FILE)
        except PermissionError:
            pass

@pytest.mark.asyncio
async def test_init_db(db_service):
    await db_service.init_db()
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='orders';") as cursor:
            assert await cursor.fetchone() is not None

@pytest.mark.asyncio
async def test_populate_test_data(db_service):
    await db_service.init_db()
    await db_service.populate_test_data()
    
    result = await db_service.fetch_one("SELECT count(*) as count FROM orders")
    assert result['count'] == 5

@pytest.mark.asyncio
async def test_execute_and_fetch(db_service):
    await db_service.init_db()
    await db_service.execute("INSERT INTO orders (order_id, status, items) VALUES (?, ?, ?)", ("TEST001", "Pending", "Test Item"))
    
    row = await db_service.fetch_one("SELECT * FROM orders WHERE order_id = ?", ("TEST001",))
    assert row is not None
    assert row['order_id'] == "TEST001"
    
    rows = await db_service.fetch_all("SELECT * FROM orders")
    assert len(rows) == 1

@pytest.mark.asyncio
async def test_singleton_get_db_service():
    # This might need mocking settings or careful handling since it uses global settings
    service1 = get_db_service()
    service2 = get_db_service()
    assert service1 is service2

@pytest.mark.asyncio
async def test_aget_order_with_service():
    # Test aget_order wrapper
    # We use a specific file for this test to avoid conflicting with default DB
    test_db = "test_aget_order.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    # Initialize DB
    service = DatabaseService(test_db)
    await service.connect()
    await service.init_db()
    await service.populate_test_data()
    await service.disconnect()
    
    # Test aget_order
    # This will trigger the "fallback" path in aget_order because test_db != settings.DB_PATH
    order = await aget_order(test_db, "ORD001")
    assert order is not None
    assert order['order_id'] == "ORD001"
    
    if os.path.exists(test_db):
        os.remove(test_db)

