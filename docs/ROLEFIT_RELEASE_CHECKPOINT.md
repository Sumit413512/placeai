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

## Isolated real evidence-path verification — 11 December 2026

This slice started from the unchanged draft #372 remote head
`bef72afde05ff9979ca7d0c6a12f065793d8dd48`. The evidence-path implementation and
tests are recorded locally in `1af42d0e2a0735559549848cf3a895110889d50a`; they were
not pushed, merged or deployed because the approved private-backup restore gate is
still open. Production, backup settings and real candidate data were not accessed.

The isolated in-memory scenario used the existing fictional campus candidates. The
first candidate had self-reported Python variables and SQL plus a correct assisted
Python-loops challenge; the second had only that assisted preferred-skill challenge.
Both candidates used the student consent API. A recruiter then created the match run,
read the persisted explanation, and the first candidate withdrew through the student
API. The historical recruiter view immediately hid the withdrawn candidate.

Observed results:

- Candidate 1: `47.5/100` overall evidence support, `30/100` required-evidence
  support, rank 1, and `all_required_met=false`. Python variables and SQL remained
  `self_reported`; Python loops remained `practice_observed`.
- Candidate 2: `32.5/100` overall evidence support, `0/100` required-evidence
  support, rank 2. Python variables and SQL were explicitly `unknown`, not failed;
  the preferred Python-loops practice did not satisfy either required skill.
- Every recruiter-visible proof is now carried as a criterion-bound structured record.
  The same-title/different-skill test confirmed that presentation text cannot cause a
  SQL record to support Python loops or vice versa.
- Neither self-report nor assisted practice produced `independently_assessed`
  evidence, so the strongest required-skill tier was unavailable in this run.

The already-live mock-assessment source was reviewed but is not eligible for the
RoleFit independent tier yet. Although it has server-keyed objective grading and
sandboxed coding evaluation, its persisted question/evaluation contract identifies
broad sections and categories, not a reviewed canonical skill tag for each question
plus criterion-specific provenance. Mapping a broad technical, programming, coding or
overall score to SQL/Python would overstate what was assessed. No draft subsystem was
imported. A future eligible source must persist a finalized attempt, server-controlled
rubric/version, canonical skill tag per assessed item, grading method, bounded score
and integrity/provenance state before the adapter can emit `independently_assessed`.

Verification deliberately excluded `scripts/benchmark_rolefit.py` and
`tests/test_rolefit_benchmark.py`. The targeted real-path/UI set passed `5/5`. The
broader non-benchmark RoleFit set passed `27`, with `2` dedicated-PostgreSQL retention
tests skipped because no dedicated PostgreSQL test service was supplied. `ruff check`,
`git diff --check`, Python bytecode compilation and the mirrored browser asset check
passed. Chromium exercised the recruiter explanation and student withdrawal UI.

Unresolved constraints: there is still no eligible live source for verifiable
criterion-level independent evidence, no real-world accuracy claim is supported by
this synthetic verification, and release promotion remains blocked until the approved
private backup is restored and verified in isolation.
