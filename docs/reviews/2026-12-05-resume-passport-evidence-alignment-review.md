# Independent review — Resume/ATS Skill Passport evidence alignment

**Review date:** 2026-12-05  
**PR:** #360  
**Functional SHA:** `119a8053de820d0b249cedfd9005d1422acfe2d3`  
**Verification mirror:** PR #361  
**Production impact:** none

## Review boundary
This review covers the first connection between the existing Resume/ATS workflow and private Skill Passport evidence. It does not change ATS scoring, revised-PDF scoring, hiring decisions, public credentials or employer validation.

## Architecture decision
The existing Resume engine remains authoritative for document scoring:
- `resume_evidence.analyze()` still derives `role_score` only from visible PDF text and the selected role checklist,
- revised-PDF scoring still analyzes the revised exported PDF only,
- Passport evidence is returned in a separate non-persisted `passport_alignment` block,
- the UI renders categorical evidence states separately from the ATS score.

This separation is intentional and test-locked.

## Implemented evidence alignment
Eligible supportable records:
- current independent assessment evidence,
- current simulated workplace evidence,
- Builder contribution evidence linked to an explicit concept.

Excluded:
- self-reported profile skills,
- assisted practice alone,
- unavailable historical assessment/scenario/lesson provenance,
- provenance-mismatched historical assessment records,
- another student's records.

## Explicit matching rules
The first mapping is deliberately narrow:
- `python.*` concept IDs may support the exact tag `Python`,
- concept titles contribute exact meaningful terms such as `variables`, `expressions` or `loops`,
- Virtual Company inherits tags only from the explicit `SCENARIO_CONCEPTS` map,
- Builder contributions inherit tags only from their linked concept.

No inference is made for SQL, FastAPI, backend engineering, cloud, deployment, employment or other skills unless an explicit current mapping supports them.

## Evidence states
Each selected resume requirement receives one categorical state:
- `independent_or_simulated`,
- `student_recorded_project`,
- `no_supportable_placeai_evidence`.

The first state is stronger than the second, but neither is a mastery score or proof of the complete requirement.

## Score-separation proof
A deterministic API regression verifies:
1. PDF + target requirement set scores 66/100 with no supportable Passport evidence.
2. A valid current Python independent assessment is added.
3. Passport alignment changes Python from no evidence to `independent_or_simulated`.
4. The saved ATS/document score remains exactly 66/100.
5. An unchanged revised PDF also scores exactly 66/100.
6. `passport_alignment` does not appear in the draft/PDF scoring result.

The browser journey independently preserves the existing:
- upload resume,
- select Data Engineer,
- Python documented + Redis missing,
- ATS score 66/100,
- evidence panel shows Python related evidence and Redis unsupported,
- add a real Redis resume line,
- revised PDF score becomes 100/100.

The increase to 100 comes from the revised document text, not Skill Passport evidence.

## Privacy finding corrected during review

### RES-EV-001 — private Resume evidence cache policy
**Finding:** authenticated requests already received `private, no-store` through bearer middleware, but an unauthenticated request to the private Resume evidence route could inherit generic cache behavior.

**Correction:** all `/students/resume*` responses now fail closed with:
- `Cache-Control: private, no-store`,
- `X-Robots-Tag: noindex, nofollow`.

This protects the route independently of authentication-header details.

## Frontend integrity
- app runtime remains `app/static/app.js`,
- Vercel static runtime mirror remains `public/static/app-core.js`,
- the two are byte-equivalent,
- app/public `app.css` remain byte-equivalent,
- protected `public/static/app.js` remains the bootstrap loader and retains its sentinel,
- runtime cache key rotated to `20261205-resume-passport1`,
- alignment UI uses categorical text and PlaceAI palette-backed styles,
- no secondary percentage, employability score or hiring-readiness badge was introduced.

## Exact preview evidence
Deployment:
- `dpl_6DnprA22PcawLqy3R36MaZRMyqX3`
- READY
- health HTTP 200
- release SHA exact match to `119a8053...`
- preview DB isolated SQLite by design
- shell serves `app.js?v=20261205-resume-passport1`
- shell serves `app.css?v=20261205-resume-passport1`
- bootstrap loads `app-core.js?v=20261205-resume-passport1`
- protected bootstrap sentinel present
- anonymous Resume evidence request: 401 + private/no-store + noindex/nofollow
- runtime error/fatal logs: none in verification window

## Automated verification
At functional SHA `119a8053...` through verification mirror PR #361:
- PlaceAI Release Integrity — success
- PlaceAI Security Audit — success
- PlaceAI Assessment Capacity Guard — success
- PlaceAI CI — success
- isolated PostgreSQL/Alembic gate through `0039` — success
- critical Python static analysis — `All checks passed!`
- `tests/test_labs_browser.py: OK`
- `tests/test_resume_vault_browser.py: OK`
- release hygiene — `RELEASE CHECK PASSED`

A superseded functional SHA `e0550ace...` also completed full CI successfully before cache-policy hardening, confirming the service/API/browser evidence-alignment tests themselves were already green.

## Remaining limitations
- only current explicitly mapped Python concepts can create strong alignment in this first slice,
- this is related evidence for a requirement, not proof of the full requirement,
- no employer validation,
- no public share/QR credential,
- no resume auto-writing from Passport evidence,
- no automatic claim insertion,
- Builder evidence remains student-recorded,
- simulation remains simulated workplace evidence, not employment,
- no ATS vendor equivalence claim.

## Release decision
**Verified preview slice. Do not auto-promote to production.**

The next recommended evidence connection is Career Roadmap evidence-aware starting context: keep self-reported skills visible as input while providing a separate supportable evidence snapshot that cannot become a mastery/employability score.
