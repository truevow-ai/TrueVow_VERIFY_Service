# VERIFY Service Database Architecture

**Date:** January 23, 2026  
**Status:** ✅ **UPDATED TO USE SAAS ADMIN DATABASE**

---

## 🎯 **DATABASE DECISION**

The VERIFY service **uses the SaaS Admin database** instead of a separate database.

### **Rationale:**
1. **Hub-and-Spoke Architecture:** SaaS Admin (Hub) manages centralized data
2. **Simplified Operations:** One database to manage instead of multiple
3. **Consistency:** All centralized services use the same database
4. **Public Verification:** Certificates still publicly accessible via API

---

## 📊 **DATABASE STRUCTURE**

### **Database:** SaaS Admin Database
- **Connection:** Uses `SAAS_ADMIN_DATABASE_URL` or `DATABASE_URL`
- **Schema:** `verify` (within SaaS Admin database)
- **Table:** `blockchain_certificates`

### **Schema Design:**
```sql
CREATE SCHEMA IF NOT EXISTS verify;

CREATE TABLE verify.blockchain_certificates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id VARCHAR(255) NOT NULL,
    interaction_type VARCHAR(100) NOT NULL,
    interaction_id VARCHAR(255) NOT NULL,
    hash_sha256 VARCHAR(64) NOT NULL UNIQUE,
    ots_proof_file BYTEA NOT NULL,
    certificate_ref VARCHAR(100) UNIQUE,
    interaction_ref VARCHAR(255),
    verification_url VARCHAR(500),
    bitcoin_block_height INTEGER,
    bitcoin_block_hash VARCHAR(64),
    status VARCHAR(50) DEFAULT 'pending_confirmation',
    timestamped_at TIMESTAMPTZ NOT NULL,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB
);

-- Indexes
CREATE INDEX idx_certificates_tenant_id ON verify.blockchain_certificates(tenant_id);
CREATE INDEX idx_certificates_interaction_type ON verify.blockchain_certificates(interaction_type);
CREATE INDEX idx_certificates_certificate_ref ON verify.blockchain_certificates(certificate_ref);
CREATE INDEX idx_certificates_status ON verify.blockchain_certificates(status);
CREATE INDEX idx_certificates_hash ON verify.blockchain_certificates(hash_sha256);
```

---

## 🔧 **CONFIGURATION**

### **Environment Variables:**
```bash
# Use SaaS Admin database URL
DATABASE_URL=postgresql+asyncpg://postgres:password@host:5432/postgres

# Or reference SAAS_ADMIN_DATABASE_URL if available
# DATABASE_URL=${SAAS_ADMIN_DATABASE_URL}
```

### **Connection Details:**
- **Database:** Same as SaaS Admin (typically `postgres`)
- **Schema:** `verify` (isolated within SaaS Admin DB)
- **Connection Pool:** Shared with SaaS Admin (if using same connection string)

---

## 🔐 **SECURITY & ACCESS**

### **Access Control:**
- **VERIFY Service:** Full read/write access to `verify` schema
- **SaaS Admin:** Can read/write for management purposes
- **Public API:** Read-only access via VERIFY service endpoints
- **Tenant Apps:** No direct database access (via SaaS Admin gateway)

### **Schema Isolation:**
- Certificates stored in `verify` schema (separate from other SaaS Admin tables)
- Clear separation of concerns
- Easy to manage permissions per schema

---

## 📈 **SCALING CONSIDERATIONS**

### **Current Design:**
- All certificates in one database (SaaS Admin)
- Schema-level isolation (`verify` schema)
- Indexed for fast lookups

### **Future Scaling Options:**
1. **Partitioning:** Partition by tenant_id or date if needed
2. **Read Replicas:** Use read replicas for public verification endpoints
3. **Separate Database:** Can migrate to separate database if scaling demands

---

## 🔄 **MIGRATION NOTES**

### **From Separate Database:**
- Changed from `verify_public` database to SaaS Admin database
- Changed schema from `verify_public` to `verify`
- Updated connection configuration
- No data migration needed (new service)

---

## ✅ **BENEFITS**

1. ✅ **Simplified Operations:** One database to manage
2. ✅ **Consistent Architecture:** Follows Hub-and-Spoke model
3. ✅ **Centralized Management:** SaaS Admin can manage certificates
4. ✅ **Public Access:** Still publicly verifiable via API
5. ✅ **Schema Isolation:** Clear separation within same database

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **IMPLEMENTED**
