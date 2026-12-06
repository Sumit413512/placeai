# Builder engineering implementation evidence — independent review

**Prepared:** 2026-12-07  
**PR:** #369 — *Add Builder engineering implementation evidence*  
**Verification head:** `6785f98b7df0d8f012042d701fef619cee59bccd`  
**Migration:** `20261206_0043`  
**Verdict:** verification boundary passed; keep draft and do not promote production.

## Review scope
Review the Builder engineering-evidence slice against RQ-BUILD-003 and the repository's evidence/truthfulness rules. The slice is an evidence-organizing layer, not provider attestation or deployment execution.

## Findings

### Evidence meaning and ownership — pass
- `verification_state` is server-owned and constrained to `student_recorded`.
- The client cannot submit a verified/approved state.
- Projects are owner-scoped and require the student role.
- Task and requirement references are project-scoped.
- New explicit requirement provenance must reference a current requirement.
- Task↔requirement mismatches are rejected.
- Request IDs are idempotent and conflicting replays are rejected.
- The API/UI explicitly state that PlaceAI has not independently verified external references.

### Reference safety and presentation — pass
- References are HTTPS-only at the server boundary.
- User-entered title/summary/provenance are rendered with DOM text content.
- External links open with `noopener noreferrer`.
- The UI labels the evidence as student-recorded rather than verified engineering work.

### Persistence and database controls — pass
- Migration `0043` creates the engineering-artifact table with project/task/requirement foreign keys, request uniqueness, type and verification-state checks, and project/type index.
- PostgreSQL RLS is enabled.
- `anon` and `authenticated` have no direct table privileges.
- Runtime/service roles have only `SELECT, INSERT`, preserving append-only evidence semantics.
- The exact CI path verifies `0043 → 0042 → 0041 → 0040 → 0039 → 0038` and re-upgrade to `0043`.

### API/browser regression — pass
- API workflow coverage verifies append-only/idempotent behavior, HTTPS rejection, cross-student denial, non-student denial, zero verified count and explicit unverified basis.
- Browser coverage exercises the Builder engineering-evidence journey and the existing responsive/regression suite.
- PostgreSQL Lab regression remains green.

### Independent-review correction
**IR-369-001 — corrected.** The migration verifier asserted `0043` but printed the stale diagnostic “head 0042 OK”. This could make successful CI evidence ambiguous. Commit `6785f98b7df0d8f012042d701fef619cee59bccd` changes only that success label to `0043`; the exact-head gates then passed.

## Hosted preview
Exact Vercel preview `dpl_7GfQTBzwEwWfgdfFLMtPng5yozPk` is READY for `6785f98...`.
- Health is 200 and reports the exact release SHA.
- Preview storage reports SQLite and is not represented as PostgreSQL proof.
- Anonymous Builder API access is 401 with private/no-store and noindex/nofollow.
- Protected bootstrap serves the `20261206-builder-evidence1` application/Lab assets.
- Served core contains student-recorded/unverified evidence contracts and safe external-link behavior.
- Runtime warning/error/fatal scan is clean.

## Residual limitations / explicit non-goals
- Linked repositories, pull requests, CI/test runs, deployments, security reviews and documents are not externally attested.
- No provider OAuth, webhook/API ingestion, deployment execution, mentor/security approval or team collaboration exists in this slice.
- Production database migration and production activation are excluded.
- Provider-backed verification is required before PlaceAI can label external engineering evidence as verified.

## Release boundary
PR #369 should remain draft/open/unmerged. Production promotion is a separate explicit decision. Production remains `d61baa79a4e3763e625aa79ce60182578facc1c3`.
