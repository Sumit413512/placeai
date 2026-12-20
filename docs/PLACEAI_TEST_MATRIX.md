# PlaceAI test matrix

**Last updated:** 2026-12-05  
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
| RQ-BUILD-001/002 partial | Builder API/browser workflow | private project/task persistence in supported environment | not full founder lifecycle |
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
