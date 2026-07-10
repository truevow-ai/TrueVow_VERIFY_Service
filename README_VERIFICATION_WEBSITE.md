# VERIFY Service - Verification Website

**Date:** January 23, 2026  
**Purpose:** Professional web interface for certificate verification

---

## 🌐 **VERIFICATION WEBSITE**

### **URL:**
```
https://verify.truevow.law/{certificate_ref}
```

**Example:**
```
https://verify.truevow.law/TV-2026-001234
```

---

## ✅ **FEATURES**

### **Professional Interface:**
- ✅ Clean, legal-looking design
- ✅ One-click "Verify Certificate" button
- ✅ Real-time verification status
- ✅ Clear result display

### **Browser-Based Verification:**
- ✅ No CLI installation needed
- ✅ Verification runs in browser
- ✅ Connects to OpenTimestamps servers
- ✅ Verifies against Bitcoin blockchain

### **Trust Indicators:**
- ✅ Shows OpenTimestamps server connections
- ✅ Shows Bitcoin blockchain confirmation
- ✅ "Independent verification" messaging
- ✅ Download options for technical users

---

## 🔄 **USER FLOW**

```
1. Legal professional receives certificate reference
   Example: TV-2026-001234
   
2. Visits: https://verify.truevow.law/TV-2026-001234
   
3. Sees professional verification page
   - Certificate information
   - "Verify Certificate" button
   
4. Clicks "Verify Certificate"
   
5. Browser automatically:
   - Downloads .ots file from CDN
   - Downloads certificate JSON from CDN
   - Runs OpenTimestamps verification
   - Connects to OpenTimestamps servers
   - Verifies against Bitcoin blockchain
   
6. Sees result:
   ✅ Certificate Verified
   Bitcoin Block: #823,451
   Status: Confirmed
   
7. ✅ Trust maintained - professional experience
```

---

## 🔧 **TECHNICAL DETAILS**

### **Technology:**
- HTML/CSS/JavaScript
- OpenTimestamps JavaScript library (browser-compatible)
- FastAPI serves HTML interface
- CDN serves static files (.ots, .json)

### **Files:**
- `app/static/verify.html` - Web interface
- `app/api/v1/endpoints/web.py` - Web endpoint
- CDN: `/certs/{certificate_ref}.ots` and `.json`

---

## 🎯 **WHY THIS MATTERS**

**Before:** CLI commands → Legal professionals lose trust  
**After:** Professional web interface → Trust maintained

**Result:** Legal professionals can verify certificates instantly without technical knowledge.

---

**Last Updated:** January 23, 2026  
**Status:** ✅ **WEB INTERFACE CREATED**
