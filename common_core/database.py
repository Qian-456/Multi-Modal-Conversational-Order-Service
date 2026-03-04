import sqlite3
import os
import aiosqlite
from typing import Optional, List, Dict, Any
from .resilience import ResilienceManager, CircuitBreakerOpenException, with_aretry, with_atimeout
from .config import settings
from .logger import logger

class DatabaseService:
    """
    Database Service to manage aiosqlite connection and execute queries.
    """
    _instance = None

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._connection: Optional[aiosqlite.Connection] = None

    async def connect(self):
        """Establish a persistent connection to the database."""
        if self._connection is None:
            try:
                self._connection = await aiosqlite.connect(self.db_path)
                self._connection.row_factory = aiosqlite.Row
                logger.info(f"Connected to database at {self.db_path}")
            except Exception as e:
                logger.error(f"Failed to connect to database at {self.db_path}: {e}")
                raise

    async def disconnect(self):
        """Close the database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None
            logger.info("Disconnected from database")

    async def shutdown(self):
        """Shutdown the database service (alias for disconnect)."""
        await self.disconnect()

    async def get_connection(self) -> aiosqlite.Connection:
        """Get the active connection, connecting if necessary."""
        if self._connection is None:
            await self.connect()
        return self._connection

    async def _get_connection(self) -> aiosqlite.Connection:
        """Internal alias for get_connection."""
        return await self.get_connection()

    async def execute(self, query: str, parameters: tuple = ()) -> aiosqlite.Cursor:
        """Execute a query and commit."""
        conn = await self._get_connection()
        cursor = await conn.execute(query, parameters)
        await conn.commit()
        return cursor

    async def fetch_one(self, query: str, parameters: tuple = ()) -> Optional[Dict[str, Any]]:
        """Execute a query and return a single row as a dictionary."""
        conn = await self._get_connection()
        async with conn.execute(query, parameters) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

    async def fetch_all(self, query: str, parameters: tuple = ()) -> List[Dict[str, Any]]:
        """Execute a query and return all rows as a list of dictionaries."""
        conn = await self._get_connection()
        async with conn.execute(query, parameters) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def init_db(self):
        """Initialize the database and create the orders table if it doesn't exist."""
        query = """
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                status TEXT,
                items TEXT
            )
        """
        await self.execute(query)
        logger.info("Database initialized")

    async def populate_test_data(self):
        """Populate the database with test orders if the table is empty."""
        count_result = await self.fetch_one("SELECT count(*) as count FROM orders")
        count = count_result['count'] if count_result else 0
        
        if count == 0:
            orders = [
                ("ORD001", "Pending", "Laptop, Mouse"),
                ("ORD002", "Shipped", "Monitor"),
                ("ORD003", "Delivered", "Keyboard"),
                ("ORD004", "Cancelled", "Headphones"),
                ("ORD005", "Processing", "Webcam, Mic")
            ]
            conn = await self._get_connection()
            await conn.executemany("INSERT INTO orders (order_id, status, items) VALUES (?, ?, ?)", orders)
            await conn.commit()
            logger.info(f"Populated {len(orders)} test orders.")

def get_db_service() -> DatabaseService:
    """Get the singleton instance of DatabaseService."""
    if DatabaseService._instance is None:
        DatabaseService._instance = DatabaseService(settings.DB_PATH)
    return DatabaseService._instance

# Keep existing sync functions for backward compatibility or tool usage if needed,
# but mainly we rely on the service now.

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

async def aget_order(db_file, order_id):
    """
    Retrieve an order from the database by order_id asynchronously.
    
    Wrapped with ResilienceManager (Circuit Breaker).
    Uses DatabaseService for connection management.
    """
    circuit_breaker = ResilienceManager.get_or_create_circuit_breaker("database_ops")

    async def _get_order_impl(d_file, oid):
        # Use singleton service if path matches default
        service = get_db_service()
        
        # Check if d_file is the same as service.db_path
        # Use os.path.abspath to be sure
        is_default_db = os.path.abspath(d_file) == os.path.abspath(service.db_path)
        
        if is_default_db:
             # Ensure connection is open
             await service.connect()
             return await service.fetch_one("SELECT * FROM orders WHERE order_id = ?", (oid,))
        else:
             # Fallback to creating a new service/connection for this specific file
             # This preserves behavior for tests that use "test_orders.db" etc.
             temp_service = DatabaseService(d_file)
             await temp_service.connect()
             try:
                 return await temp_service.fetch_one("SELECT * FROM orders WHERE order_id = ?", (oid,))
             finally:
                 await temp_service.disconnect()

    try:
        return await circuit_breaker.acall(_get_order_impl, db_file, order_id)
    except CircuitBreakerOpenException:
        logger.warning("Circuit breaker open for database_ops. Returning error message.")
        return {"error": "The system database is currently abnormal. Please check its status or try again later."}
