# Coding Lab / Builder Lab development tracker — 2026-12-04
Baseline: production commit 3197d0d9821cecde92a767f1a79acfa901b6e763, Vercel placeai-rxpp. Existing Learning Hub has owner-scoped notebooks, approved content, video progress, array readiness and study calendar. Existing student view registry and auth/tenant protections reused; retain course IDs and records. No homepage, login, resume, certification or institutional route changes.
- Phase 1 partial: two Python-subset lessons, deterministic integer execution and trace, prediction, debugging starter, challenge checks, bilingual concept text, authenticated preview route, bounded parsing/operations and existing account quota. Tests authored; CI not yet verified at commit time.
- Explicit limitation: no arbitrary Python execution, JS execution, physical-memory visualization, AI mentor, independent mastery claims or saved attempts. No new database tables or migrations applied. Preview database isolation not yet verified. Challenge checks are practice evidence only, not tamper-resistant certification.
- Pending next: isolated preview database; additive private attempt/evidence migration with ownership, idempotency, retention and cross-tenant tests; canonical skill taxonomy aligned with arrays.zero-based-indexing.v1; syntax highlighting and accessibility/browser checks; approved content, JavaScript tracing feasibility; grounded mentor.
- Builder Lab/First Pilot pending: separate workspace and project permissions, tasks, evidence, consent, owner moderation, Learn While Building integration. No fabricated pilots or teammates.
- Rollback: feature branch only, preview gate requires Vercel preview and exact branch, no production promotion. Revert isolated commit or remove preview; production baseline is unchanged. No new paid service; existing Vercel/DB requests have marginal cost; actual usage not measured. Full regression/security/accessibility and learning efficacy remain unverified.

## Follow-up implementation
Added private, versioned practice evidence (prediction/check counters, no raw source), per-owner idempotency, private single-owner projects and tasks, task-to-concept navigation and return to project. No collaboration, portfolio verification, market validation, AI mentorship or pilots yet. Added API integration and browser journey tests; CI results must be checked for exact new commit. Additive Alembic migration is authored, not applied to production. Prior preview /health returned HTTP 200, exact baseline feature SHA, database driver SQLite; unauthenticated lesson/status requests returned 401. Prior Security Audit, Release Integrity and Capacity Guard passed. No separate Supabase development branch was found. SQLite Vercel storage is temporary; do not enter sensitive data, and do not represent it as persistent production storage. No live database changed. New preview is still not a release candidate until durable isolated storage, real user journeys and full regression/security tests pass.

## Production activation gate
Production health directly verified: HTTP 200, database/configuration/email OK, deployed SHA 3197d0d. Read-only schema inspection confirmed Alembic 20261203_0036 and all three lab tables absent. This release preparation adds default-off PLACEAI_LABS_ENABLED, requires production PostgreSQL and successful reads of all new table columns, enforces auth, private no-store/noindex responses, and resets cross-session UI context. A PostgreSQL isolated durability/constraint test and expanded release-gate/browser tests are included. No production settings, database migrations or deployments modified at this point.
Release order: exact-commit CI and browser tests green; validate additive Alembic migration in isolated PostgreSQL; back up production and apply migration using existing Alembic process; verify table grants/RLS and existing health; stage production build with flag explicitly enabled; smoke-test student and nonstudent workflows; release only if verified. Rollback: disable flag and restore prior production deployment; retain additive tables to avoid loss of new records. No new service purchase. This is still the initial labs foundation, not the complete requested curriculum, AI, team or First Pilot feature set.

## Evidence vertical slice — 2026-12-04
Audit against the expanded product specification found the release to be a deliberately limited foundation, not the finished Coding Lab or Builder Lab. Existing Learning Hub, authentication, homepage, resume, certification, mock-interview and institutional routes remain outside this change set.

- Implemented in this slice: a third deterministic Python conditions lesson; five progressive, server-provided hint levels; unique evidence counting that prevents repeated identical submissions inflating practice; prerequisite-aware practice states and next-lesson recommendations; Builder task completion plus linked server-checked Coding Lab evidence; responsive three-panel Coding Lab styling; clickable evidence-backed learning missions; focused editor mode; reduced-motion-safe trace animation; evidence-backed Builder journey stages; and explicit review-preview branch gating.
- Security and privacy: the interpreter still executes no Python bytecode and exposes no host objects, imports, filesystem, network or application secrets. Raw student source remains absent from evidence storage. Existing owner isolation, request idempotency, quotas, rate limits and production fail-closed storage checks remain in place.
- Evidence meaning: `demonstrated` means one unique correct prediction and one unique passed deterministic challenge after prerequisites. It is not a mastery, employability, accreditation or learning-outcome claim.
- Database changes: none in this follow-up slice. It reuses the additive lab tables from migration `20261204_0037`; production migration and activation remain pending the existing release procedure.
- Still pending/blocked from release scope: JavaScript execution, a secure general-purpose execution service, AI mentor/provider orchestration, saved source attempts, full knowledge graph and spaced repetition, team collaboration, repository integrations, mentor reviews, First Pilot, public verified portfolios, institutional analytics and learning-effectiveness evidence. These remain unavailable and are not represented as complete.
- Verification status: targeted deterministic engine and authenticated API tests passed locally after implementation. Full regression, browser, CI and exact preview deployment results must be recorded before this slice can be considered preview-verified.
- Rollback: remove the review preview or revert this isolated slice. Production remains default-off and unchanged until separately authorized after exact-commit checks and durable PostgreSQL validation.

## Functions and call-stack slice — 2026-12-04
This follow-up extends the same restricted Python interpreter with one-parameter functions, local variables, bounded calls and verified return values. It adds the fourth mission, **Functions and parameters**, plus a call-stack panel driven directly by interpreter trace state. Recursive calls, nested functions, decorators, arbitrary calls, imports, attributes, host objects, filesystem and networking remain unavailable. Call depth, function count, program size, steps, integers and output stay bounded.

- Learning flow: predict the verified function output, inspect parameter binding and local variables in the call stack, debug an incorrect function, then pass a deterministic independent challenge.
- Evidence: the new challenge requires the expected output, global result and exact call/return trace events. Correct work remains prerequisite-aware practice evidence, not a mastery or employability claim.
- Interface: the existing execution visualizer now shows global scope or active function frames and local parameter values. The panel remains keyboard-readable and uses the PlaceAI blue palette.
- Data and release impact: no migration, new service, external runtime or production setting. Existing private evidence tables are reused; raw source is not retained. Production remains unchanged and the feature remains preview-gated.
- Verification at edit time: deterministic engine, authenticated workflow, interface-contract, JavaScript syntax, mirrored-asset and static-analysis checks passed locally. Full browser regression, exact-commit GitHub checks and corrected preview verification remain required before handoff.


## Canonical PlaceAI governance — 2026-12-05
This feature tracker is subordinate to the repository-wide control files: `AGENTS.md`, `docs/PLACEAI_MASTER_REQUIREMENTS.md`, `docs/PLACEAI_ARCHITECTURE.md`, `docs/PLACEAI_DESIGN_SYSTEM.md`, `docs/PLACEAI_DEVELOPMENT_TRACKER.md`, `docs/PLACEAI_TEST_MATRIX.md`, `docs/PLACEAI_REGRESSION_CHECKLIST.md`, `docs/PLACEAI_KNOWN_ISSUES.md` and `docs/PLACEAI_DEPLOYMENT_LOG.md`. Future lab work must update the canonical tracker and must distinguish implemented, verified, deployed and production-verified states.


## Builder discovery and validation evidence — 2026-12-06
The earlier statement that Builder had no market-validation workflow is superseded by a narrower, truthful first stage. Builder still does **not** claim independent market validation or a complete founder system.

- Added append-only discovery revisions for customer segment, current alternative, riskiest assumption and observable success signal.
- Added student-recorded validation evidence for interview/observation/survey/usability-test methods with bounded participant type and supports/mixed/challenges outcome.
- Every validation record is permanently linked to the discovery revision/assumption it tested.
- A new discovery revision resets the current-revision evidence state while retaining historical validation and its tested assumption.
- Validation cannot be recorded before discovery; future-dated evidence is rejected.
- No participant names/contact fields are required; UI warns against names/contact details/sensitive information.
- Evidence is explicitly student-recorded and not independent market proof, product-market fit, employment, mentor approval or investor approval.
- Retry idempotency, cross-student isolation, nonstudent denial, bounded project/revision/record counts and deterministic next-action semantics are covered.
- Alembic `20261206_0040` adds durable discovery/validation tables with project/discovery FKs, uniqueness/check constraints, indexes, RLS and least-privilege grants.
- Isolated PostgreSQL CI verifies upgrade through 0040, downgrade to 0039, downgrade to 0038 and re-upgrade.
- Browser regression covers Coding Lab → independent assessment → Virtual Company → Builder discovery → validation → learning-linked task → Skill Passport and mobile widths.
- Exact functional head: `72a61891e09688bc2c4f6765c3f7d952b76358f0`.
- Exact preview: `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f`; preview DB remains temporary SQLite.
- Production is unchanged at `d61baa79a4e3763e625aa79ce60182578facc1c3`.

### Next Builder slice
MVP/product brief revisions linked to the exact discovery revision. This begins the planning stage but still excludes team/repository/pilot/mentor/launch functionality.


## MVP product brief slice — 2026-12-06
Draft PR #367 adds the first persistent product-planning stage after discovery/validation.

GitHub-verified functional head: `bc6333d2a730332b9ecde8b47e8182036e805705`.

Implemented:
- validation-gated, append-only MVP brief revisions,
- server-owned discovery provenance,
- new-evidence review-needed state,
- stale-on-discovery-change state,
- current brief separated from historical revisions,
- bounded must-haves/non-goals/constraints and deterministic non-scoring state,
- append-only PostgreSQL runtime privileges via migration `0041`,
- production fail-closed storage readiness,
- browser journey and 768/390/320 responsive coverage,
- cache/mirror key `20261206-builder-mvp-brief2`.

Review corrections:
- current was removed from the `history` API collection,
- history filtering now happens before the 10-item cap,
- current/latest summary was separated from older history in the UI,
- client-controlled discovery provenance is explicitly rejected,
- branch contains the final recorded Chunk 9 base.

GitHub verification:
- CI/full browser regression: success,
- migration through 0041 with staged rollback/re-upgrade: success,
- Security Audit: success,
- Release Integrity: success,
- Capacity Guard: success,
- release hygiene: success.

Runtime verification remains incomplete:
- prior PR #367 preview `dpl_7ixnKvwpbt5AT3vAHQJbGPFcxoNB` at `3c5e075...` verified the earlier MVP runtime baseline,
- no Vercel deployment exists for the final `bc6333d...` head because the daily deployment/API quota is exhausted,
- keep PR #367 draft; do not call the slice preview-verified or production-ready.

Next slice is prepared only as an unattached plan: versioned product requirements and requirement→task traceability tied to the exact current MVP brief. Do not attach/start it until Chunk 10 receives exact-head preview verification.

Production remains unchanged.
