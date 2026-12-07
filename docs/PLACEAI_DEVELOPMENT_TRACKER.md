# PlaceAI development tracker

**Last updated:** 2026-12-06  
**Canonical repository:** `Sumit413512/placeai`

## Current verified release state

### Production
- Vercel project: `placeai-rxpp`
- Latest production deployment observed in this audit: `dpl_HC8GCbCuRABfWtBLesmv3K8xZhnv`
- Production source SHA: `d61baa79a4e3763e625aa79ce60182578facc1c3`
- Deployment state: READY
- Production contains Coding Lab/Builder Lab **early-access foundations**.
- This tracker does not claim the PR #350 enhancements are in production.

### Active preview / PR #366
- PR: #366 — *Add Builder Lab discovery and validation evidence*
- Branch: `feat/builder-discovery-validation-20261206`
- Verified functional head: `72a61891e09688bc2c4f6765c3f7d952b76358f0`
- Recorded documentation head: `94ddae2953b9733dc09a8dba11f82bd92c35738d` before this consistency correction.
- Exact-head Vercel preview: `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f`
- Deployment state: READY.
- Preview `/health`: HTTP 200 with release SHA exactly `72a61891...`.
- Anonymous `/builder-lab/projects`: HTTP 401 with `private, no-store` and `noindex, nofollow`.
- Served root shell, protected bootstrap, application core and Lab CSS use `20261206-builder-discovery1`.
- Served application core contains problem discovery, validation evidence and tested-assumption rendering.
- Runtime warning/error/fatal scan for the exact preview returned no entries.
- GitHub checks at `72a61891...`: PlaceAI CI, Security Audit, Release Integrity and Assessment Capacity Guard all passed.
- Full CI includes browser regression and isolated PostgreSQL migration/durability checks through revision `0040`.
- Production remains unchanged at `d61baa79...`; this preview verification is not a production promotion.

### Historical verified preview / PR #350
The earlier four-mission Lab/evidence foundation remains documented in prior review/deployment records. It is not the current active preview head.

## Implemented and preview-verified at 0ade74d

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
- Progressive Learn / Debug / Challenge editor modes so only context-relevant actions are shown.
- Canonical PlaceAI navy/blue/white Lab palette bindings.
- Exact reviewed preview-branch allowlist rather than prefix-based preview access.
- Prerequisite evidence derivation that is independent of lesson dictionary order.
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
- General saved source/workspaces outside the bounded Virtual Company simulation.
- Broader Virtual Company beyond the first verified software-engineering scenario.
- Broad/formal competency certification beyond the one verified independent assessment slice.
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
**Status:** Verified against functional head `0ade74d...`  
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
**Status:** Verified preview slice; not production-promoted  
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

Material findings RV-001 through RV-004 have been corrected and verified. Full CI also exposed RV-007, where the production bootstrap had accidentally been overwritten by the application core during mirroring; that regression was fixed and the complete suite passed on `0ade74d...`. RV-005/RV-006 remain explicit scope/release limitations. See `docs/reviews/2026-12-05-labs-slice-independent-review.md`.

### CHUNK 2 — independent assessment evidence foundation
**Status:** Verified preview slice at `8ed15fa3623c4f56bab66f3910f9f8b1c0334672`  
Assisted practice is now separated from one bounded, versioned independent PlaceAI assessment workflow for `python.variables.v1`. The assessment has no PlaceAI hint/reference-solution access, remains owner-private, stores version/evaluator provenance and submission digest, is replay-stable after final submission, and explicitly does not claim broad Python mastery or prevention of external tools. Full exact-head CI/security/release gates passed. See `docs/plans/2026-12-05-independent-assessment-slice.md`.

Arrays/lists remain a later curriculum slice. They must not receive an interactive visualiser until the interpreter itself supports bounded list values and real list trace state.

### CHUNK 3 — durable isolated PostgreSQL/Alembic verification
**Status:** Verified at CI head `464e092d0e4e113ab02f6886bfe9cdf0aeac54a4`  
Verified:
- isolated PostgreSQL schema prepared at the production-relevant `0036` boundary,
- real Alembic `0036 → 0037 → 0038` upgrade executed,
- assessment table columns, unique constraint, owner indexes and user foreign key verified,
- RLS and `placeai_backend_runtime` policy verified,
- runtime/service-role privileges and browser-role denial verified,
- `0038 → 0037` downgrade verified,
- re-upgrade to `0038` verified,
- app-level cross-student ownership denial remains covered by API tests,
- full CI/browser regression passed after the migration gate.

Not claimed:
- full empty-database replay from historical revision 0001,
- production Supabase migration execution,
- a production database restart/failover exercise.

### CHUNK 4 — first Virtual Company vertical slice
**Status:** Verified preview slice at `23abe4ed1ee98a5a867a880f4932e1da024b075f`; not production-promoted  
Verified first scenario:
- clearly simulated company/role/project/ticket,
- persisted owner-private state machine: onboarding → investigating → fixing → review → completed,
- real deterministic bug reproduction and bounded code execution,
- hidden objective patch evaluation that rejects hardcoded displayed-output spoofing,
- connected review request and second patch,
- versioned scenario/evaluator provenance and patch digests,
- replay-stable completion evidence explicitly labelled as simulated workplace practice, not employment,
- one-active-session database invariant,
- PostgreSQL revision `0039` with checks/indexes/FKs/RLS/least-privilege verification and rollback/re-upgrade,
- refresh recovery in review and after completion,
- responsive browser journey at 768/390/320,
- private/no-store/noindex response policy,
- exact preview health/runtime/log verification.

This is one software-engineering vertical slice, not a complete multi-department Virtual Company. See `docs/reviews/2026-12-05-virtual-company-first-slice-review.md`.

### CHUNK 5 — private evidence-driven Skill Passport foundation
**Status:** Verified preview slice at functional SHA `65d0aaeef9c0225330e4ed281ec55dac914424d3`; not production-promoted  
Verified:
- owner-private student-only `/skill-passport` evidence index,
- explicit evidence classes for self-reported, observed practice, independent assessment, simulated workplace application and Builder contribution,
- no mastery, employability, hiring or ranking score,
- exact assessment/scenario/evaluator provenance and digests where the source supports them,
- unresolved or mismatched historical provenance remains visible but is excluded from supportable summary counts and stronger-path recommendations,
- separate `record_counts` preserve historical record visibility while `counts` include only currently supportable source provenance,
- Builder timestamps are labelled as task creation time; no fabricated completion timestamp,
- deterministic next-evidence recommendations only for implemented mappings,
- private/no-store/noindex behavior,
- responsive Skill Passport workspace using canonical PlaceAI palette tokens,
- protected production bootstrap preserved,
- exact preview/runtime/error-log verification,
- isolated PostgreSQL/Alembic `0036 → 0039` regression gate remains green,
- full browser/API/static-analysis/security/release gates passed through verification mirror PR #355.

This is a private evidence foundation, not a public credential. Public sharing, QR verification, revocation, employer validation, government recognition and interoperable credentials remain future slices. See `docs/reviews/2026-12-05-skill-passport-private-evidence-review.md`.

### CHUNK 6 — Mock Interview evidence-grounded defence integration
**Status:** Verified preview slice at functional SHA `3c04f7b420011d744a78c44a44d42628e2105367`; not production-promoted  
Verified:
- only supportable private Skill Passport evidence is eligible for interview grounding,
- safe interview context excludes source IDs, digests, raw code, hidden evaluator rules and degraded historical provenance,
- standardized 50-item assessment remains exactly 50 questions,
- Resume & Project Defence remains exactly 4 questions,
- exactly one server-owned resume-defence item is replaced when eligible evidence exists,
- prior evidence chooses what is challenged but grants zero score credit,
- grader-facing normalization strips evidence-grounding metadata before scoring,
- AI generation receives bounded context for contradiction avoidance but is explicitly forbidden from creating extra evidence-based questions,
- ordinary practice and curated Zensar practice remain outside this first evidence-integration slice,
- compact preflight disclosure explains that evidence does not add points,
- app/public Mock Interview assets remain mirrored and cache-versioned,
- provider-outage fallback generation was corrected from an unbounded semantic-dedup loop to bounded deterministic continuity prompts with a hard termination contract,
- exact preview/runtime/error-log checks are clean,
- PlaceAI CI, Security Audit, Release Integrity and Assessment Capacity Guard all passed on the corrected exact head.

This integration does not change ATS scoring, interview weighting, hiring decisions, employer validation or public credentials. See `docs/plans/2026-12-05-mock-interview-evidence-defence.md` and `docs/reviews/2026-12-05-mock-interview-evidence-defence-review.md`.

### CHUNK 7 — Resume/ATS evidence alignment
**Status:** Verified preview slice at functional SHA `119a8053de820d0b249cedfd9005d1422acfe2d3`; not production-promoted  
Verified:
- existing ATS/document scoring remains the source of `role_score`,
- valid Passport evidence changes only the separate `passport_alignment` block,
- identical resume/target remains 66/100 before and after adding a valid Python independent assessment,
- unchanged revised PDF remains 66/100; Passport evidence never enters revised-PDF scoring,
- Python/Variables may map only through explicit supportable concept tags,
- simulation inherits tags only from the explicit scenario-to-concept map,
- Builder contribution inherits tags only from its linked concept and remains labelled student-recorded,
- SQL, FastAPI and cloud remain unsupported unless an explicit evidence mapping exists,
- self-reported skills, assisted practice and degraded historical provenance do not count as stronger resume evidence,
- cross-student evidence is excluded,
- safe alignment output excludes source IDs, digests, raw code and hidden evaluator data,
- the workspace shows categorical evidence states only—no second score, percentage, employability badge or hiring recommendation,
- real browser flow preserves the existing upload → 66/100 ATS → revised PDF 100/100 journey while showing Python evidence and leaving Redis unsupported,
- Resume evidence endpoints now fail closed with private/no-store/noindex cache policy,
- protected production bootstrap remains distinct from mirrored app-core runtime,
- exact preview/runtime/error-log verification is clean,
- PlaceAI CI, Security Audit, Release Integrity and Assessment Capacity Guard all passed through verification mirror PR #361.

This is evidence alignment, not resume verification, broad skill mastery or employer validation. See `docs/plans/2026-12-05-resume-passport-evidence-alignment.md` and `docs/reviews/2026-12-05-resume-passport-evidence-alignment-review.md`.

### CHUNK 8 — Career Roadmap evidence-aware starting point
**Status:** Verified preview slice at functional SHA `1f72928bfc2cf29c43a8fad4b15ed148c4f0c59b`; not production-promoted  
**Draft PR:** #363 — *Add evidence-aware starting point to Career Roadmap*

Verified:
- self-reported `current_skills` remain unchanged and visibly separate from PlaceAI evidence,
- the roadmap receives a bounded server-owned Skill Passport snapshot containing only supportable evidence classes and explicit supported skill tags,
- unavailable/mismatched historical assessment provenance is excluded from supportable roadmap evidence,
- assisted practice, simulated workplace work and Builder contributions retain their narrower meanings; none is promoted into broad mastery or employment,
- self-reported profile evidence is not duplicated into the server-owned snapshot,
- roadmap-safe evidence excludes source IDs, submission/patch digests, raw code/workspace source and hidden evaluator metadata,
- the roadmap generation prompt explicitly forbids evidence-derived mastery/employability/readiness claims and forbids using PlaceAI evidence as proof of current market demand,
- market-demand claims continue to require fresh public-market evidence and citations,
- the saved roadmap stores the evidence snapshot separately from student input and separately from public-market sources,
- UI/browser coverage shows self-reported starting skills, PlaceAI evidence and market sources as distinct sections,
- private roadmap routes retain `private, no-store` and `noindex, nofollow`,
- app/public roadmap assets remain mirrored.

Independent-review corrections made before verification:
- the first functional head `ae599f011649ca9f2ad94fac9276061fab5e40c8` failed full CI because the new self-reported-skill display reused the existing `.roadmap-cover-chips` selector and changed an established three-chip cover contract to four elements,
- the UI was corrected by introducing the separate `.roadmap-starting-skill-chips` namespace and adding a browser assertion for the new element instead of weakening the original regression test,
- CI/security workflow push triggers were corrected from a stale single-feature-branch allowlist to all branches, so future stacked feature heads receive full CI and Security Audit automatically.

Exact functional-head verification:
- Vercel preview: `dpl_D39kZTgy44qii8AhyaZHawYQURF4` — READY,
- preview `/health`: HTTP 200 with release SHA exactly `1f72928b...`,
- anonymous `/roadmap/status`: HTTP 401 with `private, no-store` and `noindex, nofollow`,
- served roadmap JS/CSS contains the corrected starting-skill namespace,
- warning/error/fatal runtime log scan: clean,
- PlaceAI CI: success,
- PlaceAI Security Audit: success,
- PlaceAI Release Integrity: success,
- PlaceAI Assessment Capacity Guard: success,
- isolated PostgreSQL/Alembic `0036 → 0039` upgrade/downgrade/re-upgrade gate remains green,
- release hygiene passed.

This slice does not create a mastery score, employability score, hiring-readiness score, public credential or employer validation. Production remains unchanged at `d61baa79a4e3763e625aa79ce60182578facc1c3`. See `docs/plans/2026-12-05-career-roadmap-evidence-starting-point.md` and `docs/reviews/2026-12-06-career-roadmap-evidence-starting-point-review.md`.

### CHUNK 9 — Builder Lab problem discovery and validation evidence
**Status:** Verified preview slice at corrected functional SHA `72a61891e09688bc2c4f6765c3f7d952b76358f0`; not production-promoted  
**Draft PR:** #366 — *Add Builder Lab discovery and validation evidence*

Verified:
- append-only discovery revisions record target customer segment, current alternative/workaround, riskiest assumption and observable success signal,
- validation evidence records bounded method, participant type, observed date, finding and supports/mixed/challenges outcome,
- validation cannot be recorded before discovery exists and future-dated evidence is rejected,
- every validation record is permanently linked to the exact discovery revision/assumption it tested,
- changing discovery resets the **current** evidence state while preserving historical evidence and its tested assumption,
- per-project request IDs provide retry idempotency and conflicting retry rejection,
- server guidance is deterministic and non-scoring: discovery missing / evidence needed / evidence recorded,
- supporting-only evidence asks for disconfirming evidence instead of declaring validation,
- student-recorded evidence is explicitly not independent market validation, product-market fit, employment, mentor approval or investor approval,
- no participant name/contact field is required; the UI warns against names, contact details and other sensitive information,
- project/discovery/validation reads and mutations remain student-only and owner-scoped,
- student-entered assumptions/findings render through text content rather than injected HTML,
- existing Coding Lab-linked Builder tasks and Skill Passport contribution evidence remain intact.

Database/release controls:
- Alembic revision `20261206_0040` adds discovery and revision-linked validation tables,
- migration verification covers columns, project/discovery FKs, uniqueness, checks, indexes, RLS, runtime policy and browser-role denial,
- CI verifies `0036 → 0037 → 0038 → 0039 → 0040`, downgrade `0040 → 0039`, downgrade `0039 → 0038`, then re-upgrade to `0040`,
- production Lab storage readiness includes the new tables,
- app/public core JS and Lab CSS remain mirrored,
- app template, public index and embedded serverless fallback remain aligned,
- cache key is `20261206-builder-discovery1`.

Independent-review corrections:
- project-level validation was rejected before the first PR commit in favor of revision-linked evidence so old evidence cannot support a changed assumption,
- preview verification on `925791d78cec1ae102483d0d15dcb454ee1acb1a` exposed stale cache keys in the embedded serverless shell; shell parity was restored,
- full CI on `925791d...` correctly failed because `tests/test_ui_shell_regressions.py` still hard-coded the prior Resume/Passport bootstrap cache key,
- that stale contract was updated to require the new Builder key without weakening cache-busting coverage, producing `72a61891e09688bc2c4f6765c3f7d952b76358f0`.

Exact-head evidence:
- exact preview `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f` — READY,
- `/health`: HTTP 200, release SHA exactly `72a61891...`,
- anonymous `/builder-lab/projects`: HTTP 401 with `private, no-store` and `noindex, nofollow`,
- root shell and protected bootstrap serve the `20261206-builder-discovery1` asset versions,
- served core contains discovery, validation and tested-assumption UI,
- runtime warning/error/fatal scan is clean,
- pre-optimization bundle remains ~269.99 MB; KI-016 remains open,
- PlaceAI Security Audit: success,
- PlaceAI Release Integrity: success,
- PlaceAI Assessment Capacity Guard: success,
- PlaceAI CI: success,
- release hygiene: success.

**Scope verdict:** RQ-BUILD-001 discovery/validation and RQ-BUILD-002 persistent evolving evidence are materially advanced, but KI-007 remains open/in progress because product brief/requirements, architecture/data/API decisions, repository workflows, deployment evidence, feedback/pilots, collaboration and launch/growth are still incomplete.

Production remains unchanged at `d61baa79a4e3763e625aa79ce60182578facc1c3` / `dpl_HC8GCbCuRABfWtBLesmv3K8xZhnv`. See `docs/plans/2026-12-06-builder-discovery-validation.md` and `docs/reviews/2026-12-06-builder-discovery-validation-review.md`.

### CHUNK 10 — Builder Lab MVP product brief
**Status:** Implemented, GitHub-verified and exact-hosted-preview-verified at functional SHA `bc6333d2a730332b9ecde8b47e8182036e805705`; not production-promoted  
**Draft PR:** #367 — *Add evidence-linked Builder MVP product brief*

Implemented and GitHub-verified:
- append-only MVP product brief revisions store intended user outcome, value proposition, 1–7 must-haves, explicit non-goals, observable success measure and bounded build constraints,
- every brief is permanently linked server-side to the exact discovery revision active at creation; client-supplied discovery provenance is rejected,
- a current discovery must have recorded validation evidence before a new MVP brief can be created,
- new validation evidence recorded after the current brief produces `brief_review_after_new_evidence` instead of silently treating the plan as current,
- changing the discovery assumption produces `brief_stale_after_discovery_change`; prior briefs remain historical,
- current brief is returned and rendered separately from historical revisions,
- history excludes current, filters before the 10-record response cap, and preserves older current-revision/discovery-revision briefs,
- retry IDs are idempotent and conflicting retries are rejected,
- deterministic planning states only: discovery required / validation required / brief needed / brief current / new-evidence review / stale after discovery change,
- no startup/readiness score, market-demand inference, product-market-fit claim, mentor/investor approval or generated customer facts,
- existing Builder tasks remain additive; requirements→task traceability is deferred to the next slice rather than breaking task creation.

Database/release controls:
- Alembic revision `20261206_0041` adds `builder_lab_mvp_brief_revisions`,
- project/discovery FKs, request uniqueness, project/discovery index, RLS and direct browser-role denial are verified,
- runtime/service roles receive append-only `SELECT, INSERT` privileges for this evidence table,
- CI verifies `0036 → 0037 → 0038 → 0039 → 0040 → 0041`, downgrade `0041 → 0040 → 0039 → 0038`, then re-upgrade to `0041`,
- production Lab storage readiness includes the new MVP brief table,
- app/public core JS and Lab CSS remain byte-identical,
- app/public/embedded shell HTML is aligned,
- final candidate cache key is `20261206-builder-mvp-brief2`.

Independent-review corrections:
- original PR #367 CI exposed that `mvp_brief.history` included the separately returned current revision; serializer semantics were corrected,
- client-controlled `discovery_revision_id` rejection was added as explicit regression coverage,
- the branch was merged with final recorded Chunk 9 tracking head `80dceded94bc86c435fe766ce915658cae208274`,
- history filtering was moved before the 10-item cap so ten historical records remain available when current is newest,
- UI/browser semantics were corrected so current/latest brief has its own summary container and history contains only older revisions,
- asset cache advanced from `builder-mvp-brief1` to `builder-mvp-brief2`,
- superseded CI on `5b4fe6d...` failed exactly one browser assertion that still looked for current inside history; final candidate `bc6333d...` fixed that contract.

Exact-head GitHub evidence at `bc6333d...`:
- PlaceAI CI: success,
- full browser regression: success,
- PostgreSQL/Alembic migration chain through `0041`: success,
- Python compile: success,
- frontend JavaScript syntax: success,
- critical static analysis: success,
- release hygiene: success,
- Security Audit: success,
- Release Integrity: success,
- Assessment Capacity Guard: success.

Runtime evidence:
- exact preview deployment `dpl_5DD2Cpi5QFqUKDrPCk91YxwyuXAn` is **READY** for branch `feat/builder-mvp-product-brief-20261206` and exact functional SHA `bc6333d2a730332b9ecde8b47e8182036e805705`,
- deployment metadata identifies the exact GitHub branch/SHA and the preview target; production aliases were not changed,
- `/health`: HTTP 200 with `status=healthy`, `database=ok`, `configuration=ok`, and `release_sha=bc6333d2a730332b9ecde8b47e8182036e805705`,
- preview health reports a SQLite database target; PostgreSQL/Alembic/RLS evidence remains the already-green exact functional-head CI gate and is not being misrepresented as hosted PostgreSQL evidence,
- anonymous `/builder-lab/projects`: HTTP 401 with `private, no-store` and `x-robots-tag: noindex, nofollow`,
- root/preview surfaces are `no-store`/noindex and the protected bootstrap serves `/static/labs.css?v=20261206-builder-mvp-brief2` and `/static/app-core.js?v=20261206-builder-mvp-brief2`,
- served application core contains the MVP brief journey states `brief_needed`, `brief_current`, `brief_review_after_new_evidence` and `brief_stale_after_discovery_change`, plus explicit current-vs-history rendering and discovery-assumption provenance,
- served Lab CSS contains the MVP panel and responsive mobile rules,
- the full MVP brief browser journey for this exact functional commit was already green in GitHub CI and was not redundantly rerun because the repository code did not change,
- warning/error/fatal runtime log scan for this exact deployment returned no entries,
- the earlier daily quota blocker is cleared for Chunk 10; no bypass, production deployment or promotion was used.

**Scope verdict:** RQ-BUILD-001 planning and RQ-BUILD-002 persistent evolving evidence advance materially; RQ-BUILD-003 begins with a versioned product brief, but requirements/task traceability, architecture/data/API decisions, code/repository workflow, testing/deployment evidence, feedback/pilots, collaboration and launch/growth remain incomplete.

**Release verdict:** Chunk 10 now satisfies its requested GitHub + exact hosted-preview verification boundary. Keep PR #367 draft and do not merge or promote production without a separate explicit release decision.

Production remains unchanged at `d61baa79a4e3763e625aa79ce60182578facc1c3`.


### CHUNK 11 — Builder Lab requirements and architecture decisions
**Status:** Implemented, GitHub-verified and exact-hosted-preview-verified at functional SHA `c73d8ac31bcca00964bd62fed18500d4d2cbcf92`; not production-promoted  
**Draft PR:** #368 — *Add Builder requirements and architecture planning*

Implemented and verified:
- append-only product requirement revisions are bound server-side to the exact current MVP brief revision,
- every requirement records one exact current MVP must-have as its source; invented/client-forged MVP scope provenance is rejected,
- requirement revisions retain an immutable logical requirement key while preserving prior revisions as history,
- acceptance criteria are bounded/observable, priorities are bounded to must/should/could and current ordering is must → should → could,
- append-only architecture/data/API/security decision revisions store decision, rationale, alternatives, risks and exact linked requirement revisions,
- new decisions may reference only the latest/current requirement revisions for the active MVP brief,
- revising a requirement moves decisions tied to its superseded revision out of current planning until the decision is explicitly reviewed/revised,
- historical decision retries remain idempotent and tenant-safe after their requirement becomes historical,
- a revised MVP brief makes prior requirements/decisions stale instead of silently reattaching them,
- Builder tasks can link to one exact requirement revision and preserve that historical provenance after later requirement/MVP revisions,
- deterministic planning states are used; there is no architecture/readiness/scalability score and no mentor/security approval claim,
- student-authored requirement/decision text remains rendered through text content rather than trusted HTML.

Database/release controls:
- Alembic revision `20261206_0042` adds requirement revisions, architecture-decision revisions, decision↔requirement links and optional task requirement provenance,
- project/MVP/requirement/decision foreign keys, request uniqueness, type/priority checks and indexes are verified,
- the new append-only evidence tables use RLS, deny direct browser roles, and grant runtime/service roles only `SELECT, INSERT`,
- exact-head CI verified upgrade to `0042`, downgrade `0042 → 0041 → 0040 → 0039 → 0038`, then re-upgrade to `0042`,
- app/public Lab CSS remains mirrored after the mobile fix.

Independent review / failure correction:
- pre-attachment review rejected a weaker design where decisions could remain current after a linked requirement was superseded; currentness now requires current requirement revisions,
- requirement provenance was strengthened from whole-MVP linkage to one exact MVP must-have,
- historical decision replay was corrected so an old idempotent retry remains stable without allowing new decisions to reference historical requirements,
- original exact checkpoint `05611b68ed9c0c8c97ea0f0c2747be001daba949` passed migration/compile/JS/static-analysis/Security/Release Integrity/Capacity but failed only the mobile browser audit: at 390 px the Builder task form's long Product requirement select expanded the document beyond the viewport,
- functional commit `c73d8ac31bcca00964bd62fed18500d4d2cbcf92` bounds the task form/input/select widths in both mirrored Lab stylesheets without weakening the overflow assertion.

Exact-head GitHub evidence at `c73d8ac31bcca00964bd62fed18500d4d2cbcf92`:
- PlaceAI CI run `47588823223`: **success**,
- Security Audit run `47588823220`: **success**,
- Release Integrity run `47588823232`: **success**,
- Assessment Capacity Guard run `47588823249`: **success**,
- API/workflow regression `tests/test_lab_workflows.py`: **OK**,
- mobile/desktop Chromium regression `tests/test_labs_browser.py`: **OK**, including Builder planning flow and horizontal-overflow checks at 768 / 390 / 320 px,
- isolated PostgreSQL durability/constraint regression `tests/test_labs_postgres.py`: **OK**,
- migration verifier: head `0042` **OK**, planning downgrade to `0041` **OK**, MVP downgrade to `0040` **OK**, discovery downgrade to `0039` **OK**, downgrade to `0038` **OK**, re-upgrade head `0042` **OK**,
- Python compile: **success**,
- frontend JavaScript syntax: **success**,
- critical Python static analysis: **success**,
- release hygiene: **success**.

Hosted-preview status:
- exact preview deployment `dpl_5Jtb6PbeAQkP7f5fNZruncp8wopd` is **READY** on Vercel for branch `feat/builder-requirements-architecture-20261206` and exact functional SHA `c73d8ac31bcca00964bd62fed18500d4d2cbcf92`,
- deployment metadata identifies the exact GitHub branch/SHA; this is a preview target and did not alter the production alias,
- `/health`: HTTP 200, `status=healthy`, `database=ok`, `configuration=ok`, and `release_sha=c73d8ac31bcca00964bd62fed18500d4d2cbcf92`; preview runtime reports a SQLite database target, so PostgreSQL migration/privilege evidence remains the isolated CI gate above rather than a claim about this hosted preview database,
- anonymous `/builder-lab/projects`: HTTP 401 with `private, no-store` and `x-robots-tag: noindex, nofollow`,
- the protected production bootstrap is present and points to `/static/labs.css?v=20261206-builder-planning1` and `/static/app-core.js?v=20261206-builder-planning1`,
- served application core contains the Chunk 11 Builder planning contracts including `planning_current`, `architecture_needed`, `source_must_have`, requirement revision traceability and task-to-requirement linkage,
- served Lab CSS contains the bounded `[data-builder-task]` mobile fix and ellipsis behavior that resolved the 390 px overflow failure,
- runtime warning/error/fatal scan for this exact deployment returned no entries,
- the earlier daily quota blocker is therefore cleared for Chunk 11; no quota bypass, production deployment or production promotion was used.

**Scope verdict:** RQ-BUILD-003 materially advances from MVP planning into requirements, architecture/data/API/security decision records and task traceability. Repository/PR integration, code/test artifact ingestion, deployment evidence, teams/collaboration, mentor verification, First Pilot and launch/growth remain later work and were not started.

**Release verdict:** Chunk 11 now satisfies its requested GitHub + exact hosted-preview verification boundary. Keep PR #368 draft and do not merge or promote production without a separate explicit release decision. Production remains unchanged at `d61baa79a4e3763e625aa79ce60182578facc1c3`.

Stack reconciliation after Chunk 10 hosted verification:
- PR #367 advanced only by documentation tracking to `8b0b95092a9d99606e5c9dfd893e4ade799b3c5c`, recording the exact `bc6333d...` preview evidence,
- PR #368 was reconciled with that updated base through merge commit `2a1ac5b453d15c82938fc2374212c5d6368c08df`; the reconciliation changed only tracker documentation relative to the previously verified Chunk 11 head,
- PR #368 is mergeable again and remains draft/open/unmerged,
- fresh GitHub gates on the reconciled head passed: PlaceAI CI `47681397140`, Security Audit `47681397145`, Release Integrity `47681397135`, Assessment Capacity Guard `47681397164`,
- no Chunk 11 functional code, Vercel production alias, production database, or production deployment changed during reconciliation.


### CHUNK 12 — Builder engineering implementation evidence
**Status:** Implemented and exact-verification-complete at verification SHA `6785f98b7df0d8f012042d701fef619cee59bccd`; original product implementation checkpoint `58b031e82cfebfe69cf7b5d7cbf56dcd7be495bc`; not production-promoted  \
**Draft PR:** #369 — *Add Builder engineering implementation evidence*

Implemented:
- append-only `builder_lab_engineering_artifacts` records for repository/code, pull request/review, test run, deployment, security review and documentation references,
- every external reference must be HTTPS,
- server-owned verification state is fixed to `student_recorded`; the client cannot claim verified/approved evidence,
- optional task and current requirement provenance is owner/project scoped,
- task↔requirement mismatch is rejected,
- idempotent request IDs preserve replay stability and conflicting replay rejection,
- cross-project and non-student access remain rejected,
- Builder UI renders a compact Build evidence panel with explicit unverified wording and safe `noopener noreferrer` links,
- production Lab storage readiness includes the new table,
- Alembic revision `20261206_0043` adds RLS, browser-role denial and append-only `SELECT, INSERT` runtime/service privileges.

Checkpoint reconciliation and review:
- functional checkpoint `58b031e...` had Security Audit, Release Integrity and Capacity Guard green but main CI failed; it is not treated as final verification evidence,
- tracking checkpoint `cf0f42f...` recorded the initial verification boundary,
- later commits through `39ce5e9...` changed only migration-verifier/browser-test coverage and stability; no Builder product behavior was added,
- PR #369 was reconciled with the current verified PR #368 base `ac9503c...` through documentation-only merge `5c9f61b...`, restoring mergeability without changing functional code,
- independent review found one verification-quality defect: the verifier asserted Alembic head `0043` but printed the stale success label “head 0042 OK”; commit `6785f98...` corrects that diagnostic only,
- no release-blocking product/security defect was found in the reviewed slice: ownership is server-enforced, `student_recorded` is server-owned, external URLs are HTTPS-only, current requirement references are validated, runtime evidence storage is append-only, browser roles are denied, and UI rendering preserves the explicit unverified boundary.

Exact GitHub evidence at `6785f98...`:
- PlaceAI CI run `47699515575`: **success**,
- Security Audit run `47699515565`: **success**,
- Release Integrity run `47699515583`: **success**,
- Assessment Capacity Guard run `47699515623`: **success**,
- migration verifier: head `0043` **OK** → Builder engineering downgrade to `0042` **OK** → planning downgrade to `0041` **OK** → MVP brief downgrade to `0040` **OK** → discovery downgrade to `0039` **OK** → downgrade to `0038` **OK** → re-upgrade head `0043` **OK**,
- `tests/test_lab_workflows.py`: **OK**,
- `tests/test_labs_browser.py`: **OK**,
- `tests/test_labs_postgres.py`: **OK**,
- Python compile, frontend JavaScript syntax, critical Python static analysis and release hygiene: **success**.

Exact hosted-preview evidence:
- Vercel preview `dpl_7GfQTBzwEwWfgdfFLMtPng5yozPk` is **READY** for branch `feat/builder-engineering-evidence-20261206` and exact SHA `6785f98b7df0d8f012042d701fef619cee59bccd`,
- `/health`: HTTP 200 with `status=healthy`, `database=ok`, `configuration=ok`, and exact `release_sha=6785f98b7df0d8f012042d701fef619cee59bccd`,
- preview health reports SQLite; PostgreSQL/RLS/privilege proof remains the isolated CI evidence above and is not represented as hosted PostgreSQL,
- anonymous `/builder-lab/projects`: HTTP 401 with `private, no-store`, Bearer authentication challenge and `x-robots-tag: noindex, nofollow`,
- root is HTTP 200 with `no-store` and noindex,
- protected bootstrap sentinel is present and serves `/static/labs.css?v=20261206-builder-evidence1` and `/static/app-core.js?v=20261206-builder-evidence1`,
- served application core contains the Build evidence workspace, `student-recorded`/unverified wording, artifact type and requirement provenance contracts, HTTPS reference rendering and `noopener noreferrer`,
- served Lab CSS contains the Builder engineering evidence panel and responsive rules,
- warning/error/fatal runtime scan for the exact deployment returned no entries.

Truthfulness / residual boundary:
- PlaceAI still does **not** independently verify the linked repository, pull request, CI/test result, deployment, security review or documentation,
- no GitHub OAuth, webhook/provider ingestion, deployment execution, security certification, mentor approval or team collaboration is claimed,
- provider-backed attestation remains later work and must precede any verified external-engineering badge/claim,
- preview SQLite remains non-durable and production database migration/activation is outside this slice.

**Release verdict:** Chunk 12 now satisfies the requested GitHub + API/browser/PostgreSQL + independent-review + exact hosted-preview verification boundary. Keep PR #369 draft/open/unmerged. Do not merge or promote production without a separate explicit release decision. Production remains unchanged at `d61baa79a4e3763e625aa79ce60182578facc1c3` / `dpl_HC8GCbCuRABfWtBLesmv3K8xZhnv`.

### CHUNK 13 — RoleFit Intelligence foundation
**Status:** Backend implementation candidate and review corrections; verification pending. Stacked on verified PR #369 tracking head `9348835d1dbed809b9c2bb2aa56e3d90fcba0b9d`  \
**Branch:** `feat/rolefit-intelligence-foundation-20261207`

Design boundary:
- recruiter-confirmed immutable role blueprints,
- deterministic campus/public candidate authorization,
- existing placement-drive eligibility reused rather than duplicated,
- conservative canonical skill aliases only in v1,
- versioned evidence-strength policy over existing Skill Passport evidence classes,
- deterministic explainable scoring; no LLM-generated final rank,
- immutable match runs for later audit/calibration,
- real-world accuracy testing deliberately deferred until technical implementation verification is complete.

Planned first vertical implementation:
1. RoleFit persistence and Alembic `0044`.
2. Evidence snapshot adapter over existing Skill Passport sources.
3. Deterministic scoring engine with versioned formulas.
4. Recruiter APIs for blueprint revision and match runs.
5. Recruiter workspace UI for role selection, blueprint confirmation and explainable shortlist.
6. API/privacy/PostgreSQL/browser/regression tests.
7. Exact hosted-preview verification; no production promotion.
8. After technical verification, run real company/college pilots and calibrate using frozen-policy ranking metrics.

Review corrections: use v2 weighted evidence support rather than inflated confidence-adjusted coverage; restrict criteria to reviewed technical skills; map assessment evidence only to specific concepts; correct exclusion counts; re-check access on historical reads; minimize stored eligibility details and private Builder titles. Hosted RoleFit is deliberately disabled until explicit per-role sharing consent and pilot authorization are implemented. Added synthetic regression tests for weighted scoring, taxonomy, duplicates, broad-skill overclaim, revocation and hosted gate. Ten targeted tests now pass locally, including stable explanations and audit digests when equal-strength evidence arrives in a different order. CI initially stopped because the isolated PostgreSQL fixture did not create the existing jobs, recruiter and student tables referenced by 0044; commit `042b1c3a` updates only that fixture. The exact-head hosted CI, recruiter UI, consent/withdrawal/retention, rate limits and exact preview are outstanding. No production change.

Standalone release gate: separate RoleFit from the pending Builder stack and confirm the upgrade and rollback from the actual production migration revision before promotion. Do not loosen the hosted gate or enable candidate matching as a workaround. Verify signed-in student consent, withdrawal from an existing run, company and institution isolation, clear handling of insufficient evidence, and recruiter-controlled shortlisting on the exact preview with synthetic accounts before repeating the permitted smoke checks on production.

Accuracy gate: freeze the criteria and scoring version per role; collect independent recruiter relevance labels before they see RoleFit output. Compare against recruiter-only shortlisting for precision at shortlist size, missed qualified candidates (including candidates with limited evidence), review time and disagreement. Tune on one cohort and report results on a separate held-out cohort with sample sizes. Keep missing evidence separate from failing a requirement, preserve human review, and make no real-world improvement claim until a consented pilot provides evidence.


## Release rule
The active PR remains a draft until the current slice is independently reviewed and all exact-head required gates are green. Production promotion is a separate decision and must not happen automatically from this tracker.
