# VERIFY Service Database Architecture - Comparative Analysis

**Date:** January 23, 2026  
**Purpose:** Enterprise-grade architectural decision analysis  
**Status:** 📊 **ANALYSIS COMPLETE**

---

## 🎯 **EXECUTIVE SUMMARY**

This document analyzes two database architecture approaches for the VERIFY service:
1. **Centralized Database** (SaaS Admin database)
2. **Per-Tenant Databases** (same pattern as INTAKE/DRAFT)

**Recommendation:** **Per-Tenant Databases** with optional lightweight lookup table in SaaS Admin for public verification.

---

## 📊 **APPROACH 1: CENTRALIZED DATABASE (SaaS Admin)**

### **Architecture:**
```
SaaS Admin Database
└── verify schema
    └── blockchain_certificates table
        ├── tenant_id (indexed)
        ├── certificate_ref (unique)
        └── (all certificate data)
```

### **✅ Advantages:**

1. **Simplified Operations**
   - ✅ One database to manage
   - ✅ Single migration path
   - ✅ Easier backup/restore strategy
   - ✅ Centralized monitoring

2. **Public Verification**
   - ✅ Direct lookup by certificate_ref (no tenant routing needed)
   - ✅ Simple query: `SELECT * FROM verify.blockchain_certificates WHERE certificate_ref = ?`
   - ✅ No tenant extraction logic required

3. **Cross-Tenant Analytics**
   - ✅ Easy to aggregate across all tenants
   - ✅ Global certificate statistics
   - ✅ Compliance reporting across all firms

4. **Cost Efficiency**
   - ✅ Lower infrastructure costs (one database)
   - ✅ Better connection pool utilization
   - ✅ Reduced operational overhead

5. **Industry Pattern**
   - ✅ Matches SETTLE/CONNECT pattern (centralized)
   - ✅ Common for "public" data that needs global access

### **❌ Disadvantages:**

1. **Data Isolation**
   - ❌ Logical isolation only (tenant_id column)
   - ❌ Risk of cross-tenant data leaks if filters missed
   - ❌ Harder to prove physical isolation for compliance

2. **Compliance Concerns**
   - ❌ Doesn't match INTAKE/DRAFT pattern (per-tenant)
   - ❌ May not meet bar compliance requirements for physical isolation
   - ❌ Subpoena response more complex (need to extract from shared DB)

3. **Scalability**
   - ❌ Single point of failure
   - ❌ All tenants compete for same resources
   - ❌ Noisy neighbor problem (one tenant's load affects all)

4. **Customer Access**
   - ❌ More complex queries (always need tenant_id filter)
   - ❌ Tenant must be extracted from request context
   - ❌ Harder to implement tenant-level backups

5. **Architecture Inconsistency**
   - ❌ Different pattern from INTAKE/DRAFT (per-tenant)
   - ❌ Mixed patterns increase cognitive load
   - ❌ Inconsistent with "zero-knowledge" architecture claim

---

## 📊 **APPROACH 2: PER-TENANT DATABASES**

### **Architecture:**
```
Per-Tenant Databases
├── intake_oakwood_law
│   └── verify schema
│       └── blockchain_certificates
├── intake_smith_firm
│   └── verify schema
│       └── blockchain_certificates
└── intake_jones_law
    └── verify schema
        └── blockchain_certificates
```

### **✅ Advantages:**

1. **Data Isolation & Compliance**
   - ✅ Physical isolation per tenant (compliance requirement)
   - ✅ Matches INTAKE/DRAFT pattern (architectural consistency)
   - ✅ Easier subpoena response (isolate one tenant's database)
   - ✅ Verifiable "zero-knowledge" architecture

2. **Customer Access**
   - ✅ Direct access to tenant's verifications
   - ✅ Simple queries (no tenant_id filter needed)
   - ✅ Tenant-level backups/restores
   - ✅ Customer can access their own data easily

3. **Scalability**
   - ✅ Independent scaling per tenant
   - ✅ No noisy neighbor problem
   - ✅ Tenant-specific performance tuning
   - ✅ Isolated failure domains

4. **Operational Benefits**
   - ✅ Tenant-level migrations
   - ✅ Tenant-specific maintenance windows
   - ✅ Easier tenant onboarding/offboarding

5. **Architecture Consistency**
   - ✅ Matches existing INTAKE/DRAFT pattern
   - ✅ Consistent mental model for developers
   - ✅ Aligns with "per-tenant database" architecture decision

### **❌ Disadvantages:**

1. **Public Verification Complexity**
   - ❌ Need to extract tenant from certificate_ref
   - ❌ Route to correct tenant database
   - ❌ More complex lookup logic

2. **Operational Overhead**
   - ❌ Multiple databases to manage
   - ❌ Multiple migration paths
   - ❌ More complex backup strategy

3. **Cost**
   - ❌ Higher infrastructure costs (N databases)
   - ❌ Connection pool fragmentation
   - ❌ More monitoring/alerting setup

4. **Cross-Tenant Analytics**
   - ❌ Harder to aggregate across tenants
   - ❌ Need to query multiple databases
   - ❌ More complex reporting

---

## 🏭 **INDUSTRY BEST PRACTICES ANALYSIS**

### **Enterprise SaaS Patterns (2025):**

#### **1. Database-Per-Tenant (Isolated)**
**Used by:** Enterprise SaaS, Regulated Industries (Legal, Healthcare, Finance)

**When to Use:**
- ✅ Regulated industries (GDPR, HIPAA, SOC 2)
- ✅ High-value enterprise customers
- ✅ Compliance requirements (physical isolation)
- ✅ Tenant count: < 1,000 (cost-effective)

**TrueVow Context:**
- ✅ Legal industry (bar compliance required)
- ✅ Physical isolation is compliance requirement
- ✅ Already using per-tenant databases for INTAKE/DRAFT
- ✅ Matches enterprise SaaS best practices for legal tech

#### **2. Shared Database, Shared Schema**
**Used by:** High-volume SaaS (Stripe, Salesforce for small tenants)

**When to Use:**
- ✅ Thousands of small tenants
- ✅ Cost optimization priority
- ✅ No strict compliance requirements
- ✅ Tenant count: > 10,000

**TrueVow Context:**
- ❌ Legal industry requires physical isolation
- ❌ Doesn't match existing architecture
- ❌ Compliance risk

#### **3. Hybrid Approach**
**Used by:** Atlassian, AWS (different tiers get different isolation)

**When to Use:**
- ✅ Mix of tenant sizes
- ✅ Tiered service offerings
- ✅ Cost optimization with compliance for enterprise

**TrueVow Context:**
- ⚠️ Could work: Free tier → shared, Enterprise → per-tenant
- ⚠️ Adds complexity
- ⚠️ May not be worth it for current scale

---

## ⚖️ **COMPLIANCE & LEGAL ANALYSIS**

### **Bar Compliance Requirements:**

**ABA Rule 1.6 (Confidentiality):**
- Requires physical or logical isolation of client data
- Per-tenant databases = **physical isolation** ✅
- Shared database with RLS = **logical isolation** ⚠️

**State Bar Audits:**
- Require proof of data segregation
- Per-tenant databases = **easier to prove** ✅
- Shared database = **harder to audit** ❌

**Subpoena Response:**
- Need to isolate one firm's data
- Per-tenant database = **isolate database** ✅
- Shared database = **extract from shared table** ❌

**Client Consent:**
- Engagement letters specify "isolated database"
- Per-tenant database = **verifiable claim** ✅
- Shared database = **misleading claim** ❌

### **TrueVow's Zero-Knowledge Architecture:**
- Core value prop: "We never see your client data"
- Per-tenant databases = **hard boundary** ✅
- Shared database = **soft boundary** ❌

---

## 🔍 **PUBLIC VERIFICATION ANALYSIS**

### **Challenge:**
Public verification needs to find certificates without knowing tenant_id upfront.

### **Solution: CDN/Public Storage (NOT Database Query)**

**CORRECTED UNDERSTANDING:** Public verification should NOT hit our databases at all.

#### **Correct Approach: Static File Hosting**
```
1. Certificate generation:
   - Store in tenant database (for tenant access)
   - Upload .ots file to CDN (for public access)
   - Upload certificate data to CDN (for public access)

2. Public verification:
   - Download .ots file from CDN (NO database query)
   - Download certificate data from CDN (NO database query)
   - Verify independently: ots verify proof.ots -f cert.json
   - Verification happens against Bitcoin blockchain (NOT TrueVow)
```

**Benefits:**
- ✅ **Security:** No public traffic hitting databases
- ✅ **Performance:** CDN delivery (fast, scalable)
- ✅ **Independence:** Public verification doesn't require TrueVow servers
- ✅ **Compliance:** Blockchain verification (immutable)

**Storage:**
- **Tenant Databases:** Store certificates for tenant access only
- **CDN/Public Storage:** Store .ots files and certificate data for public access

---

## 📈 **SCALABILITY ANALYSIS**

### **Centralized Database:**
- **Scaling:** Vertical scaling (bigger instance)
- **Limits:** Single database becomes bottleneck
- **Failure:** Single point of failure affects all tenants
- **Performance:** Noisy neighbor problem

### **Per-Tenant Databases:**
- **Scaling:** Horizontal scaling (add tenant databases)
- **Limits:** Each tenant can scale independently
- **Failure:** Isolated failure domains
- **Performance:** No cross-tenant interference

**Verdict:** Per-tenant databases scale better for enterprise SaaS.

---

## 💰 **COST ANALYSIS**

### **Centralized Database:**
- **Infrastructure:** 1 database instance
- **Connection Pools:** Shared, efficient
- **Backup:** Single backup strategy
- **Monitoring:** Single database to monitor
- **Estimated Cost:** Lower (1x database)

### **Per-Tenant Databases:**
- **Infrastructure:** N database instances
- **Connection Pools:** Fragmented across tenants
- **Backup:** N backup strategies
- **Monitoring:** N databases to monitor
- **Estimated Cost:** Higher (Nx databases)

**Verdict:** Centralized is cheaper, but per-tenant is required for compliance.

---

## 🎯 **RECOMMENDATION**

### **✅ RECOMMENDED: Per-Tenant Databases**

**Rationale:**
1. **Compliance Requirement:** Legal industry requires physical isolation
2. **Architecture Consistency:** Matches INTAKE/DRAFT pattern
3. **Industry Best Practice:** Database-per-tenant is standard for regulated industries
4. **Customer Access:** Easier for tenants to access their own data
5. **Scalability:** Better isolation and independent scaling

### **Implementation Strategy:**

1. **Certificate Reference Format:**
   ```
   Format: TV-{tenant_slug}-{year}-{sequence}
   Example: TV-oakwood-law-2026-001234
   ```

2. **Public Verification Flow:**
   ```
   1. Extract tenant_slug from certificate_ref
   2. Route to tenant's database
   3. Query verify.blockchain_certificates table
   4. Return certificate data
   ```

3. **Optional: Lightweight Lookup Table (SaaS Admin)**
   - Store: `certificate_ref → tenant_id` mapping
   - Use for: Alternative lookup if ref format changes
   - Benefit: Flexibility for future ref format changes

### **Hybrid Approach (Future Consideration):**
- **Free/Starter Tier:** Shared database (if compliance allows)
- **Enterprise Tier:** Per-tenant database (compliance requirement)
- **Current:** Start with per-tenant (simpler, consistent)

---

## ✅ **FINAL DECISION**

**Architecture:** **Per-Tenant Databases** (same pattern as INTAKE/DRAFT)

**Certificate Reference:** Include tenant identifier in format

**Public Verification:** Extract tenant from certificate_ref, route to tenant database

**Rationale:**
- ✅ Compliance requirement (legal industry)
- ✅ Architecture consistency
- ✅ Industry best practice for regulated SaaS
- ✅ Better customer access patterns
- ✅ Scalability and isolation

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **ANALYSIS COMPLETE - RECOMMENDATION FINALIZED**
