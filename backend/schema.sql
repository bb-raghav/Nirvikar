-- NIRVIKAR Supabase PostgreSQL Schema
-- Optional: SQLAlchemy creates these tables automatically on startup when SUPABASE_DB_URL is set.
-- You can also execute this script directly in the Supabase SQL Editor.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(120),
    email VARCHAR(255) UNIQUE,
    preferred_language VARCHAR(16) NOT NULL DEFAULT 'en-IN',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS product_searches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    product_name VARCHAR(255),
    barcode VARCHAR(64),
    product_data JSONB,
    searched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_product_searches_barcode ON product_searches(barcode);

CREATE TABLE IF NOT EXISTS complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    category VARCHAR(120) NOT NULL,
    product_name VARCHAR(255),
    description TEXT NOT NULL,
    location VARCHAR(255),
    purchase_date VARCHAR(64),
    extracted_details JSONB,
    complaint_draft TEXT,
    status VARCHAR(32) NOT NULL DEFAULT 'draft_ready',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
