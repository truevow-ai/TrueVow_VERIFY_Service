# Architecture Decision Record: VERIFY Service Database Architecture

**Date:** January 23, 2026  
**Status:** ✅ **DECISION FINALIZED**  
**Decision Makers:** Architecture Review  
**Context:** VERIFY service database storage strategy

---

## 🎯 **DECISION**

**VERIFY service will use per-tenant databases** (same pattern as INTAKE/DRAFT), with certificates stored in `verify` schema within each tenant's database.

---

## 📋 **CONTEXT**

### **Problem Statement:**
Where should blockchain verification certificates be stored?
- Option A: Centralized SaaS Admin database
- Option B: Per-tenant databases (same as INTAKE/DRAFT)

### **Constraints:**
- Legal industry compliance requirements (bar rules)
- Existing architecture uses per-tenant databases for INTAKE/DRAFT
- Public verification must work without authentication
- Customer access to their own verifications

---

## 🔍 **DECISION DRIVERS**

1. **Compliance:** Legal industry requires physical data isolation
2. **Architecture Consistency:** Match existing INTAKE/DRAFT pattern
3. **Customer Access:** Easy access to tenant's own verifications
4. **Scalability:** Independent scaling per tenant
5. **Industry Best Practice:** Database-per-tenant for regulated SaaS

---

## ✅ **DECISION OUTCOME**

### **Chosen Approach: Per-Tenant Databases**

**Architecture:**
```
Per-Tenant Databases
├── intake_oakwood_law
│   └── verify.blockchain_certificates
├── intake_smith_firm
│   └── verify.blockchain_certificates
└── intake_jones_law
    └── verify.blockchain_certificates
```

**Certificate Reference Format:**
```
TV-{tenant_slug}-{year}-{sequence}
Example: TV-oakwood-law-2026-001234
```

**Public Verification:**
1. Extract tenant_slug from certificate_ref
2. Route to tenant's database
3. Query certificate

---

## 📊 **CONSEQUENCES**

### **Positive:**
- ✅ Compliance with bar rules (physical isolation)
- ✅ Architecture consistency with INTAKE/DRAFT
- ✅ Better customer access patterns
- ✅ Independent scaling per tenant
- ✅ Isolated failure domains

### **Negative:**
- ❌ Higher operational overhead (N databases)
- ❌ More complex public verification (tenant extraction)
- ❌ Higher infrastructure costs
- ❌ More complex cross-tenant analytics

### **Neutral:**
- ⚪ Certificate reference includes tenant identifier
- ⚪ Public verification requires tenant extraction logic

---

## 🔄 **ALTERNATIVES CONSIDERED**

### **Alternative 1: Centralized SaaS Admin Database**
**Rejected because:**
- ❌ Doesn't meet compliance requirements (logical vs physical isolation)
- ❌ Inconsistent with existing architecture
- ❌ Harder to prove data isolation for audits

### **Alternative 2: Hybrid (Shared for Free, Per-Tenant for Enterprise)**
**Deferred because:**
- ⚠️ Adds complexity
- ⚠️ May not be worth it for current scale
- ⚠️ Can be added later if needed

---

## 📚 **REFERENCES**

- Industry Best Practices: `VERIFY_DATABASE_ARCHITECTURE_ANALYSIS.md`
- Hub-and-Spoke Architecture: `docs/architecture/HUB_AND_SPOKE_ARCHITECTURE.md`
- Per-Tenant Database Decision: `docs/architecture/ENTERPRISE_SAAS_BEST_PRACTICES_RESEARCH.md`

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **DECISION FINALIZED**
