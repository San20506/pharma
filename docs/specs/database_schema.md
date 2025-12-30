# Pharma AI - Database Schema

> PostgreSQL 15+ database schema for pharmaceutical quality monitoring

---

## Schema Overview

```mermaid
erDiagram
    organizations ||--o{ users : has
    organizations ||--o{ products : owns
    products ||--o{ batches : contains
    batches ||--o{ detection_results : analyzed_by
    batches ||--o{ quality_metrics : has
    users ||--o{ audit_logs : creates
    batches ||--o{ batch_alerts : triggers
    
    organizations {
        uuid id PK
        varchar name
        varchar tier
        jsonb settings
        timestamp created_at
    }
    
    users {
        uuid id PK
        uuid organization_id FK
        varchar email
        varchar role
        boolean is_active
    }
    
    products {
        uuid id PK
        uuid organization_id FK
        varchar name
        varchar sku
    }
    
    batches {
        uuid id PK
        uuid product_id FK
        varchar batch_number
        varchar status
        float quality_score
    }
```

---

## Tables

### 1. Organizations

```sql
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    tier VARCHAR(50) NOT NULL DEFAULT 'standard',
    domain VARCHAR(255),
    settings JSONB DEFAULT '{}',
    api_key_hash VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE UNIQUE INDEX idx_organizations_domain ON organizations(domain) WHERE domain IS NOT NULL;
CREATE INDEX idx_organizations_tier ON organizations(tier);

-- Tier values: 'free', 'standard', 'enterprise'
```

### 2. Users

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    role VARCHAR(50) NOT NULL DEFAULT 'viewer',
    is_active BOOLEAN DEFAULT TRUE,
    mfa_enabled BOOLEAN DEFAULT FALSE,
    mfa_secret VARCHAR(255),
    last_login TIMESTAMPTZ,
    password_changed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(organization_id, email)
);

-- Indexes
CREATE INDEX idx_users_organization ON users(organization_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

-- Role values: 'viewer', 'operator', 'analyst', 'admin', 'super_admin'
```

### 3. Products

```sql
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(100),
    category VARCHAR(100),
    description TEXT,
    specifications JSONB DEFAULT '{}',
    regulatory_info JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_products_organization ON products(organization_id);
CREATE INDEX idx_products_sku ON products(organization_id, sku);
CREATE INDEX idx_products_category ON products(category);
```

### 4. Batches

```sql
CREATE TABLE batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    batch_number VARCHAR(100) NOT NULL,
    manufacturing_date DATE NOT NULL,
    expiry_date DATE NOT NULL,
    quantity INTEGER,
    unit VARCHAR(50),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    quality_score DECIMAL(5,2),
    notes TEXT,
    metadata JSONB DEFAULT '{}',
    created_by UUID REFERENCES users(id),
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_batches_product ON batches(product_id);
CREATE INDEX idx_batches_status ON batches(status);
CREATE INDEX idx_batches_quality_score ON batches(quality_score);
CREATE INDEX idx_batches_created_at ON batches(created_at DESC);
CREATE UNIQUE INDEX idx_batches_number ON batches(product_id, batch_number);

-- Status values: 'pending', 'processing', 'approved', 'rejected', 'quarantine'
```

### 5. Detection Results

```sql
CREATE TABLE detection_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID REFERENCES batches(id) ON DELETE SET NULL,
    organization_id UUID NOT NULL REFERENCES organizations(id),
    image_url VARCHAR(500),
    image_hash VARCHAR(64),
    classification VARCHAR(50) NOT NULL,
    confidence DECIMAL(5,4) NOT NULL,
    details JSONB DEFAULT '{}',
    model_version VARCHAR(50),
    processing_time_ms INTEGER,
    processed_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_detection_batch ON detection_results(batch_id);
CREATE INDEX idx_detection_organization ON detection_results(organization_id);
CREATE INDEX idx_detection_classification ON detection_results(classification);
CREATE INDEX idx_detection_confidence ON detection_results(confidence);
CREATE INDEX idx_detection_processed_at ON detection_results(processed_at DESC);

-- Classification values: 'authentic', 'counterfeit', 'damaged', 'unknown'
```

### 6. Quality Metrics

```sql
CREATE TABLE quality_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    metric_name VARCHAR(100) NOT NULL,
    value DECIMAL(15,5) NOT NULL,
    unit VARCHAR(50),
    threshold_min DECIMAL(15,5),
    threshold_max DECIMAL(15,5),
    is_anomaly BOOLEAN DEFAULT FALSE,
    anomaly_score DECIMAL(5,4),
    source VARCHAR(100),
    recorded_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_quality_batch ON quality_metrics(batch_id);
CREATE INDEX idx_quality_metric_name ON quality_metrics(metric_name);
CREATE INDEX idx_quality_is_anomaly ON quality_metrics(is_anomaly) WHERE is_anomaly = TRUE;
CREATE INDEX idx_quality_recorded_at ON quality_metrics(recorded_at DESC);
```

### 7. Batch Alerts

```sql
CREATE TABLE batch_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT,
    details JSONB DEFAULT '{}',
    is_acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_by UUID REFERENCES users(id),
    acknowledged_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_alerts_batch ON batch_alerts(batch_id);
CREATE INDEX idx_alerts_severity ON batch_alerts(severity);
CREATE INDEX idx_alerts_acknowledged ON batch_alerts(is_acknowledged);
CREATE INDEX idx_alerts_created_at ON batch_alerts(created_at DESC);

-- Severity values: 'info', 'warning', 'error', 'critical'
```

### 8. Reports

```sql
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    report_type VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    format VARCHAR(20) NOT NULL DEFAULT 'pdf',
    from_date DATE NOT NULL,
    to_date DATE NOT NULL,
    parameters JSONB DEFAULT '{}',
    file_url VARCHAR(500),
    file_size_bytes BIGINT,
    generated_by UUID REFERENCES users(id),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_reports_organization ON reports(organization_id);
CREATE INDEX idx_reports_type ON reports(report_type);
CREATE INDEX idx_reports_status ON reports(status);
CREATE INDEX idx_reports_created_at ON reports(created_at DESC);

-- Report types: 'compliance', 'quality', 'detection', 'audit'
-- Status values: 'pending', 'generating', 'completed', 'failed'
```

### 9. Audit Logs

```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id),
    user_id UUID REFERENCES users(id),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id UUID,
    ip_address INET,
    user_agent TEXT,
    changes JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_audit_organization ON audit_logs(organization_id);
CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_audit_created_at ON audit_logs(created_at DESC);

-- Partitioning by month for performance
-- CREATE TABLE audit_logs_2025_01 PARTITION OF audit_logs
--     FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
```

### 10. Detection Jobs (for batch processing)

```sql
CREATE TABLE detection_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id),
    status VARCHAR(50) NOT NULL DEFAULT 'queued',
    total_images INTEGER NOT NULL DEFAULT 0,
    processed_images INTEGER NOT NULL DEFAULT 0,
    failed_images INTEGER NOT NULL DEFAULT 0,
    callback_url VARCHAR(500),
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_jobs_organization ON detection_jobs(organization_id);
CREATE INDEX idx_jobs_status ON detection_jobs(status);
CREATE INDEX idx_jobs_created_at ON detection_jobs(created_at DESC);

-- Status values: 'queued', 'processing', 'completed', 'failed', 'cancelled'
```

---

## Functions & Triggers

### Auto-update `updated_at`

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to tables
CREATE TRIGGER update_organizations_updated_at
    BEFORE UPDATE ON organizations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_products_updated_at
    BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_batches_updated_at
    BEFORE UPDATE ON batches
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
```

### Calculate Batch Quality Score

```sql
CREATE OR REPLACE FUNCTION calculate_batch_quality_score(p_batch_id UUID)
RETURNS DECIMAL AS $$
DECLARE
    v_score DECIMAL;
BEGIN
    SELECT 
        CASE 
            WHEN COUNT(*) = 0 THEN 100.0
            ELSE 100.0 - (SUM(CASE WHEN is_anomaly THEN 1 ELSE 0 END)::DECIMAL / COUNT(*) * 100)
        END
    INTO v_score
    FROM quality_metrics
    WHERE batch_id = p_batch_id;
    
    RETURN ROUND(v_score, 2);
END;
$$ LANGUAGE plpgsql;
```

### Create Audit Log Entry

```sql
CREATE OR REPLACE FUNCTION create_audit_log(
    p_org_id UUID,
    p_user_id UUID,
    p_action VARCHAR,
    p_resource_type VARCHAR,
    p_resource_id UUID,
    p_changes JSONB DEFAULT '{}'
)
RETURNS UUID AS $$
DECLARE
    v_log_id UUID;
BEGIN
    INSERT INTO audit_logs (organization_id, user_id, action, resource_type, resource_id, changes)
    VALUES (p_org_id, p_user_id, p_action, p_resource_type, p_resource_id, p_changes)
    RETURNING id INTO v_log_id;
    
    RETURN v_log_id;
END;
$$ LANGUAGE plpgsql;
```

---

## Indexes Summary

| Table | Index | Columns | Type |
|-------|-------|---------|------|
| organizations | idx_organizations_domain | domain | UNIQUE (partial) |
| users | idx_users_email | email | B-tree |
| batches | idx_batches_number | product_id, batch_number | UNIQUE |
| batches | idx_batches_status | status | B-tree |
| detection_results | idx_detection_classification | classification | B-tree |
| quality_metrics | idx_quality_is_anomaly | is_anomaly | Partial (WHERE TRUE) |
| audit_logs | idx_audit_created_at | created_at DESC | B-tree |

---

## Partitioning Strategy

For high-volume tables, use PostgreSQL partitioning:

```sql
-- Detection Results by month
CREATE TABLE detection_results (
    -- columns...
) PARTITION BY RANGE (processed_at);

-- Audit Logs by month
CREATE TABLE audit_logs (
    -- columns...
) PARTITION BY RANGE (created_at);

-- Quality Metrics by month  
CREATE TABLE quality_metrics (
    -- columns...
) PARTITION BY RANGE (recorded_at);
```

---

## Sample Queries

### Get Batch with Quality Status

```sql
SELECT 
    b.id,
    b.batch_number,
    b.status,
    b.quality_score,
    p.name AS product_name,
    COUNT(qm.id) AS total_metrics,
    COUNT(qm.id) FILTER (WHERE qm.is_anomaly) AS anomaly_count
FROM batches b
JOIN products p ON p.id = b.product_id
LEFT JOIN quality_metrics qm ON qm.batch_id = b.id
WHERE b.product_id = $1
GROUP BY b.id, p.name
ORDER BY b.created_at DESC;
```

### Detection Statistics by Classification

```sql
SELECT 
    classification,
    COUNT(*) AS total,
    AVG(confidence) AS avg_confidence,
    DATE_TRUNC('day', processed_at) AS date
FROM detection_results
WHERE organization_id = $1
    AND processed_at >= NOW() - INTERVAL '30 days'
GROUP BY classification, DATE_TRUNC('day', processed_at)
ORDER BY date DESC, classification;
```
