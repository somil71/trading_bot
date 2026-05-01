import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "orders.db")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS order_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                order_type TEXT NOT NULL,
                status TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL,
                executed_qty REAL,
                avg_price REAL,
                error TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def insert_order(symbol: str, side: str, order_type: str, status: str, quantity: float, price: float = None, order_id: int = None, executed_qty: float = None, avg_price: float = None, error: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO order_history (symbol, side, order_type, status, quantity, price, order_id, executed_qty, avg_price, error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (symbol, side, order_type, status, quantity, price, order_id, executed_qty, avg_price, error))
        await db.commit()

async def get_orders():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM order_history ORDER BY timestamp DESC LIMIT 100") as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
