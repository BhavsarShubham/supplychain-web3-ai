-- =============================================================================
-- SupplyChain Tracking Platform - Local Development Seed Data
-- Maps to default Anvil accounts #0-#4 for local testing.
-- DO NOT run in production.
-- =============================================================================

INSERT INTO auth_users (wallet_address, role, display_name, organization, is_active, is_staff, is_superuser)
VALUES
    ('0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266', 'ADMIN',        'Platform Admin',       'SupplyTrack Ops',       TRUE, TRUE,  TRUE),
    ('0x70997970c51812dc3a010c7d01b50e0d17dc79c8', 'MANUFACTURER', 'Apex BioLabs',         'Apex Manufacturing',    TRUE, FALSE, FALSE),
    ('0x3c44cdddb6a900fa2b585dd299e03d12fa4293bc', 'DISTRIBUTOR',  'GlobalFreight Hub',    'GlobalFreight Logistics',TRUE, FALSE, FALSE),
    ('0x90f79bf6eb2c4f870365e785982e1f101e93b906', 'RETAILER',     'MedCare Pharmacy',     'MedCare Retail',        TRUE, FALSE, FALSE),
    ('0x15d34aaf54267db7d7c367839aaf71a00a2c6a65', 'CUSTOMER',     'Alice Customer',       'End Consumer',          TRUE, FALSE, FALSE)
ON CONFLICT (wallet_address) DO NOTHING;

-- Sample indexed products (for UI/AI testing prior to live Anvil events)
INSERT INTO products_product (
    onchain_id, sku, name, batch_number,
    manufacturer_address, current_owner_address, status,
    origin_location, current_location, metadata_uri,
    tx_hash, block_number, onchain_created_at, onchain_updated_at
)
VALUES
    (
        1001, 'SKU-DEMO-001', 'Cold-Chain Insulin Pen', 'BATCH-2026-01',
        '0x70997970c51812dc3a010c7d01b50e0d17dc79c8',
        '0x3c44cdddb6a900fa2b585dd299e03d12fa4293bc',
        'IN_TRANSIT',
        'Boston, MA', 'Memphis Air Hub, TN', 'ipfs://demo-metadata-1',
        '0x1111111111111111111111111111111111111111111111111111111111111111', 1,
        NOW() - INTERVAL '3 days', NOW() - INTERVAL '1 day'
    ),
    (
        1002, 'SKU-DEMO-002', 'Smart Temperature Logger', 'BATCH-2026-02',
        '0x70997970c51812dc3a010c7d01b50e0d17dc79c8',
        '0x90f79bf6eb2c4f870365e785982e1f101e93b906',
        'DELIVERED',
        'Austin, TX', 'Chicago, IL', 'ipfs://demo-metadata-2',
        '0x2222222222222222222222222222222222222222222222222222222222222222', 2,
        NOW() - INTERVAL '6 days', NOW() - INTERVAL '2 days'
    )
ON CONFLICT (onchain_id) DO NOTHING;

INSERT INTO products_status_event (
    product_id, old_status, new_status, updated_by_address, location, note,
    tx_hash, block_number, log_index, event_timestamp, is_anomalous, anomaly_score
)
SELECT
    p.id, 'MANUFACTURED', 'MANUFACTURED',
    '0x70997970c51812dc3a010c7d01b50e0d17dc79c8',
    'Boston, MA', 'Product manufactured and registered on-chain',
    '0x1111111111111111111111111111111111111111111111111111111111111111', 1, 1,
    NOW() - INTERVAL '3 days', FALSE, 0.05
FROM products_product p WHERE p.onchain_id = 1001
ON CONFLICT (tx_hash, log_index) DO NOTHING;

INSERT INTO products_status_event (
    product_id, old_status, new_status, updated_by_address, location, note,
    tx_hash, block_number, log_index, event_timestamp, is_anomalous, anomaly_score
)
SELECT
    p.id, 'MANUFACTURED', 'SHIPPED',
    '0x70997970c51812dc3a010c7d01b50e0d17dc79c8',
    'Boston Logistics Dock', 'Dispatched to distributor',
    '0x1111111111111111111111111111111111111111111111111111111111111112', 2, 0,
    NOW() - INTERVAL '2 days', FALSE, 0.08
FROM products_product p WHERE p.onchain_id = 1001
ON CONFLICT (tx_hash, log_index) DO NOTHING;

INSERT INTO products_custody_transfer (
    product_id, from_address, to_address, location, note,
    tx_hash, block_number, log_index, event_timestamp
)
SELECT
    p.id,
    '0x70997970c51812dc3a010c7d01b50e0d17dc79c8',
    '0x3c44cdddb6a900fa2b585dd299e03d12fa4293bc',
    'Memphis Air Hub, TN', 'Custody transferred to GlobalFreight Hub',
    '0x1111111111111111111111111111111111111111111111111111111111111113', 3, 0,
    NOW() - INTERVAL '1 day'
FROM products_product p WHERE p.onchain_id = 1001
ON CONFLICT (tx_hash, log_index) DO NOTHING;
