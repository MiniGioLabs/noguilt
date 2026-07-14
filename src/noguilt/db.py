import aiosqlite
from datetime import datetime, timezone

DB_PATH = "noguilt.db"


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    db = await get_db()
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            what TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL DEFAULT 'other',
            note TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    await db.commit()
    await db.close()


async def add_item(what: str, price: float, category: str, note: str = None):
    db = await get_db()
    now = datetime.now(timezone.utc).isoformat()
    cursor = await db.execute(
        "INSERT INTO items (what, price, category, note, created_at) VALUES (?, ?, ?, ?, ?)",
        (what, price, category, note, now),
    )
    item_id = cursor.lastrowid
    await db.commit()
    await db.close()
    return item_id


async def get_items():
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM items ORDER BY created_at DESC LIMIT 100"
    )
    rows = await cursor.fetchall()
    await db.close()
    return [dict(r) for r in rows]


async def get_stats():
    db = await get_db()
    cursor = await db.execute(
        "SELECT COUNT(*) as count, SUM(price) as total FROM items"
    )
    row = await cursor.fetchone()
    await db.close()
    return {"count": row["count"] or 0, "total": row["total"] or 0.0}


async def get_category_breakdown():
    db = await get_db()
    cursor = await db.execute(
        "SELECT category, COUNT(*) as count, SUM(price) as total FROM items GROUP BY category ORDER BY total DESC"
    )
    rows = await cursor.fetchall()
    await db.close()
    return [dict(r) for r in rows]


async def delete_item(item_id: int):
    db = await get_db()
    await db.execute("DELETE FROM items WHERE id = ?", (item_id,))
    await db.commit()
    await db.close()


async def get_streak():
    """Calculate consecutive days where at least one item was logged."""
    db = await get_db()
    cursor = await db.execute(
        "SELECT DISTINCT DATE(created_at) as day FROM items ORDER BY day DESC"
    )
    rows = await cursor.fetchall()
    await db.close()

    if not rows:
        return 0

    from datetime import date

    today = date.today()
    days = [row["day"] for row in rows]
    parsed = []
    for d in days:
        try:
            parsed.append(date.fromisoformat(d))
        except (ValueError, TypeError):
            continue

    if not parsed:
        return 0

    streak = 0
    check = today
    for d in parsed:
        if d == check:
            streak += 1
            check = date.fromordinal(check.toordinal() - 1)
        else:
            break

    return streak
