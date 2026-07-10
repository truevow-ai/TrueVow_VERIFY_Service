# TrueVow VERIFY Service

**Status:** 🚧 **MIGRATION IN PROGRESS**  
**Date:** January 23, 2026  
**Purpose:** Blockchain certificate verification service (separate from Tenant App)

---

## 🎯 **SERVICE OVERVIEW**

TrueVow VERIFY™ is a **blockchain verification service** that creates legally admissible, publicly verifiable certificates using OpenTimestamps on Bitcoin blockchain.

**Key Features:**
- ✅ **Blockchain Verification:** OpenTimestamps on Bitcoin blockchain
- ✅ **Public Verification:** Anyone can verify certificates without authentication
- ✅ **Legal Admissibility:** Accepted in 47 U.S. states as evidence
- ✅ **Per-Tenant Storage:** Certificates stored in each tenant's database (`verify` schema)
- ✅ **Zero PII:** Only stores hash commitments — no personal data on blockchain

---

## 🏗️ **ARCHITECTURE**

### **Service Classification:**
- **Type:** Separate Spoke Service (Hub-and-Spoke Architecture)
- **Database:** SaaS Admin database (centralized, `verify` schema)
- **Authentication:** Managed by SaaS Admin gateway
- **Public Access:** Public verification endpoint (no auth required)

### **Service Responsibilities:**
1. **Certificate Generation:** Generate blockchain certificates from metadata
2. **OpenTimestamps Integration:** Submit hashes to Bitcoin blockchain
3. **Certificate Storage:** Store certificates in centralized database
4. **Public Verification:** Provide public endpoints for certificate verification

---

## 📁 **REPOSITORY STRUCTURE**

```
TrueVow-Verify-Service/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration settings
│   ├── database.py             # Database connection (verify_public)
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       └── endpoints/
│   │           ├── certificates.py    # Certificate CRUD endpoints
│   │           └── public.py          # Public verification endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── certificate_generator.py   # Certificate generation
│   │   ├── blockchain/
│   │   │   ├── hash_builder.py
│   │   │   ├── opentimestamps_client.py
│   │   │   └── certificate_reference.py
│   │   └── storage.py                  # Database storage service
│   └── models/
│       └── certificate.py              # Certificate models
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🔧 **SETUP**

### **1. Install Dependencies**
```bash
pip install -r requirements.txt
```

### **2. Configure Environment**
```bash
cp .env.example .env
# Edit .env with your configuration
```

### **3. Database Setup**
```bash
# VERIFY service uses SaaS Admin database
# Set DATABASE_URL to point to SaaS Admin database
# Certificates are stored in the 'verify' schema
# Run migrations to create the schema and table
```

### **4. Run Service**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8004 --reload
```

---

## 🔌 **API ENDPOINTS**

### **Certificate Management (Authenticated)**
- `POST /api/v1/certificates` - Generate new certificate
- `GET /api/v1/certificates/{certificate_ref}` - Get certificate by reference
- `GET /api/v1/certificates` - List certificates for tenant
- `GET /api/v1/certificates/by-interaction/{type}/{id}` - Get by interaction

### **Public Verification (No Auth)**
- `GET /api/v1/public/{certificate_ref}` - Public certificate verification
- `GET /api/v1/public/{certificate_ref}/download.ots` - Download .ots proof file

---

## 🔗 **INTEGRATION**

### **Via SaaS Admin Gateway:**
```
Tenant App → SaaS Admin Gateway → VERIFY Service
```

### **Direct Public Access:**
```
Public → VERIFY Service (public endpoints only)
```

---

## 📚 **DOCUMENTATION**

- **Architecture:** `docs/architecture/VERIFY_BLOCKCHAIN_ARCHITECTURE.md`
- **API Documentation:** Available at `/docs` when service is running
- **Integration Guide:** See Tenant App integration documentation

---

**Last Updated:** January 23, 2026  
**Status:** 🚧 **MIGRATION IN PROGRESS**
