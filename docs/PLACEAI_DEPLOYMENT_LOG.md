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


## 2026-12-05 PR #350 independent-review verification

### Intermediate head that correctly failed CI
- SHA: `d993c5708d991a935664254e8cc220a3a2f1b829`
- Vercel preview: `dpl_DA5nhSmGuLTytZE3gR431FQqN8Uh` — READY and healthy.
- Release Integrity: success.
- Security Audit: success.
- Assessment Capacity Guard: success.
- PlaceAI CI: **failure**.
- Root cause: a mirroring change accidentally replaced `public/static/app.js` (the production bootstrap loader) with the application runtime. Broad regression tests correctly detected missing bootstrap sentinel, deduplication behavior and preserved workspace/roadmap assets.
- Action: restored the verified bootstrap contract; kept the updated runtime only in `public/static/app-core.js`; bumped Lab/Core cache versions.
- Production impact: none.

### Repaired exact functional head
- SHA: `0ade74d08f355e6ed95dcfc0048d320699557208`
- Branch: `feat/placeai-labs-evidence-slice-20261204`
- Deployment ID: `dpl_HNdbdLRGjEStSZ8cwxtcVyNHERAo`
- Deployment: READY.
- Health: HTTP 200.
- Health release SHA: exact match to `0ade74d...`.
- Database/configuration: OK.
- Preview DB driver: SQLite.
- Preview student ready: true.
- Unauthenticated `/coding-lab/status`: HTTP 401.
- Served production bootstrap sentinel: present.
- Versioned `app-core.js`: present.
- Versioned Lab CSS: present.
- Workspace experience and career-roadmap bootstrap assets: present.
- Progressive Learn / Debug / Challenge runtime markers: present.
- Canonical PlaceAI Lab palette tokens: present.
- Runtime error/fatal scan: no errors in the verification window.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- CI evidence includes `tests/test_labs_browser.py: OK`, critical Python static analysis success and release hygiene: `RELEASE CHECK PASSED`.
- Production impact: none. Production remains on `d61baa79a4e3763e625aa79ce60182578facc1c3`.


## 2026-12-05 PR #350 independent-assessment verified preview
- Functional SHA: `8ed15fa3623c4f56bab66f3910f9f8b1c0334672`
- Exact Vercel preview: `dpl_2VpzzNHrmgRrFbsaiw5JAoq443GY`
- Preview state: READY.
- Health release SHA: exact match to `8ed15fa...`.
- Preview database: isolated SQLite by design.
- Anonymous `/coding-lab/status`: HTTP 401.
- Production bootstrap sentinel: present.
- Runtime assets: `app-core.js?v=20261205-independent-assessment4` and matching Lab CSS served.
- Progressive Learn / Debug / Challenge practice remains present.
- Independent verification workspace served with pause/resume, concept-scoped hint lock and narrow evidence wording.
- Runtime error/fatal scan: no errors in verification window.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- CI evidence: `tests/test_labs_browser.py: OK`; critical Python static analysis: `All checks passed!`; release hygiene: `RELEASE CHECK PASSED`.
- Production impact: none. Production remains unchanged.
- Remaining persistence limitation: preview success does not verify the Alembic migration chain or durable production PostgreSQL behavior.


## 2026-12-05 PR #350 PostgreSQL migration boundary verification
- CI SHA: `464e092d0e4e113ab02f6886bfe9cdf0aeac54a4`
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- Isolated PostgreSQL migration evidence:
  - prepared minimum schema for revision `20261203_0036`,
  - Alembic stamped `20261203_0036`,
  - upgraded `20261203_0036 → 20261204_0037`,
  - upgraded `20261204_0037 → 20261205_0038`,
  - verifier reported `PlaceAI migration verification: head 0038 OK`,
  - downgraded `20261205_0038 → 20261204_0037`,
  - verifier reported `downgrade to 0037 OK`,
  - re-upgraded `0037 → 0038`,
  - verifier again reported `head 0038 OK`.
- Migration verifier checks assessment columns, unique constraint, owner indexes, foreign key, RLS, runtime policy and role privileges.
- Full regression evidence after migration gate:
  - `tests/test_labs_browser.py: OK`,
  - critical Python static analysis: `All checks passed!`,
  - release hygiene: `RELEASE CHECK PASSED`.
- Production impact: none.


## 2026-12-05 PR #352 Virtual Company first-slice verification
- Functional SHA: `23abe4ed1ee98a5a867a880f4932e1da024b075f`
- Branch: `feat/virtual-company-first-slice-20261205`
- Stacked draft PR: #352
- Exact preview deployment: `dpl_BDkfmQvGuuwbFMjK3r5JeaQVeAxf`
- Preview state: READY.
- Health: HTTP 200; release SHA exactly `23abe4ed1ee98a5a867a880f4932e1da024b075f`.
- Preview persistence: SQLite and explicitly temporary; no durable-preview claim.
- Anonymous `/virtual-company/status`: HTTP 401, `private, no-store`, `noindex, nofollow`.
- Protected production bootstrap sentinel: present.
- Served runtime assets: `app-core.js?v=20261205-virtual-company4` and matching Lab CSS.
- Served runtime contains the corrected stage semantics: Onboard current before start but not completed; completed stages are marked separately.
- Canonical PlaceAI navy/blue/white Lab palette remains in use.
- Runtime error/fatal scan: no errors in the verification window.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- Isolated PostgreSQL migration gate verified revision `0039`, including Virtual Company state/attempt checks, active-session uniqueness, indexes/FKs, RLS, runtime policy, browser-role denial, downgrade to `0038`, and re-upgrade.
- Full browser regression covers Coding Lab → independent assessment → Virtual Company → Builder Lab, review-state refresh recovery, completion recovery and mobile widths.
- Production impact: none. Production remains unchanged.


## 2026-12-05 PR #354 private Skill Passport evidence verification
- Functional SHA: `65d0aaeef9c0225330e4ed281ec55dac914424d3`
- Stacked draft PR: #354
- Verification mirror: PR #355
- Exact preview deployment: `dpl_DjnSu8cZC3pEK4ncR9kPZqGrBNEC`
- Preview state: READY.
- Health: HTTP 200; release SHA exactly `65d0aaee...`.
- Preview database: isolated SQLite by design; no durable-preview claim.
- Anonymous `/skill-passport/status`: HTTP 401 with `private, no-store` and `noindex, nofollow`.
- Protected production bootstrap sentinel: present.
- Served runtime assets: `app-core.js?v=20261205-skill-passport3` and matching Lab CSS.
- Served UI includes private/non-scoring wording, supportable counts + historical record disclosure, task-created provenance label, unavailable/mismatch provenance warnings and canonical PlaceAI palette tokens.
- Runtime error/fatal scan: no errors in verification window.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- Isolated PostgreSQL gate successfully retained the `0036 → 0037 → 0038 → 0039` migration chain, downgrade/re-upgrade checks and database security assertions.
- CI evidence includes `tests/test_labs_browser.py: OK`, critical Python static analysis `All checks passed!`, and release hygiene `RELEASE CHECK PASSED`.
- Production impact: none. Production remains on `d61baa79a4e3763e625aa79ce60182578facc1c3`.
- Later PR #354 head `24edc8e87decdfea699cf75970f2c70ca9754815` only consolidates duplicate tests; the verified product/runtime behavior is represented by the functional SHA above.


## 2026-12-05 PR #356 evidence-grounded Mock Interview verification
- Functional SHA: `3c04f7b420011d744a78c44a44d42628e2105367`
- Stacked draft PR: #356
- Verification mirror: PR #357
- Exact preview deployment: `dpl_H6kDvzoQL7mwmatk8fNyhb4uL79g`
- Preview state: READY.
- Health: HTTP 200; release SHA exactly `3c04f7b4...`.
- Preview database: isolated SQLite by design; no durable-preview claim.
- Mock Interview page serves cache-busted assets `mock-interview.css?v=20261205-evidence-defence1` and `mock-interview.js?v=20261205-evidence-defence1`.
- Evidence-aware preflight notice is present and explicitly states that the record does not add points.
- Anonymous `/mock-interview/jobs`: HTTP 401.
- Runtime JS contains evidence-questioning metadata handling and preflight visibility controls.
- Runtime CSS contains canonical PlaceAI palette-backed evidence notice styling.
- Runtime error/fatal scan: no errors in the verification window.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- Full pytest progression reached 100% after the provider-outage fallback deadlock was fixed.
- Critical Python static analysis: `All checks passed!`.
- Browser contract evidence includes `tests/test_labs_browser.py: OK`.
- Release hygiene: `RELEASE CHECK PASSED`.
- Regression finding: the original practice fallback could loop forever once the small semantic-dedup pool was exhausted during AI-provider failure. The corrected implementation uses bounded continuity prompts, exact duplicate protection and a hard attempt cap; a dedicated regression test now protects termination.
- Production impact: none. Production remains on `d61baa79a4e3763e625aa79ce60182578facc1c3`.


## 2026-12-05 PR #360 Resume/ATS Skill Passport evidence-alignment verification
- Functional SHA: `119a8053de820d0b249cedfd9005d1422acfe2d3`
- Stacked draft PR: #360
- Verification mirror: PR #361
- Exact preview deployment: `dpl_6DnprA22PcawLqy3R36MaZRMyqX3`
- Preview state: READY.
- Health: HTTP 200; release SHA exactly `119a8053...`.
- Preview database: isolated SQLite by design; no durable-preview claim.
- Public shell serves `app.js?v=20261205-resume-passport1` and `app.css?v=20261205-resume-passport1`.
- Protected bootstrap sentinel: present.
- Protected bootstrap loads `app-core.js?v=20261205-resume-passport1`.
- App/public workspace JS and CSS mirrors remain intact.
- Served runtime contains the separate PlaceAI evidence-alignment panel with assessed/simulated, student-recorded-project and unsupported categorical states.
- UI explicitly states that evidence does not change ATS score.
- Anonymous `/students/resume/evidence`: HTTP 401, `private, no-store`, `noindex, nofollow`.
- Runtime error/fatal scan: no errors in verification window.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success.
- PlaceAI CI: success.
- Isolated PostgreSQL/Alembic gate remains green through revision `0039`.
- Critical Python static analysis: `All checks passed!`.
- Browser/static evidence includes `tests/test_labs_browser.py: OK` and `tests/test_resume_vault_browser.py: OK`.
- Release hygiene: `RELEASE CHECK PASSED`.
- Score-separation regression evidence: the same PDF/target remains 66/100 before and after adding valid Python assessment evidence; an unchanged revised PDF also remains 66/100. The existing browser flow still reaches revised PDF 100/100 only after the resume text itself adds the missing Redis evidence.
- Explicit-mapping evidence: Python/Variables may map through current supported concept provenance; SQL/FastAPI/cloud do not receive PlaceAI evidence without an explicit mapping.
- Production impact: none. Production remains on `d61baa79a4e3763e625aa79ce60182578facc1c3`.


## 2026-12-06 PR #363 Career Roadmap evidence-aware starting-point verification
- Draft PR: #363.
- Branch: `feat/career-roadmap-evidence-starting-point-20261205`.
- First reviewed functional head: `ae599f011649ca9f2ad94fac9276061fab5e40c8`.
- First exact preview: `dpl_39xuMWM9P1RmnhGzthbNaXcj5Dfm` — READY.
- Release Integrity, Security Audit and Capacity Guard were green on that head, but full PlaceAI CI correctly failed.
- CI finding: the new starting-evidence UI reused `.roadmap-cover-chips`, so the existing saved-roadmap browser contract saw four chips instead of the expected three.
- Correction: self-reported starting skills now use `.roadmap-starting-skill-chips`; the original three-chip assertion remains unchanged and a new assertion covers the starting-skill group.
- Governance finding: `.github/workflows/ci.yml` and `.github/workflows/security.yml` still limited push runs to `main` and an old Skill Passport branch. Their push triggers now cover all branches so exact stacked heads receive both gates.
- Corrected verified functional SHA: `1f72928bfc2cf29c43a8fad4b15ed148c4f0c59b`.
- Exact preview deployment: `dpl_D39kZTgy44qii8AhyaZHawYQURF4`.
- Preview state: READY.
- Preview health: HTTP 200; release SHA exactly `1f72928b...`.
- Preview database: SQLite, temporary by design; no durable-preview claim.
- Anonymous `/roadmap/status`: HTTP 401 with `private, no-store` and `noindex, nofollow`.
- Served roadmap runtime uses `.roadmap-starting-skill-chips`; served theme contains the matching style rule.
- Protected production bootstrap remains present.
- Runtime warning/error/fatal scan: no entries in the verification window.
- Vercel build reported a 269.95 MB pre-optimization bundle; this remains the existing bundle-size known issue rather than a new release claim.
- PlaceAI Release Integrity: success.
- PlaceAI Security Audit: success.
- PlaceAI Assessment Capacity Guard: success, including the 100-concurrent-submission admission check.
- PlaceAI CI: success.
- CI migration evidence: PostgreSQL `0036 → 0037 → 0038 → 0039`, downgrade `0039 → 0038`, then re-upgrade to `0039` all verified.
- Browser/static evidence includes `tests/test_workspace_content_browser.py: OK`; critical static analysis reported `All checks passed!`; release hygiene reported `RELEASE CHECK PASSED`.
- Production impact: none. Production remains on `d61baa79a4e3763e625aa79ce60182578facc1c3`.


## 2026-12-06 PR #366 Builder Lab discovery and validation evidence
- Draft PR: #366.
- Branch: `feat/builder-discovery-validation-20261206`.
- Base: Chunk 8 tracking head `c7c1178a7401abd99fe776cd7002bef908e24c7f`.
- Initial functional commit: `e416972f62dfcbf59d30f2ffcdce27af7f566be1`.
- Independent review changed validation from project-level evidence to evidence linked to the exact discovery revision tested.
- Preview head `925791d78cec1ae102483d0d15dcb454ee1acb1a` exposed stale embedded-shell asset cache keys; template/public/embedded parity was restored.
- CI on `925791d...` failed because `tests/test_ui_shell_regressions.py` still hard-coded the prior Resume/Passport bootstrap cache key.
- The stale assertion was updated to require `app-core.js?v=20261206-builder-discovery1`; product behavior was unchanged.
- Final functional SHA: `72a61891e09688bc2c4f6765c3f7d952b76358f0`.
- Exact preview: `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f` — READY.
- Preview health: HTTP 200; release SHA exactly `72a61891...`.
- Preview DB: temporary SQLite by design.
- Anonymous `/builder-lab/projects`: HTTP 401, `private, no-store`, `noindex, nofollow`.
- Root shell / protected bootstrap / core / Lab CSS all use the `20261206-builder-discovery1` cache version.
- Runtime core contains discovery, validation and tested-assumption UI.
- Runtime warning/error/fatal scan: clean.
- Vercel pre-optimization bundle: ~269.99 MB; KI-016 remains open.
- Isolated PostgreSQL chain: `0036 → 0037 → 0038 → 0039 → 0040`, rollback to 0039, rollback to 0038, then re-upgrade to 0040.
- Migration verifier checks columns, uniqueness, project/discovery FKs, enum checks, indexes, RLS, runtime policy and direct browser-role denial.
- Security Audit: success.
- Release Integrity: success.
- Assessment Capacity Guard: success.
- PlaceAI CI: success.
- Release hygiene: success.
- Production impact: none.
- Production recheck: `placeai.in` remains on `dpl_HC8GCbCuRABfWtBLesmv3K8xZhnv` at `d61baa79a4e3763e625aa79ce60182578facc1c3`.


## 2026-12-06 PR #367 Builder MVP product brief
- Draft PR: #367 — *Add evidence-linked Builder MVP product brief*.
- Branch: `feat/builder-mvp-product-brief-20261206`.
- Final recorded Chunk 9 base contained in branch: `80dceded94bc86c435fe766ce915658cae208274`.
- Current GitHub-verified functional SHA: `bc6333d2a730332b9ecde8b47e8182036e805705`.
- Alembic revision: `20261206_0041`.
- Migration chain through 0041, staged downgrade to 0038 and re-upgrade: success.
- MVP table access verifier confirms RLS, direct browser-role denial and append-only runtime/service privileges (`SELECT, INSERT`).
- Security Audit: success.
- Release Integrity: success.
- Assessment Capacity Guard: success.
- PlaceAI CI/full browser suite: success.
- Release hygiene: success.
- Prior feature preview: `dpl_7ixnKvwpbt5AT3vAHQJbGPFcxoNB` at `3c5e075...` — READY; verified MVP runtime baseline and privacy headers, but superseded by later history/UI/cache corrections.
- Current asset version: `20261206-builder-mvp-brief2`.
- No exact deployment exists for `bc6333d...`: Vercel Free-plan daily deployment/API quota is exhausted.
- A one-time Vercel sandbox/CLI fallback was attempted; no reusable CLI auth was available, so the sandbox was deleted and quota controls were not bypassed.
- Preview verification status: **blocked externally / incomplete**.
- Production impact: none. Production remains `d61baa79a4e3763e625aa79ce60182578facc1c3`.
- Future deployment-efficiency rule: finish GitHub/migration/browser gates first, then request one exact Vercel preview for the final functional head rather than deploying each intermediate correction.
