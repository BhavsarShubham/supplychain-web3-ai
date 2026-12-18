-- =============================================================================
-- SupplyChain Tracking Platform - PostgreSQL Schema
-- Matches Django ORM models for direct pgAdmin inspection or standalone setup.
-- =============================================================================

-- Enable UUID generation if needed for audit/session identifiers
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- -----------------------------------------------------------------------------
-- 1. Users (Wallet-authenticated participants via EIP-4361 SIWE)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS auth_users (
    id BIGSERIAL PRIMARY KEY,
    wallet_address VARCHAR(42) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL DEFAULT 'CUSTOMER'
        CHECK (role IN ('ADMIN', 'MANUFACTURER', 'DISTRIBUTOR', 'RETAILER', 'CUSTOMER')),
    display_name VARCHAR(120) NOT NULL DEFAULT '',
    organization VARCHAR(150) NOT NULL DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_staff BOOLEAN NOT NULL DEFAULT FALSE,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    last_login TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_auth_users_wallet ON auth_users (wallet_address);
CREATE INDEX IF NOT EXISTS idx_auth_users_role ON auth_users (role);

-- -----------------------------------------------------------------------------
-- 2. SIWE Nonces (One-time use + expiry for replay attack prevention)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS auth_siwe_nonces (
    id BIGSERIAL PRIMARY KEY,
    wallet_address VARCHAR(42) NOT NULL,
    nonce VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    used BOOLEAN NOT NULL DEFAULT FALSE,
    used_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_siwe_nonces_wallet_used ON auth_siwe_nonces (wallet_address, used);
CREATE INDEX IF NOT EXISTS idx_siwe_nonces_expires_at ON auth_siwe_nonces (expires_at);

-- -----------------------------------------------------------------------------
-- 3. Products (Indexed from SupplyChainTracker.ProductCreated / State)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products_product (
    id BIGSERIAL PRIMARY KEY,
    onchain_id BIGINT NOT NULL UNIQUE,
    sku VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    batch_number VARCHAR(100) NOT NULL,
    manufacturer_address VARCHAR(42) NOT NULL,
    current_owner_address VARCHAR(42) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'MANUFACTURED'
        CHECK (status IN ('MANUFACTURED', 'SHIPPED', 'IN_TRANSIT', 'DELIVERED')),
    origin_location VARCHAR(200) NOT NULL DEFAULT '',
    current_location VARCHAR(200) NOT NULL DEFAULT '',
    metadata_uri TEXT NOT NULL DEFAULT '',
    tx_hash VARCHAR(66) NOT NULL,
    block_number BIGINT NOT NULL DEFAULT 0,
    onchain_created_at TIMESTAMPTZ NOT NULL,
    onchain_updated_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_onchain_id ON products_product (onchain_id);
CREATE INDEX IF NOT EXISTS idx_products_sku ON products_product (sku);
CREATE INDEX IF NOT EXISTS idx_products_status ON products_product (status);
CREATE INDEX IF NOT EXISTS idx_products_manufacturer ON products_product (manufacturer_address);
CREATE INDEX IF NOT EXISTS idx_products_current_owner ON products_product (current_owner_address);
CREATE INDEX IF NOT EXISTS idx_products_updated_at ON products_product (onchain_updated_at DESC);

-- -----------------------------------------------------------------------------
-- 4. Status History Events (Idempotent indexing via unique tx_hash + log_index)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products_status_event (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES products_product(id) ON DELETE CASCADE,
    old_status VARCHAR(20) NOT NULL
        CHECK (old_status IN ('MANUFACTURED', 'SHIPPED', 'IN_TRANSIT', 'DELIVERED')),
    new_status VARCHAR(20) NOT NULL
        CHECK (new_status IN ('MANUFACTURED', 'SHIPPED', 'IN_TRANSIT', 'DELIVERED')),
    updated_by_address VARCHAR(42) NOT NULL,
    location VARCHAR(200) NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    tx_hash VARCHAR(66) NOT NULL,
    block_number BIGINT NOT NULL,
    log_index INTEGER NOT NULL,
    event_timestamp TIMESTAMPTZ NOT NULL,
    is_anomalous BOOLEAN NOT NULL DEFAULT FALSE,
    anomaly_score DOUBLE PRECISION NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_status_event_tx_log UNIQUE (tx_hash, log_index)
);

CREATE INDEX IF NOT EXISTS idx_status_event_product_ts ON products_status_event (product_id, event_timestamp ASC);
CREATE INDEX IF NOT EXISTS idx_status_event_updated_by ON products_status_event (updated_by_address);
CREATE INDEX IF NOT EXISTS idx_status_event_anomalous ON products_status_event (is_anomalous) WHERE is_anomalous = TRUE;

-- -----------------------------------------------------------------------------
-- 5. Ownership / Custody Transfers
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products_custody_transfer (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES products_product(id) ON DELETE CASCADE,
    from_address VARCHAR(42) NOT NULL,
    to_address VARCHAR(42) NOT NULL,
    location VARCHAR(200) NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    tx_hash VARCHAR(66) NOT NULL,
    block_number BIGINT NOT NULL,
    log_index INTEGER NOT NULL,
    event_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_custody_transfer_tx_log UNIQUE (tx_hash, log_index)
);

CREATE INDEX IF NOT EXISTS idx_custody_product_ts ON products_custody_transfer (product_id, event_timestamp ASC);
CREATE INDEX IF NOT EXISTS idx_custody_from ON products_custody_transfer (from_address);
CREATE INDEX IF NOT EXISTS idx_custody_to ON products_custody_transfer (to_address);

-- -----------------------------------------------------------------------------
-- 6. Blockchain Indexer Cursor (Tracks last synced block per contract)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS indexer_checkpoint (
    id BIGSERIAL PRIMARY KEY,
    contract_address VARCHAR(42) NOT NULL UNIQUE,
    chain_id BIGINT NOT NULL DEFAULT 31337,
    last_indexed_block BIGINT NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 7. AI Insight Audit Log (Stores cached/audited AI predictions)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ai_insight_log (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT NULL REFERENCES products_product(id) ON DELETE SET NULL,
    insight_type VARCHAR(30) NOT NULL
        CHECK (insight_type IN ('DEMAND_FORECAST', 'DELAY_PREDICTION', 'ANOMALY_DETECTION')),
    input_payload JSONB NOT NULL,
    prediction_output JSONB NOT NULL,
    model_version VARCHAR(50) NOT NULL DEFAULT 'v1.0.0',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_insight_type_created ON ai_insight_log (insight_type, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_insight_product ON ai_insight_log (product_id);
