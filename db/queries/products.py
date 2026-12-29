import asyncpg


async def get_product_by_url(pool: asyncpg.Pool, url: str) -> asyncpg.Record | None:
    return await pool.fetchrow("SELECT * FROM products WHERE url = $1", url)


async def get_product_by_id(pool: asyncpg.Pool, product_id: int) -> asyncpg.Record | None:
    return await pool.fetchrow("SELECT * FROM products WHERE id = $1", product_id)


async def create_product(
    pool: asyncpg.Pool,
    url: str,
    site_name: str | None,
    product_name: str | None,
    current_price,
    list_price,
    in_stock: bool | None,
) -> asyncpg.Record:
    return await pool.fetchrow(
        """
        INSERT INTO products (url, site_name, product_name, current_price, last_price, list_price, in_stock, last_checked)
        VALUES ($1, $2, $3, $4, $4, $5, $6, now())
        ON CONFLICT (url) DO UPDATE SET
            site_name = EXCLUDED.site_name,
            product_name = EXCLUDED.product_name
        RETURNING *
        """,
        url,
        site_name,
        product_name,
        current_price,
        list_price,
        in_stock,
    )


async def update_price_info(
    pool: asyncpg.Pool,
    product_id: int,
    current_price,
    last_price,
    list_price,
    in_stock: bool | None,
) -> None:
    await pool.execute(
        """
        UPDATE products
        SET current_price = $2, last_price = $3, list_price = $4, in_stock = $5, last_checked = now()
        WHERE id = $1
        """,
        product_id,
        current_price,
        last_price,
        list_price,
        in_stock,
    )


async def get_active_tracked_products(pool: asyncpg.Pool) -> list[asyncpg.Record]:
    return await pool.fetch(
        """
        SELECT DISTINCT p.*
        FROM products p
        JOIN trackings t ON t.product_id = p.id
        WHERE t.is_active = true
        """
    )
