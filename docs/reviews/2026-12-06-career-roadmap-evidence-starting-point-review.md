# Career Roadmap evidence-aware starting point — independent review

**Date:** 2026-12-06  
**Draft PR:** #363  
**Functional verification SHA:** `1f72928bfc2cf29c43a8fad4b15ed148c4f0c59b`  
**Production SHA:** `d61baa79a4e3763e625aa79ce60182578facc1c3` — unchanged

## Review objective
Verify that Career Roadmap can use a bounded private Skill Passport evidence snapshot as starting-point context without rewriting self-reported student skills, converting evidence into a universal score, leaking private provenance, or confusing PlaceAI evidence with public-market demand evidence.

## Findings corrected during review

### CR-008-01 — roadmap chip selector collision
**Severity:** regression blocker  
The first functional head reused `.roadmap-cover-chips` for the newly displayed self-reported starting skills. Existing browser coverage correctly detected that the saved-roadmap cover now exposed four chips where its contract required three priority-gap chips.

**Correction:** the starting-skill display now uses `.roadmap-starting-skill-chips`; existing cover assertions were preserved and a new browser assertion protects the new group.

### CR-008-02 — stacked feature heads could skip CI/security on push
**Severity:** governance blocker  
`ci.yml` and `security.yml` still allowed push-triggered runs only for `main` and an old Skill Passport branch. A stacked feature branch could therefore miss the full exact-head gate set.

**Correction:** both workflows now run on pushes to all branches. This functional head automatically received CI and Security Audit in addition to Release Integrity and Capacity Guard.

## Acceptance review
1. Self-reported `current_skills` remains unchanged in request data, saved model and UI — **pass**.
2. Server evidence snapshot is bounded and owner-scoped — **pass**.
3. Unavailable or mismatched historical assessment provenance is excluded — **pass**.
4. Assisted practice remains labelled assisted and non-independent — **pass**.
5. Virtual Company evidence remains simulation, not employment — **pass**.
6. Builder contribution remains student-recorded, not independent verification — **pass**.
7. Profile self-report is not duplicated as server-owned evidence — **pass**.
8. Snapshot excludes source IDs, digests, raw code/workspace source and evaluator internals — **pass**.
9. Skill tags come only from explicit supported mappings — **pass**.
10. Generation prompt distinguishes student input from PlaceAI evidence — **pass**.
11. Prompt forbids mastery/employability/readiness inference and evidence-derived market-demand claims — **pass**.
12. Public-market research and citations remain independent — **pass**.
13. Saved response serializes the evidence snapshot separately — **pass**.
14. Existing owner isolation remains enforced — **pass**.
15. UI shows starting skills and PlaceAI evidence separately — **pass**.
16. UI states that lack of PlaceAI evidence does not prove lack of skill — **pass**.
17. Existing source/citation and roadmap-print contracts remain covered — **pass**.
18. App/public roadmap assets remain mirrored — **pass**.
19. Exact-head CI/security/release/capacity gates are green — **pass**.
20. Production remains unchanged — **pass**.

## Exact preview evidence
- Deployment: `dpl_D39kZTgy44qii8AhyaZHawYQURF4` — READY.
- `/health`: HTTP 200 and `release_sha=1f72928bfc2cf29c43a8fad4b15ed148c4f0c59b`.
- Anonymous `/roadmap/status`: HTTP 401, `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`.
- Served roadmap JS contains `.roadmap-starting-skill-chips`; the old selector is not used for the new starting-skill list.
- Served theme CSS contains matching style rules.
- Runtime warning/error/fatal scan: clean.
- PlaceAI CI, Security Audit, Release Integrity and Assessment Capacity Guard: success.
- PostgreSQL migration chain through revision `0039` including rollback/re-upgrade: success.
- Release hygiene: pass.

## Residual limitations
This slice is not a public credential, hiring decision, skill-certification system or market-demand verifier. Preview persistence is temporary SQLite. Public credential verification/QR/revocation, broader assessments, Builder founder lifecycle, collaboration and institutional pilots remain separate roadmap work.

## Review verdict
**Verified preview slice.** No production promotion was performed.
