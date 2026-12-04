# PlaceAI development tracker

**Last updated:** 2026-12-05  
**Canonical repository:** `Sumit413512/placeai`

## Current verified release state

### Production
- Vercel project: `placeai-rxpp`
- Latest production deployment observed in this audit: `dpl_HC8GCbCuRABfWtBLesmv3K8xZhnv`
- Production source SHA: `d61baa79a4e3763e625aa79ce60182578facc1c3`
- Deployment state: READY
- Production contains Coding Lab/Builder Lab **early-access foundations**.
- This tracker does not claim the PR #350 enhancements are in production.

### Active preview / PR #350
- PR: #350 — *Advance PlaceAI labs evidence learning experience*
- Branch: `feat/placeai-labs-evidence-slice-20261204`
- Verified pre-governance head: `a4f6c0417f1d9de50b05495738c27a6033c8004b`
- Vercel deployment at that head: `dpl_4W91XCQzNxpNBaJCSfeQX2q3rYeJ`
- Deployment state: READY
- Preview health: HTTP 200, release SHA matches `a4f6c041...`, database/configuration OK, preview database driver SQLite, preview student ready.
- Unauthenticated `/coding-lab/status`: HTTP 401.
- GitHub checks at `a4f6c041...`: PlaceAI CI, Security Audit, Release Integrity and Assessment Capacity Guard all passed.

## Implemented and preview-verified at a4f6c041

### Coding Lab
- Restricted deterministic Python-subset interpreter; no Python bytecode execution.
- Variables/expressions.
- Loops/running totals.
- Conditions/decisions.
- One-parameter functions, local scope and bounded call stack.
- Editable examples.
- Prediction checks.
- Step trace.
- Variable before/after state.
- Call-stack display.
- Debug starter flow.
- Independent deterministic challenge.
- Five-level server-provided hints.
- Unique-evidence counting to prevent duplicate inflation.
- Prerequisite-aware practice state/recommendation.
- Responsive workspace and reduced-motion support.
- Owner-private evidence.

### Builder Lab
- Private owner-scoped projects.
- Private owner-scoped tasks.
- Task-to-concept links.
- Completion state.
- Project evidence summary based on task records and server-checked Coding Lab challenge evidence.
- No claim that this is yet a complete startup/founder workspace.

## Explicitly not complete
The following remain target capabilities and must not be represented as production-complete:
- JavaScript execution/tracing.
- General-purpose secure execution service.
- Complete competency/knowledge graph.
- Spaced repetition/retention engine.
- AI mentor orchestration for labs.
- Saved source/workspaces.
- Virtual Company.
- Independent formal competency certification.
- Skill Passport public verification.
- Team/cross-college collaboration.
- Repository integrations/code review workflow.
- Mentor/employer review.
- Earn & Learn marketplace.
- First institutional pilot.
- Learning-effectiveness evidence.
- Advanced institutional learning intelligence.

## Current priority sequence

### CHUNK 0 — permanent governance/control layer
**Status:** Implemented; exact-head verification pending  
Acceptance:
- Canonical master requirements committed.
- Architecture baseline/target committed.
- Design system committed.
- Test matrix committed.
- Regression checklist committed.
- Known-issues register committed.
- Deployment log committed.
- Root AGENTS contract committed.
- Existing lab tracker linked to canonical tracker.
- Exact-commit CI/preview rerun after documentation changes.

### CHUNK 1 — independently review current lab slice
**Status:** Testing  
Goal: validate that the existing four-mission Coding Lab and Builder evidence workflow meets its stated limited expectations.
Review:
- correctness and edge cases in interpreter,
- prerequisite/evidence semantics,
- duplicate-attempt handling,
- accessibility,
- mobile layout,
- browser journey,
- owner isolation,
- preview runtime/logs,
- design consistency with official palette,
- no regressions to existing approved features.

Material findings RV-001 through RV-004 have been corrected in the branch and regression coverage added. RV-005/RV-006 remain explicit scope/release limitations. See `docs/reviews/2026-12-05-labs-slice-independent-review.md`.

Do not add a new major feature until the exact corrected head passes all required verification gates.

### CHUNK 2 — next learning vertical slice
**Status:** Not started  
Candidate only after Chunk 1: arrays/lists with real state visualisation and a project-linked application task. Final scope must be selected from evidence, not from a desire to increase feature count.

### CHUNK 3 — durable isolated PostgreSQL lab verification
**Status:** Blocked/pending infrastructure validation  
Required before any stronger production evidence claim:
- validate migration on isolated PostgreSQL,
- verify constraints/indexes/ownership,
- test durability/restart,
- test cross-user and cross-tenant denial,
- verify rollback/flag behaviour.

### CHUNK 4 — first Virtual Company vertical slice
**Status:** Not started  
Must wait for shared evidence/assessment foundations and a clear state-machine design.

## Release rule
The active PR remains a draft until the current slice is independently reviewed and all exact-head required gates are green. Production promotion is a separate decision and must not happen automatically from this tracker.
