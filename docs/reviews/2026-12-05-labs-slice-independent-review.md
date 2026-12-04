# Independent review — Coding Lab and Builder Lab evidence slice

**Review date:** 2026-12-05  
**PR:** #350  
**Branch:** `feat/placeai-labs-evidence-slice-20261204`  
**Purpose:** verify the current slice against PlaceAI's canonical product, architecture, design and release requirements before expanding scope.

## Review boundary
This review evaluates the current **restricted Python Coding Lab + private Builder project/task evidence slice**. It does not claim that Virtual Company, Skill Passport, general-purpose code execution, AI mentor orchestration, Earn & Learn or the complete global PlaceAI vision are implemented.

## Baseline verified before this review
At commit `a4f6c0417f1d9de50b05495738c27a6033c8004b`:
- Vercel preview was READY and health reported the exact release SHA.
- Preview database was intentionally isolated SQLite.
- Unauthenticated Coding Lab access returned HTTP 401.
- PlaceAI CI, Security Audit, Release Integrity and Assessment Capacity Guard passed.
- Browser regression covered current learner flow, function tracing/call stack, mobile widths and Builder task round-trip.
- Production remained on its separate early-access foundation commit.

## Findings and actions

### RV-001 — preview branch gate was broader than the stated fail-closed policy
**Severity:** High for preview governance  
**Finding:** `approved_preview_branch()` accepted every branch beginning `feat/placeai-labs-`. A new unreviewed branch with the same prefix could therefore satisfy the preview gate.

**Action:** replaced prefix matching with an explicit allowlist of reviewed preview branches. Added a regression test proving `feat/placeai-labs-unreviewed` is rejected.

**Status:** Implemented; exact-head CI/preview verification required.

### RV-002 — prerequisite evidence depended on lesson insertion order
**Severity:** Medium, future curriculum correctness  
**Finding:** a concept could become `demonstrated` only if its prerequisites had already been processed earlier in the Python dictionary. A future branched or reordered curriculum could therefore under-report valid evidence.

**Action:** prerequisite state now uses a fixed-point derivation. Eligible concepts are repeatedly unlocked until no additional prerequisite-satisfied concept remains. Added an explicit reversed-order regression test.

**Status:** Implemented; exact-head CI required.

### RV-003 — Coding Lab editor exposed too many unrelated actions at once
**Severity:** Medium, student UX  
**Finding:** Example, Break & fix, Challenge, Predict, Run, Check solution, Hint and Focus were visible together. This conflicted with the PlaceAI progressive-disclosure requirement and made the workspace feel tool-heavy instead of guided.

**Action:** converted the editor to three explicit modes:
- **Learn** — predict, run and inspect.
- **Debug** — repair deliberate mistakes, run and request graduated guidance.
- **Challenge** — solve, run and invoke the server-side solution check.

Prediction controls are hidden outside Learn. Challenge checking is hidden outside Challenge. Focus remains a secondary workspace action. Browser tests now lock these visibility contracts.

**Status:** Implemented; exact-head browser verification required.

### RV-004 — Lab CSS used several one-off blues rather than canonical brand tokens
**Severity:** Low/Medium, design consistency  
**Finding:** the Lab was visually close to the PlaceAI logo palette but maintained feature-specific colour values.

**Action:** Lab surfaces now resolve through the canonical PlaceAI logo palette variables with safe fallback values. The approved soft-blue workspace shell is preserved. Interface-contract tests assert the palette binding.

**Status:** Implemented; exact-head browser/regression verification required.

### RV-005 — practice evidence is not independent mastery
**Severity:** High if reused incorrectly; acceptable within current practice scope  
**Finding:** the current learner can use graduated hints, including a complete reference solution at the strongest level, inside the practice system. The status labelled `demonstrated` therefore means server-checked practice with prerequisites, not assistance-free competency.

**Action:** no misleading upgrade was made. The API continues to state that its basis is unique server-checked practice and not full mastery. Canonical requirements prohibit feeding this directly into a future verified Skill Passport as independent mastery.

**Required future work:** introduce a separately controlled independent assessment mode with no embedded answer assistance, versioned rubrics and appropriate evidence provenance before independent-competency claims.

**Status:** Open limitation by design.

### RV-006 — PostgreSQL test does not replace migration/tenant verification
**Severity:** High for stronger production-evidence claims  
**Finding:** `tests/test_labs_postgres.py` verifies isolated PostgreSQL persistence and uniqueness when a dedicated test service is provided, but creates model tables directly. It does not by itself prove Alembic upgrade behaviour, database grants/RLS or complete multi-tenant production policy.

**Action:** keep durable PostgreSQL/migration verification as a separate release gate. Do not treat preview SQLite or model-table testing as production persistence proof.

**Status:** Open release dependency.

## Interface review result
The Coding Lab now better matches the intended PlaceAI interaction model:
**Observe/learn → Predict → Execute → Inspect → Debug → Challenge → Verify**.

The UI remains a three-panel workspace where appropriate, but the student's immediate actions are progressively disclosed. The interface continues to use the official PlaceAI blue/navy/white family rather than introducing a new feature theme.

## Security review result
Positive current controls:
- student authentication required,
- recruiter access denied,
- owner-scoped evidence/projects,
- no raw submitted source retained in Coding Evidence,
- bounded AST interpreter instead of Python bytecode execution,
- imports/attributes/filesystem/networking unavailable,
- rate limiting,
- production flag + PostgreSQL gate,
- exact preview-branch allowlist after RV-001.

Still required before broader execution:
- isolated general-purpose runtime architecture,
- resource/job isolation,
- migration/tenant verification on dedicated PostgreSQL,
- execution cost/capacity metrics.

## Educational review result
Positive:
- prediction before execution,
- real interpreter-derived trace,
- variable/state changes,
- call-stack visualisation,
- debugging starter,
- deterministic challenge validation,
- prerequisite-aware practice evidence,
- Builder task links back to relevant learning concepts.

Not yet sufficient for:
- mastery,
- certification of independent competence,
- employer-ready Skill Passport evidence,
- validated learning-effectiveness claims.

## Release decision
**Do not promote this review result to production merely because the changes are implemented.**

The slice remains in **Testing** until the exact final head has:
1. Release Integrity success.
2. Security Audit success.
3. Assessment Capacity Guard success.
4. Full PlaceAI CI success.
5. READY Vercel preview for the exact SHA.
6. Preview health release SHA match.
7. Auth/privacy smoke.
8. Browser learner/Builder journey.
9. Runtime error review.
10. Regression evidence recorded.

No quality score is assigned until those exact-head gates complete; the score must be evidence-backed rather than self-congratulatory.
