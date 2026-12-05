# Builder Lab problem discovery and validation evidence — independent review

**Date:** 2026-12-06  
**Draft PR:** #366  
**Verified functional head:** `72a61891e09688bc2c4f6765c3f7d952b76358f0`  
**Production SHA:** `d61baa79a4e3763e625aa79ce60182578facc1c3` — unchanged

## Review objective
Verify that the first founder-workspace slice adds persistent problem discovery and real-world validation evidence without fabricating customers, transferring evidence across changed assumptions, leaking private project records, or turning student-recorded findings into market-validation/product-market-fit claims.

## Product/evidence findings

### BD-009-01 — validation evidence initially lacked assumption-level provenance
**Severity:** release blocker found before the first PR commit  
Project-level validation evidence would have allowed evidence collected for an old assumption to appear relevant after the founder changed the discovery assumption.

**Correction:** every validation record now has a required `discovery_revision_id` FK. The current evidence summary counts only records attached to the current discovery revision. Historical evidence remains visible with the exact assumption it tested.

### BD-009-02 — serverless embedded shell used stale asset versions
**Severity:** runtime regression blocker  
The repository template/public index were updated, but exact Vercel preview verification showed the serverless embedded HTML fallback still emitted older asset query strings.

**Correction:** `app/embedded_pages.py`, `app/templates/index.html` and `public/index.html` were restored to byte-identical shell content with the `20261206-builder-discovery1` cache key.

### BD-009-03 — shell regression test hard-coded previous Resume/Passport bootstrap version
**Severity:** CI blocker  
Full CI on `925791d78cec1ae102483d0d15dcb454ee1acb1a` failed because `tests/test_ui_shell_regressions.py` required `app-core.js?v=20261205-resume-passport1` after the legitimate Builder cache-key advance.

**Correction:** the assertion now requires the new exact Builder cache key. No runtime behavior or cache-busting protection was weakened.

## Acceptance review
1. Discovery revisions are append-only and owner-scoped — **pass**.
2. Validation cannot be created before discovery exists — **pass**.
3. Validation is linked to the exact discovery revision tested — **pass**.
4. New discovery revision resets current evidence state while preserving history — **pass**.
5. Historical records expose their tested assumption — **pass**.
6. Participant identity is not a required structured field; participant type is used instead — **pass**.
7. UI warns against participant names/contact details/sensitive information — **pass**.
8. Future-dated validation is rejected — **pass**.
9. Validation method/participant/outcome values are bounded — **pass**.
10. Per-project request IDs provide idempotent retries and conflicting retry rejection — **pass**.
11. Database uniqueness/foreign-key/check/index constraints backstop API semantics — **pass**.
12. PostgreSQL RLS is enabled and direct `anon` / `authenticated` table access is revoked — **pass**.
13. Backend runtime/service roles receive only the required table operations — **pass**.
14. Student-entered assumption/finding text is rendered using `textContent`, not HTML injection — **pass**.
15. Server guidance is deterministic and has no startup/readiness score — **pass**.
16. Supporting-only evidence asks for disconfirming evidence rather than declaring validation — **pass**.
17. UI/API explicitly state that student-recorded evidence is not independent market validation — **pass**.
18. Existing learning-linked Builder tasks remain integrated with Coding Lab and Skill Passport — **pass**.
19. App/public core assets and Lab CSS remain mirrored; template/public/embedded shell remain aligned — **pass**.
20. Production has not been promoted or migrated by this slice — **pass**.

## Exact preview evidence
- Deployment: `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f`.
- Git SHA: `72a61891e09688bc2c4f6765c3f7d952b76358f0`.
- `/health`: HTTP 200 with exact release SHA.
- Anonymous `/builder-lab/projects`: HTTP 401 with `private, no-store` and `noindex, nofollow`.
- Root shell: `app.js?v=20261206-builder-discovery1` and matching Lab CSS.
- Protected bootstrap: matching `app-core.js` and Lab CSS versions.
- Served core: discovery form, validation form, tested-assumption rendering and truthfulness copy present.
- Runtime warning/error/fatal scan: clean.
- Vercel pre-optimization bundle: ~269.99 MB; existing KI-016 remains open.
- Security Audit: success.
- Release Integrity: success.
- Assessment Capacity Guard: success.
- PostgreSQL migration gate through revision `0040`, including downgrade/re-upgrade and security assertions: success.
- Full PlaceAI CI: success on this same head.
- Release hygiene: success.

## Residual limitations
This slice is not a complete founder operating system. It does not yet implement an MVP/product brief, requirements/architecture decisions, repository/PR integration, deployment records, mentor review, verified pilots, team collaboration, launch/growth, market sizing, business model, pricing, or public project credentials.

## Scope verdict
RQ-BUILD-001 discovery/validation and RQ-BUILD-002 persistent evolving evidence are materially advanced. KI-007 remains **open/in progress**, not resolved. Production remains unchanged.


## Review verdict
**Verified preview slice.** The evidence/provenance, privacy, migration, browser, runtime and exact-head release gates are green. Production was not promoted.
