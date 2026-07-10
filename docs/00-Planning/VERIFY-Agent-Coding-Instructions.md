# VERIFY — Coding Agent Operating Instructions
## Read This Before Writing a Single Line of Code

**Version:** 1.0
**Date:** July 2026
**Classification:** Engineering — Required Reading
**Service:** TrueVow VERIFY™ (Blockchain Certificate Verification) — OpenTimestamps-anchored, publicly verifiable legal certificates
**Trust domain:** TENANTS (Clerk App 3 "TrueVow-Tenants") — external, tenant-scoped, plus public trustless verification
**Prerequisite:** VERIFY PRD, `ARCHITECTURE_SUMMARY.md`, `PUBLIC_VERIFICATION_FLOW.md`, the platform AGENTS.md, ADR-000 (Clerk over Auth0)
**Repository note:** This repository has not yet been initialized with `git init`. Run a secrets scan first (no `.env` files, no keys), then `git init` and create an initial commit.

> This document is the operating standard for every line of code in VERIFY. It is not a set of guidelines. Any deviation requires explicit justification in the PR description and sign-off from the product owner.

---

## The One Thing That Matters Most

VERIFY serves **two people with diametrically opposed needs.** The first is **the attorney** who generates a certificate to timestamp a report, a piece of evidence, or a settlement document — proving it existed at a specific point in time. They need the certificate to be anchorable, immutable, and admissible in court. The second is **the injured client, opposing counsel, or judge** who receives that certificate and verifies it independently — without a TrueVow account, without trusting TrueVow's servers, and without any dependency except the Bitcoin blockchain. They need the verification to be trustless: "I can prove this myself."

If OpenTimestamps fails to anchor within a reasonable confirmation window, the certificate is not provably timestamped — it loses court admissibility. If a tampered, corrupted, or stale-cached `.ots` file on the CDN makes public verification fail, the certificate looks fraudulent — even if the original was valid. If the SHA-256 hash is computed incorrectly at generation, the certificate binds to the wrong content and verification proves nothing about the intended document. If certificate references are guessable or enumerable, third parties can harvest which documents a tenant has timestamped, leaking patterns of legal activity that are competitively sensitive. If a cross-tenant query bug exposes another firm's certificate metadata, the timing and nature of their filings — which are privileged strategic information — become visible to a competitor.

Everything below exists because any one of those failures breaks the fundamental promise: **this certificate is what it claims to be, provable by anyone, forever.**

---

## Part 0 — What VERIFY Is (So You Don't Break It)

VERIFY is a **Python FastAPI service with a PostgreSQL database** that generates legally admissible, publicly verifiable certificates using OpenTimestamps anchored to the Bitcoin blockchain. It serves two access paths: an authenticated API for attorneys (certificate generation, listing, management — tenant-scoped) and a public CDN path for anyone verifying a certificate (static `.ots` and `.json` files — zero database access, zero authentication).

The defining architectural fact: **public verification is trustless.** A judge, opposing counsel, or injured client downloads the `.ots` proof file and the certificate `.json` from a CDN URL, then runs `ots verify` against the Bitcoin blockchain. TrueVow's servers are not involved. The CDN serves static files only. This means the generation pipeline must be correct — the hash, the anchor, and the published files must be consistent and immutable — because there is no "fix it later" server-side step after publication.

The per-tenant database stores certificate metadata (reference ID, timestamps, status, associated interaction) for the attorney's authenticated access. The CDN stores the public artifacts. The two are separate access domains, separate security models.

Four constraints are non-negotiable:
1. **Correct hashing.** A wrong SHA-256 at generation binds the certificate to the wrong content. The hash must be computed from exactly the content the user intends to timestamp, with no extra bytes, no encoding errors, and no silent truncation.
2. **Anchoring must confirm before the certificate is served as "complete."** A certificate with a `pending_anchor` status older than the confirmation window must transition to a failure state and notify the attorney.
3. **`.ots` files are immutable post-generation.** Once published to CDN, the file must never be modified, regenerated, or replaced.
4. **Certificate references must be non-enumerable.** A third party must not be able to guess or iterate certificate reference IDs to discover which documents have been timestamped.

---

## Part 1 — Build Philosophy

### 1.1 Boring is a Feature
OpenTimestamps is a niche protocol. Bitcoin anchoring is exotic infrastructure. Everything around them — FastAPI, PostgreSQL, CDN static hosting, structured logging — must be the most boring, most documented stack available. **The test:** can a Python backend developer look at the certificate generation pipeline and understand the hash → anchor → store → publish flow without knowing what a Merkle tree is? The flow must be readable; the crypto can be encapsulated.

### 1.2 Simple is Not Simplistic
Simple code means: hash function does hashing. OTS client does anchoring. Storage service does database writes. CDN publisher does file uploads. One file per concern. No module does two things.

### 1.3 No Premature Abstractions
OpenTimestamps is the only anchoring backend today. Do not build a "blockchain abstraction layer" to support a hypothetical second chain. If a second chain arrives, refactor then. Build for today.

### 1.4 The Verifier Is Always Right About Their Trust
If a judge or opposing counsel would look at the verification instructions and say "I have to trust TrueVow's servers to tell me this is valid?" — the design is wrong. The public verification path must be trustless, reproducible offline, and independent of TrueVow infrastructure.

---

## Part 2 — Code Quality Rules (Non-Negotiable)

### 2.1 Every Function Does One Thing
`compute_sha256()` hashes. `submit_to_opentimestamps()` anchors. `store_certificate()` writes to the database. `publish_to_cdn()` uploads files. These are four functions, not one. Max length is what fits on one screen (~40–50 lines including docstring).

### 2.2 Name Everything Like a Sentence
`generate_certificate_reference()` not `gen_ref()`. `verify_anchor_confirmation()` not `chk()`. Never single-letter names outside loop counters. Never `data`, `result`, `info`, `obj`, `thing`, or `stuff`. A variable named `hash` in a function that handles SHA-256 output, OTS Merkle roots, and certificate references is a collision waiting to happen.

### 2.3 Explicit Over Implicit
Keyword arguments, not positional. No `*args`/`**kwargs` in business logic. The `generate_certificate()` function takes a typed `CertificateRequest` — never a raw dict. A mis-ordered argument between `content_hash` and `metadata_hash` silently binds the wrong content.

### 2.4 Type Everything
Every function signature, every Pydantic model, every return value is typed. Run `mypy` on every commit and fail CI on errors. Type hints are part of the code, not optional documentation.

### 2.5 Handle Every Error Path — Especially in the Anchoring Pipeline
No bare `except:`, no swallowed exceptions. An anchoring failure is a certificate that cannot be verified. The generation endpoint must not return success until anchoring has confirmed. Network timeouts to the OTS calendar server must be retried with exponential backoff within the time budget, then transition to a `failed_anchor` status with attorney notification.

### 2.6 DRY — But Not at the Cost of Clarity
Do not share a "file publisher" between the CDN upload path and the database `storage_service`. They serve different access models, different security domains, and should share nothing except a common interface definition.

### 2.7 Comments Explain Why, Not What

```python
# Wrong — restates the code
# upload the .ots file to the CDN
await cdn.upload(ots_path, cdn_key)

# Right — explains the immutability guarantee
# CDN upload is the point of no return. After this, the .ots file is public
# and immutable. We verify the SHA-256 of the uploaded file matches before
# returning success, so a truncated/partial upload does not publish a broken proof.
await cdn.upload(ots_path, cdn_key)
local_hash = sha256_file(ots_path)
cdn_hash = await cdn.get_etag(cdn_key)
assert local_hash == cdn_hash, "Uploaded .ots file hash mismatch — do not mark certificate as published"
```

### 2.8 Write the Test Before You Think You're Done
Every piece of business logic has a test before the PR opens. The pyramid: unit tests for hash computation, reference generation, and status transitions; integration tests for the anchoring pipeline against a mocked OTS calendar; end-to-end tests where a certificate is generated, "anchored" (mocked), published, and then verified via the public path. Coverage floor is 80%; **the hash computation, anchoring status machine, and public verification path must be at 95%+** and must have tests proving correct hashing, correct anchoring flow, and correct public verification output.

---

## Part 3 — Architecture Rules (Non-Negotiable)

### 3.1 Two Access Domains, Two Security Models
The authenticated API (`/api/v1/certificates`) serves attorneys — it requires auth, queries the per-tenant database, and returns certificate metadata. The public CDN path (`/certs/{reference}.ots`, `/certs/{reference}.json`) serves verifiers — it requires zero auth, zero database queries, and returns static files. **Never mix these domains.** An authenticated endpoint must never serve public verification traffic. A public path must never touch the database, check an auth token, or depend on any TrueVow service being online.

### 3.2 The Certificate Generation Pipeline Is Linear and Idempotent
Flow: (1) Receive content hash from authenticated client → (2) Submit to OpenTimestamps → (3) Wait for anchor confirmation or timeout → (4) On confirmation: generate certificate metadata, compute certificate reference, store metadata in per-tenant DB, upload `.ots` + `.json` to CDN, return certificate reference to client. On timeout: store as `failed_anchor`, notify attorney, return error. This pipeline must be idempotent — submitting the same content hash twice returns the same certificate reference (or the existing pending/failed status).

### 3.3 Hash at the Earliest Point, Anchor Once
The SHA-256 content hash is computed by the client (or received from the calling service) and transmitted to VERIFY. VERIFY never sees the original content. The hash is submitted to OpenTimestamps once — never re-hashed, never re-submitted. A second submission creates a second timestamp, not a correction.

### 3.4 Certificate References Must Be Non-Enumerable
Certificate references are opaque strings — not sequential IDs, not timestamps, not deterministic hashes of input parameters that an attacker could compute. A reference format that allows iteration (e.g., `cert-000001`, `cert-000002`) exposes every certificate ever generated. Use a cryptographic random identifier or a keyed derivation that an external party cannot reproduce.

### 3.5 Immutability of Published Artifacts
Once a `.ots` file is uploaded to the CDN, it must never be overwritten, modified, or deleted. The CDN key should be content-addressed or otherwise irreversible. A "v2" of a certificate is a new certificate with a new reference — never a modification of the existing one.

### 3.6 No Business Logic in Routers
FastAPI routers parse, authorize, validate, route, and format. Business logic lives in service classes. No SQL in routers, no anchoring logic in routers.

### 3.7 The Service Layer Owns Business Logic
Every service takes its dependencies via constructor injection and is testable without a live database, a live OTS calendar, or a live CDN. The hash builder, OTS client, and certificate storage service must be independently testable.

### 3.8 Database Access is Explicit — and Always Tenant-Scoped
Use async SQLAlchemy with explicit loads; no lazy loading, no N+1. **Every authenticated query must scope to the requesting tenant.** A query that returns certificate metadata must filter by `firm_id`. Cross-tenant certificate access is a breach of legal-activity confidentiality.

### 3.9 Migrations Are Permanent (Alembic)
Every schema change is an Alembic migration with a working `downgrade()`. Never edit an applied migration; write a new one to correct it. Never run raw SQL against production. Test the downgrade in dev before merge.

### 3.10 Environment Variables Are the Only Configuration
No hardcoded URLs, keys, OTS calendar endpoints, CDN bucket names, or confirmation windows. Every value that differs between environments is an env var. Keep `.env.example` current in the **same PR** that adds a variable. Never commit a real `.env`.

### 3.11 Auth — Consume `@truevow/auth-client`, Never Import Clerk Directly
Clerk (App 3 "TrueVow-Tenants") is the platform-wide auth standard. The VERIFY API (authenticated endpoints only) verifies the Clerk-issued JWT and normalizes claims into `AuthContext(userId, firmId, role, permissions)`. **Every authenticated endpoint consumes `AuthContext`, never a raw token or Clerk object.** The public verification path has no auth at all — by design. Any auth check on a public endpoint defeats the trustless verification guarantee. Why: authenticated services stay testable and readable; public services stay truly public.

### 3.12 Observability Is Part of the Feature
VERIFY ships OpenTelemetry + structlog + Sentry. Every certificate generation, every anchoring attempt, every status transition, and every public-verification download emits a span/metric. Metrics carry `firm_id`, `certificate_status`, and `anchor_duration_ms` — never content hashes (which would leak what was timestamped) and never certificate reference IDs (which would leak activity patterns). Errors go to Sentry with `firm_id` and `endpoint` tags.

---

## Part 4 — Cryptographic Integrity & Public Verifiability

### 4.1 Correct Hashing — The Root of All Trust
The SHA-256 content hash is the foundation of every certificate. If the hash is wrong, the certificate is worthless — it proves nothing about the intended document. The hash must be computed from exactly the content the user intends to timestamp, with no added bytes (no framing, no encoding wrapper, no metadata appended pre-hash), no silent truncation, and consistent byte ordering. If the client submits a pre-computed hash, VERIFY must not re-hash it. If VERIFY receives raw content, the hashing path must be a single, auditable function with a known byte stream in and a known 32-byte digest out.

### 4.2 Anchoring Must Confirm Before Certificate Is "Active"
A certificate is not ready until the OpenTimestamps calendar server has accepted the hash commitment and the anchor is confirmed. The `pending_anchor` → `active` transition is the only path to a usable certificate. If anchoring times out (default: 10 minutes with exponential backoff), the certificate transitions to `failed_anchor`. An `active` certificate means the `.ots` proof is valid and published. An attorney must never receive a certificate marked "active" that has not anchored.

### 4.3 `.ots` File Integrity End-to-End
After CDN upload, the service must verify that the uploaded file is byte-identical to the local `.ots` file before marking the certificate `active`. A truncated upload, a CDN caching error, or a middleware transform that alters the file produces a `.ots` file that will fail verification. The check: compute SHA-256 of the local file, compare with SHA-256 of the CDN object (via ETag or re-download and hash). On mismatch: retry upload, then fail with an alert.

### 4.4 Non-Enumerable References — Protect Legal Activity Patterns
Certificate references must not be sequential, timestamp-derived, or deterministically computable from public inputs. The pattern `truevow-verify/cert/{tenant_shortcode}/{date}/{counter}` exposes: which tenants use VERIFY, how frequently, and on what dates — all competitively sensitive. Use a cryptographically random reference (e.g., UUID v4, or 128+ bits of entropy encoded as base62) with no embedded metadata. Rate-limit public CDN lookups to prevent brute-force enumeration.

### 4.5 Per-Tenant Metadata Isolation
Certificate metadata stored in the database is per-tenant and must never be visible to another tenant. The `GET /api/v1/certificates` endpoint must scope to the authenticated tenant's `firm_id`. No admin endpoint may return cross-tenant certificate lists without explicit, logged super-admin authorization.

### 4.6 No PII/PHI On-Chain or in CDN Publications
VERIFY stores only SHA-256 hash commitments on the Bitcoin blockchain via OpenTimestamps. The CDN `.json` metadata file contains: certificate reference, timestamp, OTS proof reference, and non-sensitive metadata (document type label, jurisdiction if provided). It must never contain client names, case details, party identifiers, or any PII/PHI. Before CDN upload, the `.json` content must pass a PII-scan that rejects identifiable text.

### 4.7 Public Verification Must Remain Trustless — Forever
The public verification instruction must be: "Download the .ots proof file and the .json certificate from these URLs. Verify against the Bitcoin blockchain using the OpenTimestamps client (`ots verify`). No TrueVow account, no API key, no server dependency is required." A public verification page that says "Enter your certificate reference to verify" and then queries the VERIFY database has replaced trustless verification with a trust-TrueVow verification — defeating the purpose.

### 4.8 Secrets Never Touch Git
`fly secrets set` for production, `.env.local` for dev, `.env.example` (placeholders only) in git. If a secret is ever committed: rotate it first, then scrub history, then notify the team.

---

## Part 5 — The Attorney & Verifier Experience (This Is the Product)

### 5.1 Certificate Generation Must Be Fast and Transparent
The attorney generates a certificate and expects it to be ready. The generation endpoint must return the certificate reference immediately with `status: pending_anchor`, and provide a status endpoint or webhook for the `active` confirmation. The UI must show: "Certificate generated. Anchoring to Bitcoin blockchain... this usually takes 5–10 minutes. We will notify you when it is ready."

### 5.2 Every Certificate Page Must Include Verification Instructions
A certificate detail page must show: the reference, the timestamp, the document type, the `.ots` download link, the `.json` download link, and clear instructions: "To verify this certificate independently, download the proof file and run `ots verify certificate.ots -f certificate.json`. No TrueVow account or login is required. The proof is verified against the Bitcoin blockchain."

### 5.3 Public Verification Must Work Without TrueVow
The public verification URL (CDN) must serve the raw `.ots` and `.json` files with `Content-Type: application/octet-stream` and `Cache-Control: public, immutable`. The page must not require JavaScript, logins, or redirects. A curl command must suffice: `curl -O https://verify.truevow.law/certs/{ref}.ots && curl -O https://verify.truevow.law/certs/{ref}.json && ots verify {ref}.ots -f {ref}.json`.

### 5.4 Errors the Attorney Sees Are Written for a Non-Technical Person
Error and empty states are plain English with a next action and a support contact — never HTTP codes, stack traces, "null", "undefined", "OTS calendar timeout", or JSON. An anchoring failure says "The blockchain timestamp could not be confirmed within the expected time. Your certificate has not been anchored. Please try again or contact support@truevow.law. Reference: [cert_ref] for support."

### 5.5 A Failed Verification Must Be Actionable
If public verification fails, the error message from the OTS client must be translated for a non-technical audience: "The proof file could not be verified against the Bitcoin blockchain. This may mean the proof was not properly timestamped, or the file has been modified. If this is unexpected, contact the certificate issuer." — not "ots verify: error: calendar response missing attestation."

---

## Part 6 — Code Review Standards

### 6.1 The PR Description Is Part of the Code
Every PR states: what changed (plain English), why (link to spec/issue), how to test it manually (step by step), and any risks. "Fixed the anchoring" is not mergeable.

### 6.2 Four-Eyes Rule for High-Stakes Code
Explicit second-reviewer sign-off — a comment confirming the specific concern was checked — is required for any change that:
- modifies the **SHA-256 hashing** path,
- modifies the **OpenTimestamps anchoring** pipeline or status machine,
- modifies the **certificate reference generation** scheme,
- changes **CDN publishing** or `.ots`/`.json` file generation,
- changes the **public verification path** or CDN configuration,
- changes **auth/authorization** or tenant scoping.

### 6.3 Cryptographic Changes Require a Specialist Review
Any change that touches hash computation, OTS integration, certificate reference generation, or CDN immutability guarantees must be reviewed by someone who understands: SHA-256, OpenTimestamps protocol, and the public-verification trust model. A reviewer who says "LGTM" without confirming the hash output or anchor flow is not sufficient.

### 6.4 Migrations Require Extra Care
Before merge: `alembic upgrade head` and `alembic downgrade -1` both succeed on a fresh DB and on a DB with existing data; the schema matches the spec data model. No migration merges on a Friday.

### 6.5 No Dead Code
No commented-out code, no unused imports, no TODOs older than a sprint. The only allowed marker is `# AGENT CHOICE: [description] — flagged for review`, to be resolved next sprint.

---

## Part 7 — Deployment Rules

### 7.1 Production Is Sacred
Production is where real certificates anchor to the real Bitcoin blockchain — immutable and permanent. A bad deployment that publishes broken `.ots` files or generates incorrect hashes creates permanent, public evidence of failure. Pipeline: merge to `main` → auto-deploy to staging → full test suite including a mock-anchored certificate with public verification → manual, signed-off production deploy, logged (who/when/what). No production deploys on Friday afternoon. No production deploy that has not run in staging — **including a full generate → anchor (mocked) → publish → public-verify cycle.**

### 7.2 Secrets Never Touch Git
See §4.8.

### 7.3 Rollback Must Be Possible — but Published Certificates Are Forever
Application code can be rolled back. Published `.ots` files and CDN artifacts are permanent and must never be deleted. A rollback plan must distinguish between reverting the service code and handling any certificates published during the bad deploy window.

---

## Part 8 — The Simplicity Test

Before marking any work complete, run it through these:

1. **Would a Python backend developer joining today understand the hash → anchor → store → publish pipeline in 30 minutes without asking anyone?** If no: simplify or comment until yes.
2. **Can a judge, opposing counsel, or injured client verify a certificate without a TrueVow account, without trusting TrueVow's servers, and without reading documentation longer than three sentences?** If no: simplify the public verification path.
3. **Could a wrong SHA-256 hash bind the certificate to the wrong content without detection?** If yes: add pre-anchor hash validation and tests before merging.
4. **Could a third party enumerate certificate references to discover what documents have been timestamped?** If yes: redesign the reference scheme to be non-enumerable.
5. **If OpenTimestamps anchoring fails, does the attorney get a clear notification and a specific reference for support — not a 500 error page?** If they get a 500: add explicit failure status transitions with attorney notification.

---

## Report to the Orchestrator — Mandatory Session Protocol

You are not working alone. This service reports to the TrueVow CTO Orchestrator, whose **only** real-time visibility into your work comes from two channels: your **git state** and your **check-ins**. If you never check in, the orchestrator dashboard shows this service as `NEGLECTED`, the CTO is flying blind, and stalled or half-finished work stays invisible.

A task is not "done" until the check-in is posted. **Intent is not completion.**

**Start of every session:**
```
python ../TrueVow_Shared_Orchestration/orchestrator.py sync-memory
python ../TrueVow_Shared_Orchestration/orchestrator.py scan-services
python ../TrueVow_Shared_Orchestration/orchestrator.py agent-checkin start "VERIFY: <task> | resuming from <state> | goal: <what success looks like>"
```

**During work — record decisions as they happen:**
```
python ../TrueVow_Shared_Orchestration/memory.py remember <category> "<title>" "<content>" --importance N
```

**End of session — write back, then push:**
```
python ../TrueVow_Shared_Orchestration/orchestrator.py agent-checkin done "VERIFY: <accomplished> | outcome: <result> | learned: <insight> | next: <remaining>" --status DONE
python ../TrueVow_Shared_Orchestration/orchestrator.py push-memory
```

**If blocked — raise it immediately, never go silent:**
```
python ../TrueVow_Shared_Orchestration/orchestrator.py agent-checkin blocked "VERIFY: <blocker> | attempted: <what you tried> | need: <what unblocks you>"
```

**RULE 0 — No fabrication.** Never report a build, a test count, or a metric you did not actually produce. If a command did not run green in front of you, it is not green. A stub result is not a real result. Binding platform-wide.

---

## The Final Instruction

You are not building a certificate generator. You are building a bridge between legal documents and the Bitcoin blockchain — a bridge that must be correct the first time, because blockchain timestamps are permanent and public. Every hash you compute, every `.ots` file you publish, every certificate reference you generate becomes part of a public, immutable record that a judge may examine and an opposing counsel may challenge.

The attorney trusts that clicking "Generate Certificate" means their document's existence at that moment is provable, forever, by anyone. The verifier — who may be hostile, skeptical, and incentivized to find flaws — trusts nothing except the math and the blockchain. Your job is to make sure the math is right, the file is intact, the reference is secure, and the verification works without you.

The code you write is the difference between a certificate that holds up in court and a certificate that an expert witness dismantles on cross-examination because the hash was wrong or the proof was incomplete.

Write code like it matters. Because it does.

---

*These instructions apply to every line of code written for VERIFY. They are the operating standard, not guidelines. Any deviation requires explicit justification in the PR description and product-owner sign-off.*

*Last updated: July 2026*
