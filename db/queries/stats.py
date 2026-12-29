import asyncpg


async def get_dashboard_stats(pool: asyncpg.Pool) -> dict:
    users_count = await pool.fetchval("SELECT COUNT(*) FROM users")
    products_count = await pool.fetchval("SELECT COUNT(*) FROM products")
    active_trackings_count = await pool.fetchval(
        "SELECT COUNT(*) FROM trackings WHERE is_active = true"
    )
    feedback_count = await pool.fetchval("SELECT COUNT(*) FROM feedback")

    condition_rows = await pool.fetch(
        """
        SELECT condition_type, COUNT(*) AS cnt
        FROM trackings
        WHERE is_active = true
        GROUP BY condition_type
        """
    )
    by_condition = {row["condition_type"]: row["cnt"] for row in condition_rows}

    return {
        "users_count": users_count,
        "products_count": products_count,
        "active_trackings_count": active_trackings_count,
        "feedback_count": feedback_count,
        "by_condition": by_condition,
    }
