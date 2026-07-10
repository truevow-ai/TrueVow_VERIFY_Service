# VERIFY Service - Public Verification Architecture (CORRECTED)

**Date:** January 23, 2026  
**Status:** ✅ **ARCHITECTURE CORRECTED**  
**Issue:** Public verification should NOT hit our database

---

## 🚨 **SECURITY CONCERN IDENTIFIED**

**Original (INCORRECT) Flow:**
```
Public → VERIFY Service → Tenant Database → Return Certificate
```
**Problem:** Public traffic hitting our tenant databases = security risk

**Corrected Flow:**
```
Public → Download .ots file → OpenTimestamps/Blockchain → Verify independently
```
**Solution:** Public verification happens on blockchain, NOT our system

---

## ✅ **CORRECT ARCHITECTURE**

### **1. Certificate Storage (Per-Tenant Databases)**
```
Per-Tenant Databases (PRIVATE - Tenant Access Only)
├── intake_oakwood_law
│   └── verify.blockchain_certificates
│       ├── hash_sha256
│       ├── ots_proof_file (binary)
│       ├── certificate_ref
│       └── metadata
```

**Purpose:**
- ✅ Tenant access to their own certificates
- ✅ Certificate generation and storage
- ✅ NOT for public verification

### **2. Public Verification (Blockchain/OpenTimestamps)**
```
Public Verification (NO DATABASE QUERY)
├── Download .ots file (from CDN/public storage)
├── Download certificate data (from CDN/public storage)
└── Verify independently:
    ots verify proof.ots -f certificate.json
    → Verification happens against Bitcoin blockchain
    → NO TrueVow servers involved
```

**Purpose:**
- ✅ Independent verification (no trust in TrueVow)
- ✅ Blockchain verification (immutable)
- ✅ Court-admissible proof

---

## 🔒 **SECURITY MODEL**

### **What Public Verification Should Do:**

1. **Download .ots File** (Static File, NOT Database Query)
   - Hosted on CDN or public storage (S3, CloudFront, etc.)
   - URL: `https://verify.truevow.law/certs/{certificate_ref}.ots`
   - No database connection needed
   - No authentication required

2. **Download Certificate Data** (Static File, NOT Database Query)
   - Hosted on CDN or public storage
   - URL: `https://verify.truevow.law/certs/{certificate_ref}.json`
   - Contains: hash, metadata, timestamp info
   - No database connection needed

3. **Independent Verification** (User's Machine)
   ```bash
   # User downloads both files
   curl https://verify.truevow.law/certs/TV-2026-001234.ots -o proof.ots
   curl https://verify.truevow.law/certs/TV-2026-001234.json -o cert.json
   
   # Verify against blockchain (NO TrueVow servers)
   ots verify proof.ots -f cert.json
   → Success! Bitcoin block #823,451 (2026-02-15 14:23 UTC)
   ```

### **What Public Verification Should NOT Do:**

❌ **Query tenant databases**
❌ **Hit our database servers**
❌ **Require authentication**
❌ **Expose database connections to public**

---

## 🏗️ **REVISED ARCHITECTURE**

### **Certificate Generation Flow:**
```
1. Tenant App → VERIFY Service (generate certificate)
2. VERIFY Service → OpenTimestamps (submit hash)
3. VERIFY Service → Store in tenant database
4. VERIFY Service → Upload .ots file to CDN/public storage
5. VERIFY Service → Upload certificate data to CDN/public storage
6. Return certificate_ref to Tenant App
```

### **Public Verification Flow:**
```
1. Public user visits: https://verify.truevow.law/TV-2026-001234
2. CDN serves static files (NO database query):
   - /certs/TV-2026-001234.ots (proof file)
   - /certs/TV-2026-001234.json (certificate data)
3. User downloads files
4. User verifies independently:
   ots verify proof.ots -f cert.json
5. Verification happens against Bitcoin blockchain (NOT TrueVow)
```

### **Tenant Access Flow:**
```
1. Tenant App → VERIFY Service (authenticated)
2. VERIFY Service → Tenant Database (query)
3. Return certificate data to tenant
```

---

## 📊 **STORAGE STRATEGY**

### **Option 1: CDN/Public Storage (Recommended)**
```
S3/CloudFront/CDN
├── /certs/
│   ├── TV-2026-001234.ots
│   ├── TV-2026-001234.json
│   └── (all public certificates)
```

**Benefits:**
- ✅ No database queries for public access
- ✅ Fast, scalable CDN delivery
- ✅ No security risk to databases
- ✅ Cost-effective (static file hosting)

### **Option 2: Lightweight Public Database (Alternative)**
```
SaaS Admin Database (Public Read-Only)
└── verify_public.blockchain_certificates
    ├── certificate_ref (PK)
    ├── hash_sha256
    ├── ots_proof_file
    └── metadata
```

**Benefits:**
- ✅ Centralized public access
- ✅ Easy to query
- ⚠️ Still requires database connection (security concern)

**Recommendation:** **Option 1 (CDN)** - No database queries for public access

---

## 🔧 **IMPLEMENTATION**

### **1. Certificate Generation (Updated)**
```python
async def generate_certificate(...):
    # 1. Generate hash
    hash_sha256 = HashBuilder.build_hash(metadata)
    
    # 2. Submit to OpenTimestamps
    ots_proof = await opentimestamps_client.submit_hash(hash_sha256)
    
    # 3. Store in tenant database (for tenant access)
    await tenant_db.store_certificate(certificate_data)
    
    # 4. Upload to CDN (for public access)
    await cdn.upload(f"certs/{certificate_ref}.ots", ots_proof)
    await cdn.upload(f"certs/{certificate_ref}.json", certificate_data)
    
    return certificate_ref
```

### **2. Public Verification Endpoint (Updated)**
```python
@app.get("/verify/{certificate_ref}")
async def public_verification(certificate_ref: str):
    """
    Public verification endpoint.
    
    Returns:
    - Links to download .ots file and certificate data
    - Instructions for independent verification
    - NO database query (files served from CDN)
    """
    return {
        "certificate_ref": certificate_ref,
        "download_ots": f"https://verify.truevow.law/certs/{certificate_ref}.ots",
        "download_data": f"https://verify.truevow.law/certs/{certificate_ref}.json",
        "verification_instructions": (
            "1. Download .ots file and certificate data\n"
            "2. Run: ots verify {certificate_ref}.ots -f {certificate_ref}.json\n"
            "3. Verification happens against Bitcoin blockchain (no TrueVow servers)"
        )
    }
```

### **3. CDN/Public Storage Setup**
- Upload .ots files to S3/CloudFront
- Upload certificate JSON to S3/CloudFront
- Public read access (no authentication)
- CDN caching for performance

---

## ✅ **BENEFITS OF CORRECTED ARCHITECTURE**

1. ✅ **Security:** No public traffic hitting tenant databases
2. ✅ **Performance:** CDN delivery (fast, scalable)
3. ✅ **Independence:** Public verification doesn't require TrueVow servers
4. ✅ **Compliance:** Blockchain verification (immutable, court-admissible)
5. ✅ **Cost:** Static file hosting is cheaper than database queries

---

## 🎯 **FINAL ARCHITECTURE DECISION**

**Certificate Storage:**
- ✅ **Per-tenant databases** (for tenant access)
- ✅ **CDN/public storage** (for public verification)

**Public Verification:**
- ✅ **Static file download** (from CDN)
- ✅ **Independent verification** (against blockchain)
- ✅ **NO database queries** (security requirement)

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **ARCHITECTURE CORRECTED**
