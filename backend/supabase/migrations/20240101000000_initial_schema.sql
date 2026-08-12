-- Initial schema for SunStore AI
-- Run this migration to create the required tables

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255),
    is_demo BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Inventory table
CREATE TABLE IF NOT EXISTS inventory (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    item_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    brand VARCHAR(100),
    category VARCHAR(100),
    price DECIMAL(10, 2) NOT NULL,
    quantity_in_stock INTEGER NOT NULL DEFAULT 0,
    stock INTEGER GENERATED ALWAYS AS (quantity_in_stock) STORED,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    item_name VARCHAR(255) NOT NULL,
    item_id UUID REFERENCES inventory(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    customer_name VARCHAR(255) NOT NULL,
    transaction_type VARCHAR(50) DEFAULT 'purchase',
    status VARCHAR(50) DEFAULT 'completed',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_inventory_name ON inventory(name);
CREATE INDEX IF NOT EXISTS idx_inventory_item_id ON inventory(item_id);
CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_created_at ON transactions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_customer_name ON transactions(customer_name);

-- Row Level Security (RLS)
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory ENABLE ROW LEVEL SECURITY;
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;

-- Policies
-- Users can read their own data
CREATE POLICY "Users can read own data" ON users
    FOR SELECT USING (auth.uid() = id);

-- Users can update their own data
CREATE POLICY "Users can update own data" ON users
    FOR UPDATE USING (auth.uid() = id);

-- Public read access to inventory
CREATE POLICY "Public read inventory" ON inventory
    FOR SELECT USING (true);

-- Authenticated users can read transactions
CREATE POLICY "Authenticated read transactions" ON transactions
    FOR SELECT USING (auth.role() = 'authenticated');

-- Service role can do everything
CREATE POLICY "Service role full access" ON users
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role full access" ON inventory
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role full access" ON transactions
    FOR ALL USING (auth.role() = 'service_role');

-- Seed initial inventory data
INSERT INTO inventory (item_id, name, description, brand, category, price, quantity_in_stock) VALUES
('SG001', 'Aviator', 'classic pilot metal frame', 'Ray-Ban', 'Classic', 80.00, 23),
('SG002', 'Round', 'retro circular acetate frame', 'Ray-Ban', 'Classic', 120.00, 8),
('SG003', 'Wayfarer', 'bold trapezoidal plastic frame', 'Ray-Ban', 'Classic', 95.00, 15),
('SG004', 'Classic', 'minimalist round metal frame', 'Ray-Ban', 'Modern', 60.00, 10),
('SG005', 'Cat-Eye', 'vintage upswept angular frame', 'Prada', 'Luxury', 110.00, 12),
('SG006', 'Oversized', 'large square glamour frame', 'Gucci', 'Luxury', 150.00, 6),
('SG007', 'Sport', 'wrap-around athletic frame', 'Oakley', 'Sport', 85.00, 18),
('SG008', 'Moon', 'slim oval futuristic frame', 'Oliver Peoples', 'Modern', 130.00, 9),
('SG009', 'Clubmaster', 'browline half-rim retro frame', 'Ray-Ban', 'Retro', 100.00, 14),
('SG010', 'Shield', 'single-lens panoramic sporty frame', 'Oakley', 'Sport', 175.00, 7)
ON CONFLICT (item_id) DO NOTHING;

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_inventory_updated_at
    BEFORE UPDATE ON inventory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();