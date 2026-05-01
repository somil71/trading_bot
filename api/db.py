import aiosqlite

async def init_db(conn: aiosqlite.Connection):
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            order_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL,
            order_id INTEGER,
            status TEXT NOT NULL,
            executed_qty REAL NOT NULL,
            avg_price REAL NOT NULL,
            placed_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    await conn.commit()

async def save_order(conn: aiosqlite.Connection, req, resp):
    await conn.execute("""
        INSERT INTO orders (symbol, side, order_type, quantity, price, order_id, status, executed_qty, avg_price)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        req.symbol,
        req.side,
        req.order_type,
        req.quantity,
        req.price,
        getattr(resp, 'order_id', None),
        getattr(resp, 'status', 'FAILED'),
        getattr(resp, 'executed_qty', 0.0),
        getattr(resp, 'avg_price', 0.0)
    ))
    await conn.commit()

async def get_orders(conn: aiosqlite.Connection, limit: int = 50, symbol: str = None) -> list[dict]:
    conn.row_factory = aiosqlite.Row
    query = "SELECT * FROM orders"
    params = []
    
    if symbol:
        query += " WHERE symbol = ?"
        params.append(symbol)
        
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    
    async with conn.execute(query, params) as cursor:
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
