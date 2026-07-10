# VERIFY Service - CDN/Public Storage Architecture

**Date:** January 23, 2026  
**Purpose:** Clarify CDN and public verification website structure

---

## 🌐 **PUBLIC VERIFICATION WEBSITE**

### **Primary Domain:**
```
https://verify.truevow.law
```

This is the **public verification portal** where users can:
- View certificate information
- Download .ots proof files
- Download certificate JSON data
- Get verification instructions

---

## 📁 **URL STRUCTURE**

### **1. Public Verification Portal (Website)**
```
https://verify.truevow.law/{certificate_ref}
```
**Example:** `https://verify.truevow.law/TV-2026-001234`

**Purpose:**
- Human-readable verification page
- Shows certificate details
- Download buttons for .ots and JSON files
- Verification instructions

### **2. API Endpoints (VERIFY Service)**
```
https://verify.truevow.law/api/v1/public/{certificate_ref}
```
**Example:** `https://verify.truevow.law/api/v1/public/TV-2026-001234`

**Purpose:**
- Returns download links and verification info
- NO database queries (security)

### **3. CDN/Public Storage (Static Files)**
```
https://verify.truevow.law/certs/{certificate_ref}.ots
https://verify.truevow.law/certs/{certificate_ref}.json
```
**Examples:**
- `https://verify.truevow.law/certs/TV-2026-001234.ots`
- `https://verify.truevow.law/certs/TV-2026-001234.json`

**Purpose:**
- Direct file downloads
- Served from CDN/public storage
- NO database queries

---

## 🏗️ **ARCHITECTURE OPTIONS**

### **Option 1: Same Domain (Current Configuration)**
```
verify.truevow.law
├── /api/v1/public/*          (VERIFY Service API)
├── /certs/*.ots              (CDN/Static Files)
└── /certs/*.json             (CDN/Static Files)
```

**Pros:**
- ✅ Simple setup
- ✅ Single domain
- ✅ Easy to configure

**Cons:**
- ⚠️ CDN files served from same domain as API
- ⚠️ May need separate CDN infrastructure

### **Option 2: Separate CDN Domain (Recommended for Production)**
```
verify.truevow.law            (VERIFY Service + Portal)
├── /api/v1/public/*          (API endpoints)

cdn.truevow.law               (CDN/Static Files)
├── /certs/*.ots
└── /certs/*.json
```

**Pros:**
- ✅ Better separation of concerns
- ✅ CDN optimized for static files
- ✅ Can use third-party CDN (CloudFront, Cloudflare, etc.)

**Cons:**
- ⚠️ Requires two domains
- ⚠️ More complex setup

### **Option 3: Third-Party CDN (Best for Scale)**
```
verify.truevow.law            (VERIFY Service + Portal)
├── /api/v1/public/*          (API endpoints)

d1234abcd.cloudfront.net      (AWS CloudFront CDN)
├── /certs/*.ots
└── /certs/*.json
```

**Or:**
```
verify.truevow.law            (VERIFY Service + Portal)

cdn.truevow.law               (Cloudflare CDN)
├── /certs/*.ots
└── /certs/*.json
```

**Pros:**
- ✅ Best performance (global CDN)
- ✅ Cost-effective at scale
- ✅ Automatic caching and optimization

**Cons:**
- ⚠️ Requires CDN provider setup
- ⚠️ Additional configuration

---

## 🔧 **CURRENT CONFIGURATION**

### **Environment Variables:**
```bash
# Public Verification Base URL
PUBLIC_VERIFICATION_BASE_URL=https://verify.truevow.law

# CDN Base URL (currently same as verification base)
CDN_BASE_URL=https://verify.truevow.law

# Public Storage Type
PUBLIC_STORAGE_TYPE=local  # 'cdn', 's3', 'local' (for development)
```

### **File URLs Generated:**
- OTS File: `https://verify.truevow.law/certs/{certificate_ref}.ots`
- JSON File: `https://verify.truevow.law/certs/{certificate_ref}.json`

---

## 🚀 **PRODUCTION SETUP OPTIONS**

### **Option A: AWS S3 + CloudFront (Recommended)**
```
1. Upload files to S3 bucket: verify-certificates
2. Configure CloudFront distribution
3. Set CDN_BASE_URL=https://d1234abcd.cloudfront.net
4. Files accessible at: https://d1234abcd.cloudfront.net/certs/{ref}.ots
```

### **Option B: Cloudflare CDN**
```
1. Upload files to Cloudflare R2 or Workers KV
2. Configure CDN domain: cdn.truevow.law
3. Set CDN_BASE_URL=https://cdn.truevow.law
4. Files accessible at: https://cdn.truevow.law/certs/{ref}.ots
```

### **Option C: Same Domain with Static File Server**
```
1. Configure nginx/static file server on verify.truevow.law
2. Serve /certs/* from static directory
3. Set CDN_BASE_URL=https://verify.truevow.law
4. Files accessible at: https://verify.truevow.law/certs/{ref}.ots
```

---

## 📋 **IMPLEMENTATION CHECKLIST**

### **Development (Current):**
- [x] Local file storage (`PUBLIC_STORAGE_TYPE=local`)
- [x] Files saved to `./public_storage/certs/`
- [x] CDN_BASE_URL points to verify.truevow.law

### **Production (To Do):**
- [ ] Choose CDN provider (S3+CloudFront, Cloudflare, etc.)
- [ ] Configure CDN domain/subdomain
- [ ] Set up file upload to CDN
- [ ] Update `CDN_BASE_URL` in production config
- [ ] Test file downloads from CDN
- [ ] Configure CORS for public access
- [ ] Set up CDN caching rules

---

## 🔗 **EXAMPLE URLS**

### **Public Verification Portal:**
```
https://verify.truevow.law/TV-2026-001234
```

### **API Endpoint:**
```
https://verify.truevow.law/api/v1/public/TV-2026-001234
```

### **Direct File Downloads:**
```
https://verify.truevow.law/certs/TV-2026-001234.ots
https://verify.truevow.law/certs/TV-2026-001234.json
```

### **Or with Separate CDN:**
```
https://cdn.truevow.law/certs/TV-2026-001234.ots
https://cdn.truevow.law/certs/TV-2026-001234.json
```

---

## ✅ **RECOMMENDATION**

**For Production:**
1. **VERIFY Service:** `https://verify.truevow.law` (API + Portal)
2. **CDN:** `https://cdn.truevow.law` or CloudFront domain (Static Files)
3. **Storage:** AWS S3 + CloudFront (or Cloudflare CDN)

**For Development:**
- Use local file storage (`PUBLIC_STORAGE_TYPE=local`)
- Files saved to `./public_storage/certs/`
- Access via `http://localhost:8004/certs/{ref}.ots` (if serving static files)

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **ARCHITECTURE DOCUMENTED**
