# Independent review — evidence-grounded Mock Interview defence

**Review date:** 2026-12-05  
**PR:** #356  
**Functional SHA:** `3c04f7b420011d744a78c44a44d42628e2105367`  
**Verification mirror:** PR #357  
**Production impact:** none

## Review boundary
This review covers one bounded integration between the private Skill Passport evidence layer and the existing standardized Mock Interview assessment. It does not change ATS scoring, interview weights, public credentials, employer validation or hiring decisions.

## Implemented behavior
- currently supportable private evidence may influence one Resume & Project Defence question,
- only independent assessment, simulated workplace and Builder contribution evidence are eligible,
- assisted practice/self-reported claims/degraded historical records are excluded,
- safe interview context excludes internal IDs, digests, raw code and hidden evaluator data,
- AI generation may use the bounded context only to avoid contradictions and is explicitly forbidden from creating extra evidence-based questions,
- one server-owned evidence-defence question replaces one existing resume item,
- total assessment remains 50 questions and the resume section remains 4,
- the student must answer the question normally,
- prior evidence itself earns zero score credit,
- grader-facing normalized questions omit evidence-grounding metadata,
- ordinary practice and curated Zensar practice remain unchanged,
- preflight UI explains that evidence chooses the challenge but does not add points.

## Material finding corrected during review

### MI-EV-001 — provider-outage practice fallback could deadlock
**Finding:** the legacy practice fallback used an unbounded semantic-similarity retry loop. With a small skill pool and AI provider failure, the pool could be exhausted and every repeated candidate could remain “too similar,” causing pytest and potentially the practice fallback path to loop indefinitely.

**Observed verification symptom:** exact-head CI reached 57% and then remained inside `pytest -q` for hours. The first attempt was cancelled after nearly six hours; a second attempt reproduced the same stall.

**Correction:** fallback generation now:
- consumes the stronger reviewed pool first,
- switches to a bounded continuity template set,
- uses exact normalized duplicate protection for continuity items,
- applies a hard maximum-attempt contract,
- raises an explicit 502 if a complete set still cannot be produced.

**Regression:** a dedicated test uses one skill, provider failure and 15 requested practice questions and verifies termination, uniqueness and resilient-fallback metadata.

## Verification evidence
At functional SHA `3c04f7b4...`:
- PlaceAI Release Integrity — success
- PlaceAI Security Audit — success
- PlaceAI Assessment Capacity Guard — success
- PlaceAI CI — success
- isolated PostgreSQL/Alembic `0036 → 0039` gate — success
- full pytest suite — reached 100%
- `tests/test_labs_browser.py: OK`
- critical Python static analysis — `All checks passed!`
- release hygiene — `RELEASE CHECK PASSED`

Exact Vercel preview:
- Deployment ID: `dpl_H6kDvzoQL7mwmatk8fNyhb4uL79g`
- State: READY
- Health release SHA: exact match to `3c04f7b4...`
- Evidence-aware preflight assets served with `20261205-evidence-defence1` cache keys
- Anonymous `/mock-interview/jobs`: HTTP 401
- Runtime error/fatal logs: none in verification window

## Remaining limitations
- only one evidence-grounded question,
- only the standardized assessment path uses this integration,
- no employer-supplied evidence,
- no ATS score integration,
- no hiring-readiness score,
- no public credential lookup,
- Builder contribution remains student-recorded rather than independently verified.

## Release decision
**Verified preview slice. Do not auto-promote to production.**

The next recommended evidence integration is Resume/ATS evidence alignment that remains separate from the existing document-grounded ATS score.
