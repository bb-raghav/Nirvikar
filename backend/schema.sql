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

ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(32) NOT NULL DEFAULT 'consumer';
ALTER TABLE users ADD COLUMN IF NOT EXISTS organisation_name VARCHAR(255);
ALTER TABLE users ADD COLUMN IF NOT EXISTS location VARCHAR(255);

CREATE TABLE IF NOT EXISTS product_searches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    product_name VARCHAR(255),
    barcode VARCHAR(64),
    product_data JSONB,
    searched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_product_searches_barcode ON product_searches(barcode);

CREATE TABLE IF NOT EXISTS trustified_products (
    slug VARCHAR(255) PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    brand VARCHAR(255) NOT NULL DEFAULT '',
    product_data JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_trustified_products_name ON trustified_products(name);

CREATE TABLE IF NOT EXISTS government_schemes (
    id VARCHAR(120) PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    category VARCHAR(120) NOT NULL,
    benefit TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    documents TEXT NOT NULL,
    deadline TEXT NOT NULL,
    url VARCHAR(1000) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_government_schemes_category ON government_schemes(category);

CREATE TABLE IF NOT EXISTS complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    category VARCHAR(120) NOT NULL,
    product_name VARCHAR(255),
    description TEXT NOT NULL,
    location VARCHAR(255),
    purchase_date VARCHAR(64),
    extracted_details JSONB,
    messages JSONB NOT NULL DEFAULT '[]'::jsonb,
    complaint_draft TEXT,
    status VARCHAR(32) NOT NULL DEFAULT 'draft_ready',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS food_listings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    donor_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    food_name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    quantity NUMERIC(12,3) NOT NULL CHECK (quantity > 0),
    unit VARCHAR(40) NOT NULL,
    prepared_at TIMESTAMPTZ,
    safe_until TIMESTAMPTZ,
    storage_condition VARCHAR(500),
    stream VARCHAR(12) NOT NULL CHECK (stream IN ('EDIBLE','WASTE')),
    status VARCHAR(24) NOT NULL CHECK (status IN ('AVAILABLE','CLAIMED','PICKED_UP','RECOVERED','EXPIRED','CANCELLED','REQUIRES_REVIEW')),
    pickup_location VARCHAR(500) NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    image_url VARCHAR(1000),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_food_listings_market ON food_listings(stream, status, safe_until);
CREATE INDEX IF NOT EXISTS ix_food_listings_donor ON food_listings(donor_id, created_at DESC);

CREATE TABLE IF NOT EXISTS food_claims (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    listing_id UUID NOT NULL UNIQUE REFERENCES food_listings(id) ON DELETE CASCADE,
    claimant_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    claimed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status VARCHAR(24) NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_food_claims_claimant ON food_claims(claimant_id, claimed_at);

CREATE TABLE IF NOT EXISTS food_pickup_verifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    claim_id UUID NOT NULL UNIQUE REFERENCES food_claims(id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    verified_at TIMESTAMPTZ,
    status VARCHAR(24) NOT NULL DEFAULT 'ISSUED'
);
