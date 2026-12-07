# RoleFit standalone release checkpoint

Status: **local release candidate; not deployed**. This targets the live PlaceAI
parent and does not include the unrelated Builder Lab stack from draft #370.

- Recruiters confirm role-specific weights and manually shortlist. RoleFit estimates
  evidence support, not hiring probability; it never accepts or rejects applicants.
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
- Still required: actual signed-in end-to-end test, exact hosted preview, production
  backend migration/route verification, synthetic-only live smoke. Measure ranking
  usefulness separately using a consented pilot and held-out roles.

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
