# tracker

A Telegram bot that tracks product prices. Send it a product link, choose when you want to be notified, and it checks the price periodically and messages you when your condition is met.

> **Status:** the bot is currently stopped and not being run.

The bot's replies are written in Arabic.

## Features

- Add a product by sending its link (`/add`) and pick a tracking condition:
  - any price change
  - price drop only
  - price reaches a target you set
  - stock status changes (in stock / out of stock)
- List your tracked products, change a tracking condition, or delete a tracking (`/products`)
- Periodic price checks with a Telegram notification when a condition is met
- `/contact` lets users send feedback with a 1-5 star rating, optionally forwarded to a private admin group
- Admin commands: `/admin` (usage statistics), `/broadcast` (message all users, with a confirmation step), `/chatid` (show the current chat ID)

### Supported stores

Amazon (all domains), Noon, Carrefour KSA, Extra, Jarir, Nahdi and Lulu. AliExpress is not supported.

Product data is fetched with the [productspy](https://github.com/Renqwee/productspy) library (`pip install productspy`), which this bot depends on. The list of supported stores is whatever your installed productspy version supports.

## Tech stack

Python 3.14, [aiogram](https://docs.aiogram.dev/) 3 (routers + FSM), PostgreSQL via asyncpg (no ORM), APScheduler, python-dotenv.

## Configuration

All settings are read from environment variables (a `.env` file is loaded automatically). Copy the template and fill it in:

```bash
cp .env.example .env
```

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `BOT_TOKEN` | yes | | Telegram bot token from [@BotFather](https://t.me/BotFather) |
| `DB_HOST` | no | `localhost` | PostgreSQL host (use `db` when running with Docker Compose) |
| `DB_PORT` | no | `5432` | PostgreSQL port |
| `DB_NAME` | yes | | PostgreSQL database name |
| `DB_USER` | yes | | PostgreSQL user |
| `DB_PASSWORD` | yes | | PostgreSQL password |
| `CHECK_INTERVAL_MINUTES` | no | `15` | How often prices are checked |
| `SCRAPER_MIN_DELAY` | no | `1.5` | Minimum delay between requests, in seconds (passed to productspy) |
| `SCRAPER_JITTER` | no | `1.0` | Random extra delay, in seconds (passed to productspy) |
| `SCRAPER_MAX_RETRIES` | no | `3` | Retries per request (passed to productspy) |
| `ADMIN_IDS` | no | empty | Comma-separated Telegram user IDs allowed to use `/admin` and `/broadcast` |
| `ADMIN_GROUP_ID` | no | unset | Chat ID of the group that receives `/contact` messages. Send `/chatid` inside the group to find it |

Never commit your `.env` file. Only `.env.example` is tracked.

## Running locally

Requires Python 3.14 and a PostgreSQL server.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# create the database and load the schema (once)
createdb tracker
psql -d tracker -f db/schema.sql

python main.py
```

## Running with Docker

```bash
cp .env.example .env   # set DB_HOST=db and fill in the rest
docker compose up -d --build
```

The `db` service loads `db/schema.sql` automatically the first time its volume is created. To pick up a newer productspy release, rebuild without cache: `docker compose build --no-cache app`.

Telegram allows only one polling connection per bot token, so make sure the bot is not running in two places at once.

## Database changes

`db/schema.sql` is the full current schema for a fresh database. Changes for databases that already exist live in `db/migrations/` and are applied manually, in order.

## Project layout

```
main.py            entry point (pool, bot, dispatcher, scheduler, polling)
config.py          environment configuration
scraper.py         thin async wrapper around productspy
scheduler.py       periodic price checks and notifications
bot/handlers/      command and callback handlers
bot/states.py      FSM state groups
bot/keyboards.py   inline keyboards
bot/middlewares.py database pool injection
db/                connection pool, SQL queries, schema and migrations
```
