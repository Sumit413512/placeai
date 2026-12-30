# PlaceAI Engineering Execution Tracker

Last updated: 2026-12-30

## Agreed delivery scope

Build and harden the student, company, job, hiring-intelligence, skill-gap, learning-resource, email, administration, security and scalability capabilities.

Out of scope for this programme:
- Employer subscriptions, packages, invoices and company billing.
- DB Infotech referral commissions, enrolment attribution and payouts.

Deferred until the final verification phase:
- Login-enabled demo company and demo student accounts.
- Large synthetic datasets (including 5,000 students).
- Full browser end-to-end, security and stress/load certification.

Small focused regression checks remain part of implementation PRs so each code change can be reviewed safely.

## Production baseline (read-only inspection)

| Component | Identified target | Baseline |
|---|---|---|
| Source of truth | GitHub `Sumit413512/placeai` / `main` | `0e074f7ce540197e93c80a219902b179550ff372` |
| Canonical web project | Vercel `placeai-rxpp` | Latest production deployment is READY for the baseline commit; `www.placeai.in` is attached |
| API / recovery service | Render `placeai-production` | Live, branch `main`, one instance, Free plan, auto-deploy on commit |
| Recovery proxy | Render `placeai-recovery` | Separate legacy recovery branch; auto-deploy disabled; not a release target |
| Database | Supabase project `cnpsvfpcxbrygynihlxs` | Read-only inspection reported PostgreSQL 17.6 and Alembic revision `20261225_0038`, matching the latest source migration |

No production database writes, migrations, environment-variable edits, merges or deployments were made during baseline inspection.

### Release-gate issue recorded

On 2026-12-30, the canonical Vercel custom domain and the Vercel origin each passed all 21 security-surface checks. The combined security-surface workflow failed because the separate Render endpoint timed out. The Render convergence workflow repeatedly received HTTP 429 from `https://placeai-production.onrender.com/health` for its retry window.

This is an infrastructure availability/rate-throttling blocker on the Render service, not a reason to weaken the checks. Before a release checkpoint, confirm Render health and both deployment SHAs; investigate the Render rate limiting separately if it persists.

## Database provisioning checkpoint (2026-12-30)

- Supabase owner migrations applied in order: `20261230183519` (processing queue / control) and `20261230183528` (candidate ranking runs / results).
- All four tables exist; the queue-control singleton row exists.
- The dependency-free SQL access contract passed for RLS, runtime and service-role grants, anon/authenticated denials, PUBLIC grants and exact runtime policies across all four tables.
- Supabase security, performance and health advisor reported no issues after provisioning.
- The Alembic version marker remains `20261225_0038` until Render deploys this source revision; revisions `20261230_0039` and `20261230_0040` will validate the pre-provisioned schema under the restricted runtime role.
- Worker feature flags have not been enabled. No queue jobs were submitted and no student/application rows were changed by the migration.

## Phase 0 — baseline and architecture map

- [x] P0-01 Confirm GitHub repository, current `main` revision and deployed Vercel project.
- [x] P0-02 Identify Render production and legacy recovery services.
- [x] P0-03 Identify the PlaceAI Supabase project and read current Alembic revision.
- [x] P0-04 Inspect FastAPI startup, active routers and replacement/legacy route handling.
- [x] P0-05 Inspect DB engine, pool settings, Vercel/Render runtime differences.
- [x] P0-06 Map current assessment/learning workers and missing general-purpose work queues.
- [x] P0-07 Inspect storage, resume processing, AI provider and Brevo integration boundaries.
- [x] P0-08 Inspect latest release-gate failures and record infrastructure warnings.

## Batch 1 — recruiter data-access and query scalability

Branch: `feature/placeai-recruiter-query-scalability`

- [x] B1-01 Replace recruiter dashboard relationship loading with database-side job and application aggregates.
- [x] B1-02 Replace recruiter analytics full-object loading with SQL counts/average and narrow skill-column iteration.
- [x] B1-03 Bound the legacy applicant-list endpoint with validated status filtering, offset/limit and pagination headers while preserving its JSON-array response.
- [x] B1-04 Eager-load the job/recruiter and student/resume relationships needed by recruiter applicant responses.
- [x] B1-05 Add focused regression coverage for ordering, pagination, status validation, recruiter ownership and dashboard/analytics totals.

Implementation status: recruiter-scoped SQL aggregates, bounded applicant pagination and eager-load fixes are committed. The full CI suite and source-contract, security, release-integrity and capacity checks passed on `1bf94e68c951fda23c29ae92c76583181bc1f689`.

## Next development batches

### Batch 2 — durable background processing foundation
- [x] B2-01 Define a reusable, durable processing-job lifecycle with queued/running/retrying/complete/failed states.
- [x] B2-02 Add idempotent admission, globally serialized claims, expiring leases, heartbeat fencing and bounded retries.
- [x] B2-03 Add a PostgreSQL-only worker runner, handler registry, graceful shutdown and optional Render in-process startup (disabled by default).
- [x] B2-04 Add queue indexes, owner scoping metadata and a Supabase RLS/privilege-verifying migration.
- [x] B2-05 Add focused queue/worker regression coverage and execute a dependency-free Supabase SQL RLS/privilege contract for both queue tables and both candidate-ranking tables.

Implementation status: queue foundation and worker entry points are committed. Owner-level Supabase migrations `20261230183519` and `20261230183528` have been applied and verified; the Render runtime still needs to pass the Alembic schema check after the application release. Worker activation remains off.

### Batch 3 — AI ranking workflow
- [x] B3-01 Add job-level ranking-run lifecycle, immutable applicant snapshots and a one-active-run-per-job database guard.
- [x] B3-02 Queue batches through the durable processing worker while retaining the synchronous endpoint for compatibility.
- [x] B3-03 Reuse privacy-reduced prompts and strict response validation; record prompt/provider/model versions.
- [x] B3-04 Persist intermediate results privately and publish visible scores only after the full snapshot completes.
- [x] B3-05 Add recruiter-owned progress polling and idempotent duplicate-start behavior.
- [x] B3-06 Preserve the existing synchronous fallback while background processing is feature-flagged off; bound the UI's active polling window.

Implementation status: code and tests are committed; full CI and all companion release checks passed on `1bf94e68c951fda23c29ae92c76583181bc1f689`. Supabase tables/indexes/RLS are provisioned; the branch includes the ordered Alembic migrations. Async ranking remains feature-flagged off until the post-deploy worker validation checkpoint.

### Batch 4 — resume and skill-gap intelligence
- [x] B4-01 Reuse the local resume evidence engine for role-specific quoted evidence with documented, partial, not_found and not_reviewed states.
- [x] B4-02 Apply existing skill aliases to job requirements and preserve compatibility while separating profile claims from resume evidence.
- [x] B4-03 Add separate job-specific mock-interview context without treating overall scores as proof of individual skills.
- [x] B4-04 Surface an on-demand skill-evidence review inside the student opportunity details view, with evidence excerpts and separate assessment context.
- [x] B4-05 Add a private, no-cache PDF generated from the same student-owned evidence report and expose the download action in the student opportunity view.
- [ ] B4-06 Add versioned report history and prioritised, curated resource recommendations.

Implementation status: evidence-aware JSON API, on-demand student opportunity UI and authenticated PDF download are committed with focused coverage. Full CI passed. No student data is changed; raw resume content is not sent to the optional resource-suggestion model.

### Batch 5 — email automation and platform UX
- [ ] B5-01 Build durable email outbox and worker delivery.
- [ ] B5-02 Split transactional reports from optional marketing recommendations.
- [ ] B5-03 Add consent, unsubscribe, bounce and suppression handling.
- [ ] B5-04 Improve recruiter, student and institution dashboards around the core workflow.

### Batch 6 — technical hardening
- [ ] B6-01 Review file storage and move large private documents away from database rows where practical.
- [ ] B6-02 Review remaining high-volume SQL, indexes and query plans.
- [ ] B6-03 Strengthen tenant isolation, document permissions and audit coverage.
- [ ] B6-04 Improve observability, backup/recovery and deployment parity.
- [ ] B6-05 Remove only confirmed dead or duplicate code related to completed work.

### Final phase — demo and complete verification
- [ ] Create isolated demo company, institution and login-enabled synthetic accounts.
- [ ] Generate and label 5,000 synthetic student records in staging.
- [ ] Verify full company-to-student hiring and development journeys.
- [ ] Run security, privacy, concurrency, queue-failure and provider-failure scenarios.
- [ ] Run 100 / 500 / 1,000 / 5,000 student load profiles and document actual capacity.
- [ ] Fix critical/high findings and rerun regression checks.
- [ ] Verify production release SHAs, migrations, health and core live journeys.

### Checkpoint source review
- [x] Confirm `app/static/app.js` and `public/static/app-core.js` are byte-identical.
- [x] Confirm `app/static/opportunities.js` and `public/static/opportunities.js` are byte-identical.
- [x] Align ORM and migration names for the candidate-ranking processing-job index.
- [ ] Complete full CI at the final branch SHA and review any remaining failures.
- [ ] Add the owner-provisioning SQL to the tracked Supabase migrations and apply it before the Render release; allow Render's restricted `alembic upgrade head` to verify revisions 0039/0040.

## Release checkpoint procedure (every 3–4 substantial batches)

1. Review the complete feature-branch diff and migration impact.
2. Run GitHub CI and applicable focused checks; block promotion on failures.
3. Review the PR and confirm that no unrelated changes or secrets are included.
4. Merge/promote the approved release to `main` at the agreed checkpoint.
5. Verify the Vercel production deployment and canonical domain.
6. Verify Render deployment and health; confirm whether its current Free-plan rate limiting has cleared.
7. Confirm both services report the intended release SHA and database revision.
8. Report completed tasks, CI evidence, deployment IDs/SHAs, outstanding blockers and next batch.

No batch is marked live merely because a branch commit or PR exists.
