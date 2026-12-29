import asyncpg


async def create_feedback(
    pool: asyncpg.Pool, user_id: int, message: str, rating: int
) -> asyncpg.Record:
    return await pool.fetchrow(
        """
        INSERT INTO feedback (user_id, message, rating)
        VALUES ($1, $2, $3)
        RETURNING *
        """,
        user_id,
        message,
        rating,
    )
