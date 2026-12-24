CREATE TABLE IF NOT EXISTS app_users (
 id BIGSERIAL PRIMARY KEY, email VARCHAR(255) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL, role VARCHAR(24) NOT NULL CHECK(role IN ('CUSTOMER','ADMIN'))
);
CREATE TABLE IF NOT EXISTS products (
 id BIGSERIAL PRIMARY KEY, name VARCHAR(160) NOT NULL, description VARCHAR(1000) NOT NULL,
 price NUMERIC(12,2) NOT NULL CHECK(price>0), stock INTEGER NOT NULL CHECK(stock>=0),
 active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS idx_product_active ON products(active);
CREATE TABLE IF NOT EXISTS purchase_orders (
 id BIGSERIAL PRIMARY KEY, customer_id BIGINT NOT NULL REFERENCES app_users(id),
 status VARCHAR(24) NOT NULL, total NUMERIC(14,2) NOT NULL CHECK(total>=0), created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_orders_customer_created ON purchase_orders(customer_id,created_at);
CREATE TABLE IF NOT EXISTS order_items (
 id BIGSERIAL PRIMARY KEY, order_id BIGINT NOT NULL REFERENCES purchase_orders(id),
 product_id BIGINT NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL CHECK(quantity>0),
 unit_price NUMERIC(12,2) NOT NULL CHECK(unit_price>0)
);
CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);
CREATE TABLE IF NOT EXISTS outbox_events (
 id UUID PRIMARY KEY, order_id BIGINT NOT NULL REFERENCES purchase_orders(id),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), published_at TIMESTAMPTZ, attempts INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_outbox_pending ON outbox_events(published_at,created_at);
CREATE TABLE IF NOT EXISTS consumed_events (id UUID PRIMARY KEY, processed_at TIMESTAMPTZ NOT NULL DEFAULT now());
