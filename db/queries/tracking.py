import asyncpg


async def create_tracking(
    pool: asyncpg.Pool,
    user_id: int,
    product_id: int,
    condition_type: str,
    target_price,
) -> asyncpg.Record | None:
    """Return None if the user already tracks this product (UNIQUE user_id, product_id)."""
    return await pool.fetchrow(
        """
        INSERT INTO trackings (user_id, product_id, condition_type, target_price)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (user_id, product_id) DO NOTHING
        RETURNING *
        """,
        user_id,
        product_id,
        condition_type,
        target_price,
    )


async def get_trackings_for_user(pool: asyncpg.Pool, user_id: int) -> list[asyncpg.Record]:
    return await pool.fetch(
        """
        SELECT t.id, t.condition_type, t.target_price, t.is_active,
               p.id AS product_id, p.url, p.product_name, p.site_name,
               p.current_price, p.last_price, p.in_stock
        FROM trackings t
        JOIN products p ON p.id = t.product_id
        WHERE t.user_id = $1
        ORDER BY t.created_at DESC
        """,
        user_id,
    )


async def get_tracking_by_id(pool: asyncpg.Pool, tracking_id: int) -> asyncpg.Record | None:
    return await pool.fetchrow(
        """
        SELECT t.*, p.url, p.product_name
        FROM trackings t
        JOIN products p ON p.id = t.product_id
        WHERE t.id = $1
        """,
        tracking_id,
    )


async def update_tracking_condition(
    pool: asyncpg.Pool, tracking_id: int, condition_type: str, target_price
) -> None:
    await pool.execute(
        """
        UPDATE trackings
        SET condition_type = $2, target_price = $3, is_active = true
        WHERE id = $1
        """,
        tracking_id,
        condition_type,
        target_price,
    )


async def delete_tracking(pool: asyncpg.Pool, tracking_id: int) -> None:
    await pool.execute("DELETE FROM trackings WHERE id = $1", tracking_id)


async def deactivate_tracking(pool: asyncpg.Pool, tracking_id: int) -> None:
    await pool.execute("UPDATE trackings SET is_active = false WHERE id = $1", tracking_id)


async def get_active_trackings_for_product(
    pool: asyncpg.Pool, product_id: int
) -> list[asyncpg.Record]:
    return await pool.fetch(
        """
        SELECT t.id, t.condition_type, t.target_price, u.telegram_id
        FROM trackings t
        JOIN users u ON u.id = t.user_id
        WHERE t.product_id = $1 AND t.is_active = true
        """,
        product_id,
    )


async def log_alert(pool: asyncpg.Pool, tracking_id: int, old_value: str, new_value: str) -> None:
    await pool.execute(
        "INSERT INTO alerts_log (tracking_id, old_value, new_value) VALUES ($1, $2, $3)",
        tracking_id,
        old_value,
        new_value,
    )
