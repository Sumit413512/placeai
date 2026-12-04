# PlaceAI deployment log

This log records observed deployment evidence. It does not authorise promotion.

## 2026-12-05 audit baseline

### Production
- Project: `placeai-rxpp`
- Deployment ID: `dpl_HC8GCbCuRABfWtBLesmv3K8xZhnv`
- State: READY
- Git ref: `main`
- Git SHA: `d61baa79a4e3763e625aa79ce60182578facc1c3`
- Commit message begins: `Release Coding Lab and Builder Lab early-access foundations`
- Meaning: early-access labs foundation is in production. PR #350 enhancements are not thereby production.

### PR #350 preview before governance-file commits
- PR: #350
- Branch: `feat/placeai-labs-evidence-slice-20261204`
- SHA: `a4f6c0417f1d9de50b05495738c27a6033c8004b`
- Deployment ID: `dpl_4W91XCQzNxpNBaJCSfeQX2q3rYeJ`
- Deployment state: READY
- Health: HTTP 200
- Health release SHA: exact match to `a4f6c041...`
- Preview DB driver reported: SQLite
- Preview student ready: true
- Unauthenticated `/coding-lab/status`: HTTP 401
- GitHub Actions observed:
  - PlaceAI CI: success
  - PlaceAI Security Audit: success
  - PlaceAI Release Integrity: success
  - PlaceAI Assessment Capacity Guard: success
- Production impact from this preview: none.

## Required entry for every future preview
Record:
- date,
- branch,
- exact SHA,
- deployment ID,
- state,
- health SHA,
- relevant CI conclusions,
- browser journey result,
- security/permission result,
- runtime error scan,
- unresolved blockers.

## Required entry for production
In addition to the above record:
- production authorisation,
- staged production build ID where applicable,
- rollback candidate,
- canonical domain smoke,
- direct Vercel origin smoke,
- database migration/version,
- post-deploy error scan,
- monitoring gaps.

Never write "production verified" without exact-deployment post-release checks.
