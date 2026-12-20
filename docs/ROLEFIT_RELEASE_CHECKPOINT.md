# RoleFit standalone release checkpoint

Status: **evidence-path release candidate published; production remains unchanged**.
Pull request #372 targets the live PlaceAI parent and does not include the
unrelated Builder Lab stack from draft #370. The independently assessed tier
remains unavailable unless a criterion-specific, verifiable assessment source is
connected; self-report and assisted practice are not promoted to that tier.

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
- Private recovery run `48888794315` produced a fresh encrypted production public-
  schema export, restored it into isolated PostgreSQL 17.12, applied all six RoleFit
  migrations, verified RLS/least privilege/runtime retention access, exercised the
  restricted Render startup no-op, rolled back to `20261204_0037` with zero RoleFit
  residue, and removed temporary restore-only key material. The encrypted manifest
  and three chunks were independently downloaded from the approved private Drive,
  hash-checked, reconstructed and matched to the restored archive. A new recovery
  point less than two hours old is still required immediately before production
  migration.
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
broader non-benchmark RoleFit set passed `27`; at that checkpoint, `2` dedicated-
PostgreSQL retention tests were skipped because no dedicated PostgreSQL test service
was supplied. The follow-up below closes those two skips. `ruff check`,
`git diff --check`, Python bytecode compilation and the mirrored browser asset check passed.
Chromium exercised the recruiter explanation and student withdrawal UI.

Unresolved constraints: there is still no eligible live source for verifiable
criterion-level independent evidence and no real-world accuracy claim is supported by
this synthetic verification. Production promotion also requires a fresh recovery
point and a genuinely independent approval on the exact release head; self-approval
must not substitute for that review.

## Remote publication and production-shaped recovery — 12 December 2026

The three preserved local commits remain unchanged:

- `1af42d0e2a0735559549848cf3a895110889d50a`
- `b1dbf9302539eed86cfe97c1f8dccbd9bccbfbd7`
- `704fc73ebed97e56b965377729e77985088b2bb6`

Their exact file trees were published to the existing PR #372 branch as connector-
authored equivalents because the executor did not retain GitHub CLI credentials:

- `1af42d0e...` tree -> `6e6ebd11f4063eba917018dd692a3a37cfa801ef`
- `b1dbf930...` tree -> `0060743e0a58d2016e3e9baa8224016dad2547fd`
- `704fc73e...` tree -> `6a1e7e1c1553c0c5fba9f85c9eeb6eacec6d28d2`

Tree SHA equality was checked before each remote commit was created, so code, tests and
documentation are byte-equivalent even though commit metadata and therefore commit
IDs differ. The release branch update used an expected-head lease from
`bef72afde05ff9979ca7d0c6a12f065793d8dd48`; no force update was used.

Recovery run `48888794315` used the exact then-current migration tree, whose contents
are unchanged by the evidence-path commits above. It verified 72 source tables -> 72
restored -> 78 after RoleFit -> 72 after rollback; all six RoleFit tables had RLS,
the six runtime policies and least-privilege ACLs matched the contract, and the purge
function ran through the restricted runtime role. This closes the earlier isolated-
restore gap but does not waive the fresh-backup or independent-review release gates.

## Disposable PostgreSQL retention verification — 11 December 2026

This is local verification layered on preserved commits
`1af42d0e2a0735559549848cf3a895110889d50a` and
`b1dbf9302539eed86cfe97c1f8dccbd9bccbfbd7`. It is separate from remote draft #372,
which remained at `bef72afde05ff9979ca7d0c6a12f065793d8dd48`. Nothing was pushed,
merged or deployed, and no hosted/existing database, production access, backup
configuration, real candidate data or benchmark was used.

The repository pins PostgreSQL major version 17 in both `.github/workflows/ci.yml`
(`postgres:17`) and `docker-compose.yml` (`postgres:17-alpine`). Because the executor
had no Docker, Podman or PostgreSQL installation, an unprivileged disposable copy of
PostgreSQL `17.12-0+deb13u1` was downloaded from the pinned Debian snapshot
`20261207T160000Z`, unpacked under `/tmp/placeai-rolefit-pg.luJHYa`, and initialized
with locale `C`, UTF-8 and synthetic superuser `placeai_local`. Package SHA-256 values:

- `postgresql-17_17.12-0+deb13u1_amd64.deb`:
  `72443dcedfa0bdfa79dafdf414c18498b89929eeee1555e987c87154f3082fea`
- `postgresql-client-17_17.12-0+deb13u1_amd64.deb`:
  `53466b127f3f6e95c7a30352db7fcdd7b83d2143a03efbdcd005032b5047aa83`

Preparation commands (APT state/cache and all database files were disposable):

```bash
tmp_root=/tmp/placeai-rolefit-pg.luJHYa
/usr/bin/apt-get \
  -o Dir::State=$tmp_root/apt/state \
  -o Dir::Cache=$tmp_root/apt/cache \
  -o Dir::Etc::sourcelist=$tmp_root/apt/direct.list \
  -o Dir::Etc::sourceparts=$tmp_root/apt/etc/parts \
  -o Dir::Etc::parts=$tmp_root/apt/etc/parts \
  -o APT::Get::List-Cleanup=0 update
(cd $tmp_root/packages && /usr/bin/apt-get \
  -o Dir::State=$tmp_root/apt/state \
  -o Dir::Cache=$tmp_root/apt/cache \
  -o Dir::Etc::sourcelist=$tmp_root/apt/direct.list \
  -o Dir::Etc::sourceparts=$tmp_root/apt/etc/parts \
  -o Dir::Etc::parts=$tmp_root/apt/etc/parts \
  download postgresql-17 postgresql-client-17)
for package_file in $tmp_root/packages/*.deb; do
  dpkg-deb -x "$package_file" $tmp_root/root
done
$tmp_root/root/usr/lib/postgresql/17/bin/initdb \
  --pgdata=$tmp_root/data --username=placeai_local \
  --auth-local=trust --auth-host=reject --encoding=UTF8 --locale=C
```

The sandbox disallows Unix-domain socket creation, so the accepted run used only
loopback TCP on port `55432`, disabled Unix sockets, and supplied a temporary HBA file
containing only `127.0.0.1/32 trust` rules. PostgreSQL start, readiness, version check,
pytest and shutdown were kept in one guarded executor command because detached child
processes are intentionally terminated at the end of a command cell:

```bash
set -euo pipefail
pg_root=/tmp/placeai-rolefit-pg.luJHYa/root/usr/lib/postgresql/17/bin
pg_data=/tmp/placeai-rolefit-pg.luJHYa/data
pg_log=/tmp/placeai-rolefit-pg.luJHYa/postgres.log
cleanup() {
  "$pg_root/pg_ctl" --pgdata="$pg_data" --mode=fast --wait stop >/dev/null 2>&1 || true
}
trap cleanup EXIT
"$pg_root/pg_ctl" --pgdata="$pg_data" --log="$pg_log" \
  --options="-F -p 55432 -h 127.0.0.1 -c unix_socket_directories='' -c hba_file=/tmp/placeai-rolefit-pg.luJHYa/pg_hba_tcp.conf" \
  --wait start
"$pg_root/pg_isready" --host=127.0.0.1 --port=55432 \
  --username=placeai_local --dbname=postgres
"$pg_root/psql" --host=127.0.0.1 --port=55432 \
  --username=placeai_local --dbname=postgres --tuples-only --no-align \
  --command="SELECT current_setting('server_version'), current_database(), current_user;"
TEST_POSTGRES_URL='postgresql+psycopg://placeai_local@127.0.0.1:55432/postgres' \
  uv run --with-requirements requirements.txt \
  --with-requirements requirements-dev.txt \
  pytest -vv tests/test_rolefit_retention_postgres.py
```

Accepted outcome: PostgreSQL reported
`17.12 (Debian 17.12-0+deb13u1)|postgres|placeai_local`; pytest collected exactly two
tests and reported `2 passed in 0.58s`, with no skip. The guarded cleanup stopped the
server; a subsequent `pg_ctl status` reported `no server running`.

Coverage closed by the two actual PostgreSQL tests:

- `test_rolefit_retention_bound_cascade_permissions_and_idempotence` applied actual
  migration `20261207_rolefit_0005`; verified 250-row dry-run/bounded deletion,
  null-input safety, the remaining 5 ended rows, idempotent zero result, shortlist
  cascade, preservation of the one live/regranted match, all 257 consent events and
  the invalidation record, denial of direct runtime `DELETE`, denial of function
  execution to `anon`/`authenticated`, RLS-compatible execution and downgrade.
- `test_rolefit_release_removes_broad_production_defaults` applied actual migrations
  `20261207_rolefit_0001` through `0005` and hardening migration
  `20261208_rolefit_0006`; verified removal of broad RoleFit table/function privileges,
  preservation of an unrelated existing `jobs` privilege, permitted runtime read and
  retention dry-run, and fail-closed detection of an inherited unexpected `DELETE`
  grant.

An earlier discarded infrastructure attempt started PostgreSQL in a separate executor
cell; the executor terminated that background process before pytest, so both tests ran
without skipping but failed with `connection refused`. No assertion or migration was
reached in that attempt. Keeping the server and pytest in the same guarded command
resolved the harness lifecycle issue and produced the accepted result above.
