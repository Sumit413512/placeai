# Independent review — private Skill Passport evidence foundation

**Review date:** 2026-12-05  
**PR:** #354  
**Functional SHA:** `65d0aaeef9c0225330e4ed281ec55dac914424d3`  
**Verification mirror:** PR #355  
**Production impact:** none

## Review boundary
This review covers the first owner-private Skill Passport evidence index. It does not review or claim public credentials, QR verification, revocation, employer validation, government recognition, ranking or hiring decisions.

## What is implemented
The Passport derives evidence from existing PlaceAI sources rather than duplicating truth:
- StudentProfile self-reported skills,
- successful Coding Lab practice evidence,
- passed versioned independent assessments,
- completed versioned Virtual Company simulations,
- completed private Builder tasks.

Evidence classes remain separate and no overall mastery/employability/hiring score is generated.

## Findings corrected during review

### SP-001 — null profile skills could break aggregation
**Finding:** self-reported aggregation iterated the profile skills value directly.  
**Correction:** aggregation now treats null/empty skills as an empty list.  
**Verification:** API regression added.

### SP-002 — historical assessment records could overstate current verification
**Finding:** a stored passed assessment could be shown as normal independent evidence even when its immutable version definition was unavailable or its stored evaluator provenance no longer matched the registered definition.  
**Correction:** unavailable and mismatched historical records remain visible but receive explicit `source_status` degradation, strict limitations and cannot unlock stronger evidence recommendations.  
**Verification:** API regressions cover both unavailable definitions and provenance mismatch.

### SP-003 — historical practice definition safety
**Finding:** successful historical practice whose current lesson definition cannot be resolved must not count as current supportable practice.  
**Correction:** unresolved practice remains visible as history, is marked unavailable, excluded from supportable counts and cannot drive recommendations.  
**Verification:** API regression added.

### SP-004 — supportable evidence count vs historical records
**Finding:** a raw evidence-class count could imply stronger current support than degraded historical records justify.  
**Correction:** `counts` now includes only records with currently supportable provenance, while `record_counts` preserves all historical records. The UI discloses when extra historical records need provenance review.  
**Verification:** API and served-runtime checks.

### SP-005 — Builder timestamp wording
**Finding:** BuilderTask stores task creation time, not a distinct completion timestamp.  
**Correction:** Passport provenance exposes `task_created_at` / “Task created” and explicitly states that the current Builder schema has no separate completion time.  
**Verification:** API, interface and browser regressions.

### SP-006 — Passport design tokens were not correctly scoped
**Finding:** Passport CSS referenced Lab variables outside the `.lab-workspace` scope and used undefined `--lab-border`.  
**Correction:** Passport workspace now defines canonical PlaceAI navy/blue/line tokens and uses `--lab-line`. Historical-source warning styling uses the same palette.  
**Verification:** interface contract + exact preview served CSS.

## Verified runtime evidence
Exact Vercel preview:
- Deployment ID: `dpl_DjnSu8cZC3pEK4ncR9kPZqGrBNEC`
- State: READY
- Health: HTTP 200
- Health release SHA: exact match to `65d0aaee...`
- Preview DB: isolated SQLite by design
- Anonymous `/skill-passport/status`: HTTP 401
- Response cache policy: `private, no-store`
- Robots policy: `noindex, nofollow`
- Protected public bootstrap sentinel: present
- Runtime assets: `app-core.js?v=20261205-skill-passport3` and matching CSS
- Runtime contains supportable-count handling, historical provenance warnings, private/non-scoring copy and truthful Builder timestamp label
- Error/fatal runtime logs: none in the verification window

## Automated verification
At functional SHA `65d0aaee...` through verification mirror PR #355:
- PlaceAI Release Integrity — success
- PlaceAI Security Audit — success
- PlaceAI Assessment Capacity Guard — success
- PlaceAI CI — success
- Isolated PostgreSQL/Alembic `0036 → 0039` gate — success
- Browser test contract — `tests/test_labs_browser.py: OK`
- Critical Python static analysis — `All checks passed!`
- Release hygiene — `RELEASE CHECK PASSED`

## Remaining limitations
- Private only; no public share token.
- No QR/public verification page.
- No credential issuance/revocation.
- No employer or mentor validation.
- No government recognition.
- No Open Badges / Verifiable Credentials.
- No universal skill/mastery/employability score.
- No complete competency graph.
- Builder contribution remains student-recorded contribution, not independent verification.
- Simulated workplace evidence remains simulation, not employment history.

## Release decision
**Verified preview slice. Do not auto-promote to production.**

The slice is suitable as the private evidence foundation for later integration work. Production promotion remains a separate controlled release decision with production-database and post-deploy verification.
