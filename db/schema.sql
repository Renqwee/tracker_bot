-- tracker: full schema for a fresh database.
-- Run once against an empty database: psql -f db/schema.sql

CREATE TYPE condition_type AS ENUM (
    'any_change',
    'price_dropped',
    'target_reached',
    'stock_change'
);

CREATE TABLE users (
    id          BIGSERIAL PRIMARY KEY,
    telegram_id BIGINT NOT NULL UNIQUE,
    is_new      BOOLEAN NOT NULL DEFAULT true,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE products (
    id            BIGSERIAL PRIMARY KEY,
    url           TEXT NOT NULL UNIQUE,
    site_name     TEXT,
    product_name  TEXT,
    current_price NUMERIC(10, 2),
    last_price    NUMERIC(10, 2),
    list_price    NUMERIC(10, 2),
    in_stock      BOOLEAN,
    last_checked  TIMESTAMPTZ
);

CREATE TABLE trackings (
    id             BIGSERIAL PRIMARY KEY,
    user_id        BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id     BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    condition_type condition_type NOT NULL,
    target_price   NUMERIC(10, 2),
    is_active      BOOLEAN NOT NULL DEFAULT true,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, product_id)
);

CREATE TABLE alerts_log (
    id          BIGSERIAL PRIMARY KEY,
    tracking_id BIGINT NOT NULL REFERENCES trackings(id) ON DELETE CASCADE,
    old_value   TEXT,
    new_value   TEXT,
    sent_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE feedback (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message    TEXT NOT NULL,
    rating     SMALLINT CHECK (rating BETWEEN 1 AND 5),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_trackings_product_id ON trackings(product_id);
CREATE INDEX idx_trackings_user_id ON trackings(user_id);
CREATE INDEX idx_trackings_active ON trackings(is_active) WHERE is_active = true;
CREATE INDEX idx_alerts_log_tracking_id ON alerts_log(tracking_id);
CREATE INDEX idx_feedback_user_id ON feedback(user_id);
