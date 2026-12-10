# RoleFit standalone release checkpoint

Status: **exact-head protected preview deployed; production remains unchanged**.
Pull request #372 head `cd381730ddaf2e951c14d52671cefe71ecc207b6`
targets the live PlaceAI parent and does not include the unrelated Builder Lab
stack from draft #370.

- Recruiters confirm role-specific weights and manually shortlist. RoleFit estimates
  evidence support, not hiring probability; it never accepts or rejects applicants.
- Scoring policy `rolefit-v3-required-first` keeps the weighted support score but
  ranks independent required evidence first, then required-evidence strength, then
  overall support. This fixes the reviewed case where preferred-only evidence could
  appear above a candidate with verified required evidence. Historical policy labels
  remain immutable; the change is not applied silently to prior runs.
- Candidates agree to share separately for the role revision. Withdrawal, grant
  expiry and account/application access changes immediately block the old result.
- PostgreSQL migration `20261207_rolefit_0005` adds a narrowly scoped retention
  function. It deletes at most 250 ended-share match snapshots at a time, including
  their shortlist decisions. It does not delete consent/withdrawal/invalidation
  records, role/run metadata, applications or student accounts. Backups follow the
  separate backup retention policy.
- Default off. PostgreSQL dry-run count (maximum 250, no identifiers):
  `SELECT public.placeai_rolefit_purge_ended_shares(true);`
  Never run on a live database before confirming the applicable retention policy.
  Once approved, enable the existing Render process worker with
  `PLACEAI_ROLEFIT_RETENTION_ENABLED=1`, independently of whether new access is
  enabled. It polls every 15 minutes when idle, or every five minutes after deleting
  a batch. Render sleep or outage pauses deletion, but never restores access.
- Exact-head GitHub CI, security, release-integrity and capacity gates passed on
  10 December 2026. The protected Vercel preview deployment
  `dpl_97PjwZwzM8qXcmyqa14PTwh9HDSp` is healthy, reports the exact release SHA,
  serves the v3 required-evidence interface, denies anonymous recruiter/student
  API access, and had no warning/error runtime logs during the verification window.
- The production database remains at Alembic `20261204_0037`. Read-only inspection
  confirmed all required parent tables, columns and PostgreSQL roles exist, with no
  conflicting RoleFit tables, triggers or functions.
- Production merge/migration is blocked until a restorable production export is
  verified. The 10 December scheduled database-recovery run passed its disposable
  synthetic drill, but its real `export` job was skipped; this is not a production
  recovery point. Do not treat the workflow's overall green status as backup proof.
- After that recovery gate: merge the exact reviewed head, keep hosted RoleFit access
  off, verify migration/health/routes, then allow only named synthetic accounts and a
  private synthetic job for the live smoke. Measure ranking usefulness separately
  using a consented pilot and held-out roles.

## Hosted rehearsal (default closed)
The hosted route requires matching `PLACEAI_ROLEFIT_HOSTED_PILOT=preview` or
`production`, an existing PostgreSQL database with automatic schema creation
disabled, and exact UUID lists in `PLACEAI_ROLEFIT_PILOT_RECRUITERS`,
`PLACEAI_ROLEFIT_PILOT_STUDENTS` (user IDs), and
`PLACEAI_ROLEFIT_PILOT_JOBS` (job IDs). Keep all flags unset until migrations,
database isolation, consent, worker operation, and the exact release are verified.
Use only identified synthetic accounts/jobs for release verification; these flags
are not authorization for a real-data pilot. Disable access by unsetting the hosted
pilot flag. Keep retention operating even if access is disabled.

The isolated PostgreSQL test verified 250-row batches, dry-run counts, shortlist
cascade, preservation of live shares and consent history, and least-privilege
operation. The app-level pilot tests verify that an out-of-scope applicant's
evidence is never fetched, even if they had consented in an earlier rehearsal.

Signed-in server evidence: synthetic recruiter and student logged in through the
real local HTTP auth routes. The recruiter confirmed criteria, the student opted
in, the recruiter ran matching and recorded a manual shortlist, and the original
run returned no candidate after withdrawal. The corresponding Chromium journey is
included for hosted CI; local Chromium exited on navigation before it could test
this workflow (the same failure occurs on the unchanged browser smoke check).

## Quality measurement and external reference review

The held-out synthetic benchmark contains 3 fictional roles, 12 candidates and 36
criterion verdicts. Run `python scripts/benchmark_rolefit.py`. It measures criterion
verdict accuracy against manually authored expectations, pairwise ranking agreement,
evidence-attribution integrity and deterministic output under reversed evidence order.
These checks validate the policy implementation only; they do not establish real-world
hiring accuracy.

The product review also considered
[RecruitSheriff](https://github.com/Swaraj-Mandre/RecruitSheriff) as an external design
reference. PlaceAI adopts only the general principles of evidence-traceable explanations,
separating must-have gaps from the overall score, privacy-aware review and measured
evaluation. No RecruitSheriff code, model, training data, score formula, screenshots or
performance claims are copied. PlaceAI keeps its own consent, institution scope,
append-only audit trail, deterministic evidence policy and manual decision boundary.

Before any accuracy claim, run a consented held-out pilot with at least two independent
human reviewers. Pre-register the role rubric and report counts plus precision@5,
precision@10, qualified-candidate recall, missed-qualified count, pairwise ranking
agreement, missing-evidence rate, consent rate and median recruiter review time. Split by
held-out role, not random candidate rows from the same role.
