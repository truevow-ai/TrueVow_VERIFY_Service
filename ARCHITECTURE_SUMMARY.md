# VERIFY Service Architecture - Final Summary

**Date:** January 23, 2026  
**Status:** ✅ **FINAL ARCHITECTURE DECIDED**

---

## 🎯 **FINAL DECISION**

### **Certificate Storage:**
- ✅ **Per-tenant databases** (for tenant access)
- ✅ **CDN/public storage** (for public verification)

### **Public Verification:**
- ✅ **Static file download** (from CDN, NO database query)
- ✅ **Independent verification** (against Bitcoin blockchain via OpenTimestamps)
- ✅ **NO TrueVow servers involved** in verification

---

## 🏗️ **ARCHITECTURE**

### **1. Certificate Generation:**
```
Tenant App → VERIFY Service
├── Generate hash from metadata
├── Submit to OpenTimestamps → Get .ots proof
├── Store in tenant database (for tenant access)
└── Upload to CDN:
    ├── /certs/{certificate_ref}.ots
    └── /certs/{certificate_ref}.json
```

### **2. Tenant Access:**
```
Tenant App (authenticated) → VERIFY Service
└── Query tenant database
    └── Return certificate data
```

### **3. Public Verification:**
```
Public User
├── Download from CDN (NO database query):
│   ├── /certs/{certificate_ref}.ots
│   └── /certs/{certificate_ref}.json
└── Verify independently:
    ots verify proof.ots -f cert.json
    → Verification against Bitcoin blockchain
    → NO TrueVow servers involved
```

---

## ✅ **KEY PRINCIPLES**

1. **Security:** Public traffic should NOT hit tenant databases
2. **Compliance:** Per-tenant databases for tenant data isolation
3. **Independence:** Public verification happens on blockchain, not our servers
4. **Performance:** CDN delivery for public files (fast, scalable)

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **FINAL**
