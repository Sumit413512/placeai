# PlaceAI test matrix

**Last updated:** 2026-12-06  
**Purpose:** requirement-to-verification traceability. A row is not proof of completion unless its exact-head test result is recorded.

## Current lab slice

| Requirement | Verification | Current evidence | Release meaning |
|---|---|---|---|
| RQ-CODE-002 supported code executes | `tests/test_coding_lab_engine.py`, `tests/test_lab_workflows.py` | deterministic interpreter/API tests | verifies the restricted subset only |
| RQ-CODE-003 execution drives visualisation | engine trace tests + browser visual trace assertions | variables/conditions/functions trace state | not a general runtime |
| RQ-CODE-004 predict/run/debug/challenge | API + browser journey | `tests/test_labs_browser.py` | verified only for current missions |
| RQ-CODE-005 graduated hints | engine/API tests | 5 deterministic hint levels | level 5 may reveal reference solution; assessment mode must remain separate |
| RQ-CODE-007 bounded execution | engine rejection/bound tests | node/step/int/output/loop/function/call limits | general-purpose sandbox not implemented |
| RQ-CODE-009 owner privacy | API integration tests | second student receives isolated progress/data | requires PostgreSQL tenant verification before stronger production claims |
| RQ-COMP-004 duplicate evidence | API integration tests | identical challenge payload not double-counted in progress | semantics need independent review |
| RQ-BUILD-001/002 partial | Builder API/browser/PostgreSQL workflow | discovery/validation plus GitHub-verified MVP brief planning | MVP exact-head preview still pending; not full founder lifecycle |
| RQ-UX-001 brand consistency | interface contract + CSS review | PlaceAI palette and logo assets | visual review required for major UI changes |
| RQ-UX-007 responsive | browser widths 768/390/320 + CSS contract | no horizontal overflow in tested lab path | not whole-product accessibility certification |
| RQ-SEC-001 auth/owner isolation | API tests + unauthenticated preview request | `/coding-lab/status` returns 401 without auth | tenant boundary suite remains mandatory |
| RQ-REL-003 exact-head gates | GitHub Actions + Vercel preview health | record per exact commit in deployment log | must be rerun after each head change |

## Required test layers

### Unit
Use for:
- deterministic interpreters,
- prerequisite calculations,
- rubric calculations,
- idempotency helpers,
- matching/formula logic,
- serializers/validators.

### Integration/API
Use for:
- authenticated workflows,
- ownership,
- tenant isolation,
- persistence,
- duplicate/retry behaviour,
- invalid inputs,
- role restrictions,
- provider fail-closed behaviour.

### Database
Use for:
- migration upgrade/downgrade where supported,
- unique/foreign-key constraints,
- indexes critical to correctness/performance,
- transaction behaviour,
- PostgreSQL-specific access and durability,
- retention/deletion behaviour.

### Browser/end-to-end
Use for:
- actual user journeys,
- route/navigation contracts,
- form state,
- refresh/session recovery,
- responsive layout,
- keyboard/focus,
- cross-feature handoff,
- regression of approved UX.

### Security
Use for:
- tracked secret scanning,
- dependency audit,
- static security analysis,
- auth/role/tenant denial,
- upload validation,
- injection boundaries,
- code-execution isolation,
- prompt/tool permission boundaries when AI agents are introduced.

### Accessibility
At minimum:
- keyboard-only journey,
- visible focus,
- semantic labels,
- live-region correctness,
- reduced motion,
- responsive zoom/width,
- accessible alternatives for drag/drop, audio or video.

### Performance/reliability
Measure:
- page/navigation latency,
- API latency,
- database query count/slow queries where material,
- AI latency separately,
- execution queue latency when introduced,
- bundle/static asset size,
- session recovery,
- failure/retry behaviour.

## Mandatory failure scenarios
The following require explicit tests when the relevant subsystem exists:
1. AI service unavailable.
2. AI returns invalid structured output.
3. Code execution failure.
4. Infinite/expensive learner code.
5. Network interruption.
6. Refresh during an activity.
7. Session expiration.
8. Database failure.
9. Invalid/malicious upload.
10. Duplicate mutation/retry.
11. Cross-institution access.
12. Cross-student workspace/evidence access.
13. Unauthorised assessment mutation.
14. Incomplete project submission.
15. Malicious prompt/input.
16. Deployment regression.

## Required personas
- novice first-year student,
- advanced engineering student,
- limited-English student,
- mobile user,
- weak-network user,
- faculty,
- placement/TPO,
- institution admin,
- mentor,
- employer,
- student founder,
- unauthorised user.

## Quality scorecard
Each major production feature is reviewed on:
- User value: 20
- Functional completeness: 20
- Educational effectiveness: 15
- Architecture/maintainability: 15
- Security/privacy: 10
- UX/accessibility: 10
- Reliability/performance: 10

Target: >=90/100 **and zero critical blockers**. The numeric score never overrides a critical security, privacy, integrity or core-function failure.

## Evidence recording format
For each slice record:
- exact commit SHA,
- test command/workflow,
- result,
- date,
- deployment ID/URL if relevant,
- failures found,
- fixes applied,
- residual unverified areas.

Never reuse test evidence from a different commit as proof for the current head.


## Independent assessment evidence slice

| Requirement | Verification | Verified behavior |
|---|---|---|
| RQ-ASSESS-001 separate assisted vs independent evidence | API + browser + progress contract | Practice evidence and `independent_platform_assessment` are distinct |
| RQ-ASSESS-002/003 bounded practical assessment | deterministic evaluator tests | server-owned task requires actual calculation/state/output |
| Evidence provenance | model/API tests | assessment ID, assessment version, evaluator version, digest, started/submitted timestamps |
| Owner privacy | API tests | other student cannot read or submit attempt |
| One active attempt | API/concurrency contract | PostgreSQL owner row lock + active attempt resume |
| Hint isolation | API + browser tests | PlaceAI hints blocked server-side for active assessed concept |
| Replay stability | API regression test | finalized evidence returns stored outcome and is not re-evaluated |
| Historical version stability | unit regression test | stored version remains resolvable even if current pointer changes |
| Responsive UX | browser widths 768/390/320 | independent assessment workspace has no supported-width overflow |
| Bootstrap preservation | interface + broad CI | `public/static/app.js` remains bootstrap; app runtime remains `app-core.js` |


## PostgreSQL/Alembic migration boundary

| Requirement | Verification | Verified behavior |
|---|---|---|
| RQ-DATA-001 migration versioning | isolated PostgreSQL CI | stamp `0036`, upgrade `0037` and `0038` |
| RQ-DATA-001 constraints/indexes | `tests/verify_lab_migration.py` | assessment columns, unique request constraint, owner indexes and user FK exist |
| RQ-SEC-001 server-side storage boundary | PostgreSQL catalog checks | RLS enabled and runtime policy exists |
| RQ-SEC-001 least privilege | PostgreSQL privilege checks | runtime/service roles have CRUD; anon/authenticated lack table SELECT |
| RQ-REL-004 rollback | Alembic CI | `0038 → 0037` removes assessment table, then re-upgrade succeeds |
| Regression after migration | full PlaceAI CI | Lab browser journey, static analysis and release hygiene remain green |

**Boundary note:** this proves the currently relevant `0036 → 0038` transition. It does not claim that historical revision 0001 is a reproducible empty-database bootstrap.


## Virtual Company first software-engineering slice

| Requirement | Verification | Verified behavior |
|---|---|---|
| RQ-VC-001 clearly simulated workplace | API + interface/browser contracts | company/role/work evidence is explicitly simulated and not employment history |
| RQ-VC-002 persisted state machine | API integration + browser refresh | onboarding → investigating → fixing → review → completed is server-owned and recoverable |
| RQ-VC-003 deterministic bug reproduction | engine/API/browser | CART-214 reproduces actual 28 vs required 75 from bounded execution |
| RQ-VC-004 objective patch evaluation | engine/API tests | hardcoded displayed output fails; hidden positive behavior and required calculation are checked |
| RQ-VC-005 connected code review | API/browser | passed first patch produces server-owned negative-quantity change request; final guarded patch is separately evaluated |
| RQ-VC-006 evidence provenance | API tests | scenario version, evaluator version, ticket, initial/final patch digests and completion timestamp are retained |
| RQ-VC-007 replay stability | API regression | finalized submission result is replayed from stored outcome rather than re-running historical evaluator |
| RQ-VC-008 owner privacy/idempotency | API + DB constraints | cross-student access denied; request IDs are idempotent; one active scenario per user is DB-constrained |
| RQ-VC-009 production storage boundary | PostgreSQL migration gate | revision 0039 checks state/attempt constraints, indexes/FKs, RLS, runtime policy and least privilege |
| RQ-VC-010 rollback | PostgreSQL migration gate | 0039 downgrades to 0038 and re-upgrades successfully |
| RQ-VC-011 responsive/progressive UX | browser widths 768/390/320 | only current professional step is exposed; no supported-width horizontal overflow |
| RQ-VC-012 recovery | browser journey | review source/review request and completed evidence survive refresh |
| RQ-VC-013 private cache policy | preview + browser assertion | anonymous Virtual Company is 401 + private/no-store + noindex/nofollow |
| RQ-VC-014 bootstrap preservation | interface/runtime verification | public bootstrap remains distinct from app-core and serves versioned Virtual Company assets |

**Scope note:** this verifies one deterministic software-engineering simulation. It does not verify a general workplace simulator, real employment, AI personas, repository integration or multiple departments.


## Private Skill Passport evidence foundation

| Requirement | Verification | Verified behavior |
|---|---|---|
| RQ-PASS-001 evidence-backed claims | API/unit/browser | Passport items are derived from StudentProfile, CodingEvidence, CodingAssessmentAttempt, VirtualCompanySession and Builder records; no synthetic competency record is invented |
| RQ-PASS-005 evidence classes remain distinct | API/browser | self-reported, practice, independent assessment, simulated workplace and project contribution are visibly separate |
| Historical provenance safety | API regression | missing assessment/lesson/scenario definitions or mismatched evaluator provenance remain visible but fail closed |
| Supportable summary counts | API/browser | `counts` excludes degraded history; `record_counts` keeps those historical records visible for provenance review |
| No universal scoring | API/interface tests | no mastery/employability/hiring score or percent is generated |
| Owner privacy | API + preview smoke | unauthenticated request is 401; recruiter/non-student denied; no cross-student lookup route; preview uses private/no-store/noindex |
| Assessment provenance | API tests | assessment ID/version/evaluator/digest/timestamp retained only when source record supports them |
| Simulation provenance | API tests | scenario/version/evaluator/ticket/patch digests/completion time retained; explicit non-employment limitation |
| Builder timestamp truthfulness | API/interface/browser | task creation timestamp is labelled `Task created`; no fabricated completion timestamp |
| Recommendation integrity | API tests | only currently supportable evidence unlocks implemented next steps |
| Historical simulation safety | API regression | unavailable scenario definition is shown as unavailable and excluded from supportable count |
| Responsive UX | browser 768/390/320 | Passport page has no supported-width horizontal overflow |
| Design/asset integrity | interface/runtime | canonical PlaceAI palette tokens, mirrored app-core/CSS and protected public bootstrap remain intact |
| Cross-feature regression | full PlaceAI CI | Coding Lab, independent assessment, Virtual Company, Builder Lab and existing workspace tests remain green |

**Scope note:** this is a private evidence index, not a public credential, hiring score, employer validation or government-recognised passport.


## Mock Interview evidence-grounded defence integration

| Requirement | Verification | Verified behavior |
|---|---|---|
| Supportable evidence only | Skill Passport unit/API | independent assessment, simulation and Builder contribution may enter interview context; assisted/self-reported/degraded history does not |
| Safe context | unit tests | no source IDs, submission digests, patch digests, workspace source or hidden evaluator data |
| Blueprint preservation | unit/route | standardized assessment remains exactly 50 questions; resume section remains exactly 4 |
| Single authoritative defence | unit/route | exactly one server-owned resume-defence question is replaced when eligible evidence exists |
| Zero score credit | subjective prompt contract | prior evidence record earns zero points; current answer alone is graded |
| Grader isolation | route persistence/normalization | safe grounding audit metadata can remain in stored question JSON but is stripped from grader-facing normalized questions |
| AI non-multiplication | prompt contract | generator may use bounded evidence only for contradiction avoidance and must not create additional evidence-grounded questions |
| Practice isolation | route/unit | ordinary practice and curated Zensar practice do not load Skill Passport evidence |
| Provider-outage termination | regression | small skill pool + AI outage + 15 practice questions terminates with unique deterministic continuity prompts |
| Student disclosure | static/runtime | compact preflight notice says evidence does not add points |
| Frontend mirror | static contract | app/public HTML, JS and CSS remain mirrored with evidence-defence cache keys |
| Authentication | exact preview | anonymous `/mock-interview/jobs` returns 401 |
| Runtime health | exact preview | health SHA matches functional head; no error/fatal logs |
| Cross-feature regression | full CI | pytest reaches 100%, Lab browser journey remains green, static analysis/release hygiene pass |

**Scope note:** evidence changes the interview challenge, not the candidate's score, ATS score, hiring status or employability score.


## Resume/ATS Skill Passport evidence alignment

| Requirement | Verification | Verified behavior |
|---|---|---|
| ATS score isolation | API regression | same PDF/target remains 66/100 before and after adding valid Python independent assessment evidence |
| Revised-PDF score isolation | API regression | unchanged draft remains 66/100; Passport evidence is absent from draft score response |
| Explicit concept mapping | Skill Passport unit | Python/Variables map through explicit supported concept identity; simulation only through `SCENARIO_CONCEPTS`; Builder only through linked concept |
| Unsupported skill safety | unit/API/browser | SQL, FastAPI, cloud and Redis receive no PlaceAI evidence without an explicit mapping |
| Evidence-class truthfulness | unit/UI | independent/simulated evidence is distinct from student-recorded Builder evidence |
| Degraded history exclusion | unit regression | unavailable/mismatched historical provenance cannot create stronger resume evidence alignment |
| Self-report/practice exclusion | unit regression | profile claims and assisted practice alone do not create strong resume evidence |
| Owner isolation | unit/API | another student's records never appear in alignment |
| Safe response | unit/API | no source IDs, digests, raw code, workspace source or hidden evaluator metadata |
| No second score | interface/static | UI is categorical only; no Passport percentage, ATS bonus or employability/hiring score |
| Existing ATS quote contract | API/browser | document scoring and exact PDF quotes remain unchanged |
| Existing revised PDF workflow | browser | 66/100 becomes 100/100 only after real Redis text is added to the revised PDF |
| Workspace mirror | static contract | app JS == public app-core; app CSS == public CSS; protected public bootstrap remains separate |
| Cache privacy | unit/preview | `/students/resume*` fails closed with private/no-store/noindex, including unauthenticated 401 |
| Exact preview | runtime | health SHA matches functional head, resume-passport1 assets served, no error/fatal logs |
| Cross-feature regression | full CI | isolated PostgreSQL migration gate, Lab browser, Resume browser, static analysis and release hygiene pass |

**Scope note:** this aligns private PlaceAI evidence with selected resume requirements. It does not change ATS/document scoring, verify the entire resume claim, auto-write a resume, prove broad mastery, or create a hiring recommendation.


## Career Roadmap Skill Passport evidence-aware starting point

| Requirement | Verification | Verified behavior |
|---|---|---|
| Self-reported input preservation | unit/API/browser | `current_skills` survives unchanged in generation, persistence and display |
| Supportable evidence only | Skill Passport unit | only currently supportable assessment/simulation/practice/Builder records enter the bounded snapshot |
| Degraded-history exclusion | unit regression | unavailable/mismatched assessment provenance cannot enter supportable roadmap evidence |
| Evidence-class truthfulness | unit/prompt/UI | assisted practice, simulation and student-recorded Builder contribution retain explicit narrower limitations |
| No self-report duplication | unit | profile self-report remains student input and is absent from the server-owned evidence snapshot |
| Safe evidence payload | unit/API | source IDs, digests, raw code/workspace source, evaluator internals and universal scores are absent |
| Explicit skill mapping | unit | only deterministic supported concept/scenario mappings produce roadmap skill tags |
| No readiness/mastery inference | prompt contract/UI | evidence cannot create mastery, employability, hiring-readiness or job-readiness claims/scores |
| Market-evidence independence | generation tests/code review | PlaceAI evidence cannot be cited as market demand; fresh public-market sources remain required |
| Persistence separation | API/model regression | evidence snapshot is stored separately from student input and from public-market sources |
| Owner privacy | API/static/preview | snapshot queries are owner-scoped; anonymous `/roadmap/status` is 401 with private/no-store/noindex |
| UI separation | browser | starting skills, PlaceAI evidence and market sources are visibly distinct |
| Selector regression | browser 1440/390 | cover priority chips remain exactly three; starting-skill chips use a separate namespace |
| Frontend mirror | static/runtime | app/public roadmap JS and theme CSS remain mirrored and served with the corrected namespace |
| Exact preview | runtime | `dpl_D39kZTgy44qii8AhyaZHawYQURF4` health SHA matches `1f72928...`; no warning/error/fatal logs |
| Cross-feature regression | full CI | PlaceAI CI, Security Audit, Release Integrity and Capacity Guard all pass on the functional head |

**Scope note:** this improves roadmap starting-point evidence. It does not verify every skill claim, change public-market research into private evidence, or create a mastery/employability/hiring score.


## Builder Lab discovery and validation evidence

| Requirement | Verification | Verified behavior |
|---|---|---|
| RQ-BUILD-001 discovery/validation partial | API + browser | customer segment, current alternative, riskiest assumption, success signal and real-world finding persist |
| RQ-BUILD-002 evolving assumptions | API + model | discovery is append-only; current revision is explicit and history remains |
| Evidence revision integrity | API + PostgreSQL | each validation record has a required FK to the exact discovery revision it tested |
| Stale-evidence protection | API + browser | new discovery revision resets current evidence counts; history retains its tested assumption |
| Truthful evidence meaning | API + UI + review | student-recorded findings never become independent market validation, PMF, employment, mentor or investor approval |
| Validation ordering/time | API | validation requires discovery; future-dated evidence is rejected |
| Bounded semantics | Pydantic + DB | method, participant type and outcome are constrained |
| Retry safety | API + DB | request IDs are idempotent per project; conflicting retries are rejected |
| Non-scoring guidance | API + UI | discovery-missing / evidence-needed / evidence-recorded only |
| Owner isolation | API | cross-student access is hidden; nonstudent role denied |
| Durable schema | migration + PostgreSQL | revision 0040 adds discovery/validation tables with FKs, checks, indexes, RLS and least privilege |
| Rollback | migration | 0040→0039 removes Builder discovery tables while retaining Virtual Company; 0039→0038 then re-upgrades |
| Browser journey | Playwright | project → discovery → validation → learning task → Skill Passport stays green |
| Responsive UI | 768/390/320 browser widths | no horizontal overflow in Builder discovery/validation path |
| XSS-safe rendering | code review | student-entered assumptions/findings render via `textContent` |
| Serverless shell | static + runtime | app/public/embedded shell align; bootstrap/core use `20261206-builder-discovery1` |
| Private preview | runtime | anonymous Builder route is 401 + private/no-store + noindex/nofollow |
| Exact preview | runtime | `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f` health matches `72a61891...`; error scan clean |
| Cross-feature regression | full CI | CI, Security Audit, Release Integrity, Capacity Guard and release hygiene pass |

**Scope note:** first founder-workspace evidence stage only. KI-007 remains open.


## Builder Lab MVP product brief — GitHub-verified, exact preview pending

| Requirement | Verification | Current evidence |
|---|---|---|
| Brief requires current validation | API + browser | discovery alone cannot create a brief; current validation is required |
| Server-owned provenance | API | client `discovery_revision_id` is rejected; server binds active discovery revision |
| New evidence review | API + browser | later validation produces `brief_review_after_new_evidence` |
| Discovery change staleness | API + browser | prior brief becomes stale and remains historical |
| Current/history separation | API + browser | current is separate; history excludes current and is capped after filtering |
| Bounded planning fields | Pydantic/API | list counts, item lengths and case-insensitive duplicates are bounded/rejected |
| No startup/readiness score | API/UI copy | deterministic states only; no PMF/demand/approval inference |
| Retry safety | API + DB uniqueness | identical retry is stable; conflicting reuse is rejected |
| Owner/role isolation | API | cross-student access hidden; non-student mutation denied |
| Append-only DB evidence | migration verifier | MVP table grants only SELECT/INSERT to runtime/service roles |
| Migration lifecycle | CI | upgrade through 0041; 0041→0040→0039→0038 rollback; re-upgrade to 0041 |
| Storage fail-closed | API contract | production Lab readiness checks the MVP table |
| Browser journey | full CI | validation → MVP current → new-evidence review → stale discovery → revised current |
| Responsive layout | browser 768/390/320 | no horizontal overflow in tested Builder flow |
| Static/serverless mirrors | static + CI | app/public core & CSS equal; app/public/embedded shell aligned; cache key brief2 |
| Exact-head GitHub gates | Actions | CI, Security, Release Integrity and Capacity Guard green at `bc6333d...` |
| Exact-head Vercel preview | release gate | **pending / externally blocked by daily Vercel deployment quota** |

**Release meaning:** implementation is GitHub-verified but cannot be called preview-verified until an exact Vercel deployment for the final head exists and runtime checks are repeated.
