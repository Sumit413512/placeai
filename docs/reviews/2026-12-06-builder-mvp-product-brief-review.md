# Builder Lab MVP product brief — independent review

**Date:** 2026-12-06  
**Draft PR:** #367  
**GitHub-verified functional SHA:** `bc6333d2a730332b9ecde8b47e8182036e805705`  
**Exact Vercel preview for final head:** unavailable — daily deployment/API quota exhausted  
**Production SHA:** `d61baa79a4e3763e625aa79ce60182578facc1c3` — unchanged

## Review objective
Verify that Builder Lab moves from discovery/validation into bounded MVP planning without turning student-recorded evidence into market validation, allowing the client to forge provenance, silently reusing stale plans, or converting planning into a startup/readiness score.

## Verified implementation semantics
1. New MVP brief requires current discovery — **pass**.
2. Current discovery needs recorded validation before planning — **pass**.
3. Brief provenance is server-owned; client `discovery_revision_id` is rejected — **pass**.
4. Brief revisions are append-only and tied to exact discovery revision — **pass**.
5. Later validation triggers `brief_review_after_new_evidence` — **pass**.
6. Changed discovery triggers `brief_stale_after_discovery_change` — **pass**.
7. Historical plans remain visible without silent rewriting — **pass**.
8. Current brief is separate from historical revisions — **pass**.
9. History excludes current and caps after filtering — **pass**.
10. Must-haves/non-goals/constraints are bounded and duplicate-normalized — **pass**.
11. Retry idempotency/conflict semantics remain enforced — **pass**.
12. Cross-student/non-student access remains denied — **pass**.
13. UI explicitly denies market-demand/PMF/mentor/investor proof — **pass**.
14. No startup/readiness percentage or aggregate score exists — **pass**.
15. Production storage readiness includes the new table — **pass**.
16. App/public core and CSS mirrors and app/public/embedded shell parity are preserved — **pass**.
17. Browser flow covers 768/390/320 widths — **pass**.

## Database review
Alembic `20261206_0041` creates `builder_lab_mvp_brief_revisions` with project/discovery FKs, request uniqueness, project/discovery index, RLS, direct browser-role revocation and append-only runtime/service grants (`SELECT, INSERT`).

CI verifies upgrade through `0041`, downgrade `0041 → 0040 → 0039 → 0038`, and re-upgrade to `0041`.

## Review findings corrected
- **BR-010-01:** current brief was included in history; current is now excluded.
- **BR-010-02:** history cap was applied before filtering current; filtering now occurs first.
- **BR-010-03:** UI/browser still used history to show current after API correction; current/latest now has a separate summary container, older revisions remain history, and cache key advanced to `20261206-builder-mvp-brief2`.
- **BR-010-04:** explicit test coverage now rejects client-controlled discovery provenance.
- **BR-010-05:** final recorded Chunk 9 base `80dceded94bc86c435fe766ce915658cae208274` was merged into the existing Chunk 10 branch without force-resetting prior work.
- Superseded CI on `5b4fe6d...` failed exactly one browser assertion that still expected current inside history; `bc6333d...` corrected that contract.

## GitHub exact-head evidence at `bc6333d...`
- PlaceAI CI/full browser suite: **success**.
- PostgreSQL/Alembic migration verification through `0041`: **success**.
- Python compile: **success**.
- Frontend JavaScript syntax: **success**.
- Critical static analysis: **success**.
- Release hygiene: **success**.
- Security Audit: **success**.
- Release Integrity: **success**.
- Assessment Capacity Guard: **success**.

## Runtime evidence and blocker
The preceding feature preview `dpl_7ixnKvwpbt5AT3vAHQJbGPFcxoNB` at SHA `3c5e075c68f5d2d836d766eaa11b30ef4b0b57f6` was READY and verified the earlier MVP runtime baseline: exact health SHA, anonymous Builder 401 + private/no-store + noindex/nofollow, MVP validation/review/stale states, matching MVP assets and clean recent warning/error/fatal logs.

That preview is superseded by later history/UI/cache corrections. Vercel currently refuses new deployments because the Free-plan daily deployment/API quota has been reached. No exact deployment exists for `bc6333d...`. A one-time sandbox/CLI fallback had no reusable Vercel CLI authorization and was deleted rather than bypassing quota controls.

## Scope verdict
This slice materially advances planning in RQ-BUILD-001/003 while preserving RQ-BUILD-002 provenance. Product requirements/task traceability, architecture/data/API decisions, repository workflow, test/deployment evidence, mentor review, pilot, teams and launch/growth remain separate work.

## Review verdict
**GitHub-verified implementation; exact-preview verification pending.** Keep PR #367 draft. Do not label Chunk 10 preview-verified and do not promote production until an exact deployment for the final head exists and runtime/privacy/log checks are repeated there.
