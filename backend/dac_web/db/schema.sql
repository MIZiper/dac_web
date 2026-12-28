-- Deprecated: publication/review status is owned by the external RDB system.
-- Kept only for existing databases; new code does not read or write this table.
DO $$
BEGIN
    CREATE TYPE PubStatus AS ENUM ('Registered', 'Approved', 'Rejected', 'Deleted');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END
$$;

CREATE TABLE IF NOT EXISTS nodes (
    id UUID PRIMARY KEY DEFAULT uuidv7(), -- Require PostgreSQL 18+, for native uuid v7 support
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    content JSONB DEFAULT '{}',
    creator_signature VARCHAR(255),
    user_id VARCHAR(255),
    valid BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS node_updated_at_trigger ON nodes;
CREATE TRIGGER node_updated_at_trigger
BEFORE UPDATE ON nodes
FOR EACH ROW
EXECUTE FUNCTION update_updated_at();

CREATE TABLE IF NOT EXISTS histories (
    node_id UUID NOT NULL,
    inherit_from_id UUID NOT NULL,
    FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE CASCADE,
    FOREIGN KEY (inherit_from_id) REFERENCES nodes(id) ON DELETE CASCADE
);

-- Deprecated: see PubStatus above.
CREATE TABLE IF NOT EXISTS publishes (
    id UUID PRIMARY KEY DEFAULT uuidv7(),
    title VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status PubStatus, -- Registered, Approved, Rejected, Deleted
    node_id UUID NOT NULL,
    user_id VARCHAR(255),
    FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_nodes_valid_created ON nodes(valid, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_nodes_content_title ON nodes((content->'dac_web'->>'title'));
