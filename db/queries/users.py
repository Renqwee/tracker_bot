import asyncpg


async def get_or_create_user(pool: asyncpg.Pool, telegram_id: int) -> asyncpg.Record:
    row = await pool.fetchrow(
        "SELECT id, telegram_id, is_new, created_at FROM users WHERE telegram_id = $1",
        telegram_id,
    )
    if row is not None:
        return row
    return await pool.fetchrow(
        """
        INSERT INTO users (telegram_id)
        VALUES ($1)
        ON CONFLICT (telegram_id) DO UPDATE SET telegram_id = EXCLUDED.telegram_id
        RETURNING id, telegram_id, is_new, created_at
        """,
        telegram_id,
    )


async def mark_not_new(pool: asyncpg.Pool, user_id: int) -> None:
    await pool.execute("UPDATE users SET is_new = false WHERE id = $1", user_id)


async def get_all_telegram_ids(pool: asyncpg.Pool) -> list[int]:
    rows = await pool.fetch("SELECT telegram_id FROM users")
    return [row["telegram_id"] for row in rows]
