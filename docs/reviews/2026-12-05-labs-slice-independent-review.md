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

**Status:** Verified at `0ade74d...` by exact-head CI and preview checks.

### RV-002 — prerequisite evidence depended on lesson insertion order
**Severity:** Medium, future curriculum correctness  
**Finding:** a concept could become `demonstrated` only if its prerequisites had already been processed earlier in the Python dictionary. A future branched or reordered curriculum could therefore under-report valid evidence.

**Action:** prerequisite state now uses a fixed-point derivation. Eligible concepts are repeatedly unlocked until no additional prerequisite-satisfied concept remains. Added an explicit reversed-order regression test.

**Status:** Verified at `0ade74d...`; full CI passed the order-independence regression.

### RV-003 — Coding Lab editor exposed too many unrelated actions at once
**Severity:** Medium, student UX  
**Finding:** Example, Break & fix, Challenge, Predict, Run, Check solution, Hint and Focus were visible together. This conflicted with the PlaceAI progressive-disclosure requirement and made the workspace feel tool-heavy instead of guided.

**Action:** converted the editor to three explicit modes:
- **Learn** — predict, run and inspect.
- **Debug** — repair deliberate mistakes, run and request graduated guidance.
- **Challenge** — solve, run and invoke the server-side solution check.

Prediction controls are hidden outside Learn. Challenge checking is hidden outside Challenge. Focus remains a secondary workspace action. Browser tests now lock these visibility contracts.

**Status:** Verified at `0ade74d...`; Lab browser regression passed with progressive mode contracts.

### RV-004 — Lab CSS used several one-off blues rather than canonical brand tokens
**Severity:** Low/Medium, design consistency  
**Finding:** the Lab was visually close to the PlaceAI logo palette but maintained feature-specific colour values.

**Action:** Lab surfaces now resolve through the canonical PlaceAI logo palette variables with safe fallback values. The approved soft-blue workspace shell is preserved. Interface-contract tests assert the palette binding.

**Status:** Verified at `0ade74d...`; served CSS contains canonical PlaceAI palette bindings and full CI passed.

### RV-007 — production bootstrap was accidentally overwritten during runtime mirroring
**Severity:** High regression; caught before production  
**Finding:** the first corrected functional head `d993c570...` passed the focused Lab/static checks and produced a healthy preview, but full CI failed six broader shell regressions. The cause was not the Lab engine: `public/static/app.js`, which is a protected production bootstrap loader, had been overwritten with the application core during mirroring.

**Action:** restored the loader from the last verified bootstrap contract, retained the modified runtime only in `public/static/app-core.js`, kept `app/static/app.js == public/static/app-core.js`, and bumped only the relevant Lab/Core cache versions.

**Verification:** exact repaired head `0ade74d...` passed PlaceAI CI, Release Integrity, Security Audit and Assessment Capacity Guard; the exact Vercel preview is READY and serves the bootstrap sentinel plus the new progressive Lab core.

**Status:** Resolved and verified before production. This finding is now a permanent regression rule: never mirror `app/static/app.js` into `public/static/app.js`.

### RV-005 — practice evidence is not independent mastery
**Severity:** High if reused incorrectly; acceptable within current practice scope  
**Finding:** the current learner can use graduated hints, including a complete reference solution at the strongest level, inside the practice system. The status labelled `demonstrated` therefore means server-checked practice with prerequisites, not assistance-free competency.

**Action:** no misleading upgrade was made. The API continues to state that its basis is unique server-checked practice and not full mastery. Canonical requirements prohibit feeding this directly into a future verified Skill Passport as independent mastery.

**Required future work:** introduce a separately controlled independent assessment mode with no embedded answer assistance, versioned rubrics and appropriate evidence provenance before independent-competency claims.

**Status:** Partially resolved. Assisted practice remains non-mastery, but a separate versioned independent assessment for `python.variables.v1` now produces distinct evidence with no PlaceAI hints/reference solution during the active assessed concept. Broad competency/mastery remains intentionally unclaimed.

### RV-006 — PostgreSQL test does not replace migration/tenant verification
**Severity:** High for stronger production-evidence claims  
**Finding:** `tests/test_labs_postgres.py` verifies isolated PostgreSQL persistence and uniqueness when a dedicated test service is provided, but creates model tables directly. It does not by itself prove Alembic upgrade behaviour, database grants/RLS or complete multi-tenant production policy.

**Action:** keep durable PostgreSQL/migration verification as a separate release gate. Do not treat preview SQLite or model-table testing as production persistence proof.

**Status:** Resolved for the current `0036 → 0038` Lab migration boundary at CI head `464e092d...`. The isolated PostgreSQL gate verifies upgrade, schema constraints/indexes, RLS/policy/privileges, downgrade and re-upgrade. Production Supabase execution remains a separate release action.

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

The reviewed functional slice is **preview verified at `0ade74d08f355e6ed95dcfc0048d320699557208`**:
1. Release Integrity — success.
2. Security Audit — success.
3. Assessment Capacity Guard — success.
4. Full PlaceAI CI — success.
5. Exact Vercel preview — READY.
6. Preview health release SHA — exact match.
7. Unauthenticated Lab status — HTTP 401.
8. Lab browser journey — passed in full CI.
9. Runtime error/fatal scan — no errors in the verification window.
10. Regression evidence — recorded, including the failed intermediate head and bootstrap repair.

This does **not** authorise production promotion. RV-005 (practice is not independent mastery) and RV-006 (migration/tenant verification) remain explicit limitations. The next product slice should close RV-005 with a bounded independent-assessment evidence path before adding broad curriculum surface area.

No aggregate quality number is used to hide these remaining limitations.


### RV-008 — historical empty-database migration replay is not a stable baseline
**Severity:** High for disaster recovery/new-environment bootstrap, not a blocker for the verified 0036 → 0038 production boundary  
**Finding:** revision `20260904_0001` calls current `Base.metadata.create_all()`. As models evolve, replaying that historical revision can create modern tables before later revisions expect to add them.

**Action:** the new CI gate does not make a false full-chain claim. It prepares the minimum pre-Lab schema, stamps `0036`, and exercises the exact deployed upgrade boundary through `0038`.

**Required future work:** introduce a reviewed fresh-environment/squashed baseline strategy without mutating deployed migration semantics, then test full bootstrap independently.

### RV-009 — media dependency is pinned to a yanked PyAV build
**Severity:** High dependency remediation  
**Finding:** CI reports `av==19.0.1` as yanked for a memory-corruption/double-free issue and recommends 19.0.2 or later.

**Action:** do not silently update a native media dependency without regression. Track a dedicated upgrade slice covering HR video, learning video, thumbnails/media-frame isolation and serverless bundle impact.
