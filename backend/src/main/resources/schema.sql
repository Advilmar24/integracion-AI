CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(40) NOT NULL,
    price INTEGER NOT NULL CONSTRAINT ck_products_price_positive CHECK (price > 0),
    stock INTEGER NOT NULL CONSTRAINT ck_products_stock_non_negative CHECK (stock >= 0),
    min_stock INTEGER NOT NULL DEFAULT 5 CONSTRAINT ck_products_min_stock_non_negative CHECK (min_stock >= 0),
    active BOOLEAN NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS sales (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    total INTEGER NOT NULL CONSTRAINT ck_sales_total_positive CHECK (total > 0),
    payment_method VARCHAR(20) NOT NULL
        CONSTRAINT ck_sales_payment_method CHECK (payment_method IN ('efectivo','tarjeta','transferencia'))
);
CREATE TABLE IF NOT EXISTS sale_items (
    id SERIAL PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales (id),
    product_id INTEGER NOT NULL REFERENCES products (id),
    quantity INTEGER NOT NULL CONSTRAINT ck_sale_items_quantity_positive CHECK (quantity > 0),
    unit_price INTEGER NOT NULL,
    subtotal INTEGER NOT NULL
);
