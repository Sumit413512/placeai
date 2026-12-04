# PlaceAI Virtual Company — first software-engineering vertical slice

**Designed:** 2026-12-05  
**Status:** implemented and preview-verified at `23abe4ed1ee98a5a867a880f4932e1da024b075f`; not production-promoted  
**Parent verified baseline:** `ea42eaacd6d1c43831192faf304712be3856b869`

## Purpose
Build the first genuinely stateful PlaceAI professional simulation. This is not a chatbot, fake employer, decorative company dashboard or employment-history generator.

The first slice simulates a student joining a clearly fictional software company as a junior backend developer and completing one connected engineering ticket through an actual persisted workflow.

## Scenario
**Simulated company:** Northstar Commerce  
**Role:** Junior Backend Developer  
**Project:** Cart Service  
**Ticket:** CART-214 — incorrect line-total calculation

The learner receives:
- concise onboarding context,
- project architecture note,
- existing bounded Python code,
- a reproducible bug,
- an engineering ticket,
- automated execution feedback,
- objective patch evaluation,
- a code-review change request,
- final verification evidence.

The company and work experience must always be labelled simulated.

## Required state machine
`onboarding → investigating → fixing → review → completed`

Invalid transitions fail closed.

### Onboarding
Student reads role/project context and explicitly joins the sprint.

### Investigating
Student reproduces the server-owned bug. The simulation shows actual vs required behavior from deterministic execution.

### Fixing
Student edits the existing code, may run it in the restricted interpreter, and submits a patch.

The first patch must:
- preserve the required function contract,
- calculate line total from unit price × quantity,
- pass hidden positive-value behavior checks,
- not pass by hardcoding only the displayed example.

### Review
After the functional fix passes, a deterministic code-review request asks the student to protect the service from negative quantities by clamping them to zero before calculation.

The final patch must:
- retain correct positive behavior,
- return zero for quantity zero,
- return zero for negative quantity,
- use the required calculation rather than output spoofing.

### Completed
The simulation records completion evidence tied to:
- scenario/version,
- ticket,
- deterministic evaluation result,
- patch digests,
- timestamps.

It must state that this is simulated workplace evidence, not employment history.

## Persistence
Create dedicated owner-scoped Virtual Company records rather than overloading Builder Lab.

Minimum session fields:
- session ID,
- user ID,
- idempotency request ID,
- scenario ID/version,
- state,
- persisted workspace source,
- attempt count,
- initial/final patch digests,
- started/updated/completed timestamps.

Create an action/event record for mutation idempotency and auditability:
- session ID,
- request ID,
- event type,
- outcome,
- payload digest,
- timestamp.

## API acceptance
- student auth required,
- recruiter/institution roles denied by the student dependency,
- one active session per student/scenario,
- another student cannot read or mutate the session,
- duplicate request IDs are idempotent,
- wrong-state actions return 409,
- run uses the bounded deterministic interpreter,
- hidden evaluator rules never appear in public scenario payload,
- workspace source persists across refresh,
- completed evidence is replay-stable.

## UI acceptance
Place Virtual Company inside the existing Learning journey after Coding Lab.

The interface must use progressive disclosure:
1. role/onboarding,
2. ticket reproduction,
3. patch workspace,
4. code review,
5. completion evidence.

Avoid showing every professional tool at once.

The first UI must contain only meaningful areas:
- role/project context,
- current ticket,
- code workspace,
- execution/test result,
- review feedback,
- stage progress.

Use the canonical PlaceAI navy/blue/white palette and existing interaction patterns.

## Failure/edge tests
- unauthenticated/private access,
- cross-student access,
- invalid transition,
- duplicate mutation,
- unsupported code,
- hardcoded/spoofed output,
- failed first patch,
- failed review patch,
- refresh/session recovery,
- completed-session replay,
- mobile widths 768/390/320,
- bootstrap preservation,
- production flag/storage fail-closed behavior.

## Non-goals for this slice
- no AI manager/persona,
- no arbitrary generated workplace tasks,
- no GitHub repository integration,
- no real employer,
- no job/placement claim,
- no salary/performance score,
- no general-purpose code sandbox,
- no team/collaboration,
- no multiple departments.

## Definition of success
A real student can enter a clearly simulated workplace, reproduce a real deterministic bug, modify persisted code, pass objective automated checks, respond to a connected code-review request, complete the ticket, refresh/recover the session, and receive narrowly worded simulation evidence.


## Verification result
The first vertical slice passed exact functional-head verification:
- PlaceAI CI — success.
- PlaceAI Security Audit — success.
- PlaceAI Release Integrity — success.
- PlaceAI Assessment Capacity Guard — success.
- Isolated PostgreSQL revision 0039 migration/downgrade/re-upgrade — success.
- Browser end-to-end journey — success.
- Exact Vercel preview — READY and health release SHA matched.
- Anonymous Virtual Company boundary — 401 + private/no-store + noindex/nofollow.
- Runtime error/fatal scan — clean in the verification window.

The slice remains intentionally narrow: one deterministic simulated company/project/ticket, restricted Python execution, no real employer, no team/repository integration, no AI manager/personas and no employment-history claim.
