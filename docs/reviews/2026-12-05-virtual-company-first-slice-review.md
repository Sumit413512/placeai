# Independent review — Virtual Company first software-engineering slice

**Review date:** 2026-12-05  
**Functional verification SHA:** `23abe4ed1ee98a5a867a880f4932e1da024b075f`  
**PR:** #352  
**Branch:** `feat/virtual-company-first-slice-20261205`

## Review boundary
This review covers one clearly simulated software-engineering workflow: Northstar Commerce / Junior Backend Developer / Cart Service / CART-214. It does not claim that the complete PlaceAI Virtual Company vision is implemented.

## Findings corrected during review

### VC-RV-001 — renderer used the broader Coding Lab flag
**Severity:** High for fail-closed rollout  
The navigation was conditional, but direct rendering initially checked `codingLabEnabled` rather than Virtual Company’s own storage/readiness state.

**Correction:** navigation and direct rendering now require `virtualCompanyEnabled`, populated from `/virtual-company/status`.

**Verification:** interface contract, exact served app-core inspection and full CI.

### VC-RV-002 — Virtual Company lacked the explicit private/no-store middleware path
**Severity:** High for private workspace caching  
Authentication correctly returned 401, but the dedicated private-learning cache rule originally covered Learning/Coding/Builder only.

**Correction:** `/virtual-company/*` now receives the same private/no-store/noindex treatment.

**Verification:** browser assertion and exact Vercel preview returned 401 + `private, no-store` + `noindex, nofollow`.

### VC-RV-003 — stage semantics confused current with completed
**Severity:** Medium UX/accessibility  
The pre-session strip initially had no current step, and an earlier implementation treated the current step as already done.

**Correction:** Onboard is current before session start but not complete; prior steps become done, and the completed final stage may be both current and done. Current stage uses `aria-current="step"`.

**Verification:** browser contract, source review and exact served v4 runtime.

### VC-RV-004 — evidence/version/database invariants required stronger provenance
**Severity:** High for future Skill Passport reuse  
A simulation record must remain interpretable after scenario/evaluator evolution and must not depend only on application-level “one active session” logic.

**Correction:** immutable scenario version lookup, evaluator version, initial/final patch digests, state/attempt check constraints and a partial unique active-session index were added.

**Verification:** API tests, historical-version test and PostgreSQL revision 0039 catalog/constraint checks.

## Product/educational review
Positive evidence:
- user performs an actual bug-fix workflow rather than chatting with an AI persona,
- bug reproduction is derived from deterministic bounded execution,
- hardcoding only the displayed example does not satisfy hidden behavior checks,
- the review request is connected to the same ticket and project state,
- source/workflow state persists across refresh,
- completion evidence is versioned and narrowly worded,
- no salary, employability, performance percentage or real-employment claim is fabricated.

Remaining scope:
- one scenario only,
- restricted Python subset,
- no multi-person team,
- no real Git repository/PR,
- no AI manager/product/QA personas,
- no multiple departments,
- no validated claim that completing one scenario establishes general professional readiness.

## Architecture/security review
Verified:
- dedicated session/event persistence,
- server-owned state transitions,
- owner-scoped reads/mutations,
- idempotent action records,
- DB check constraints,
- partial unique active-session invariant,
- PostgreSQL RLS/runtime policy/least privilege,
- private/no-store/noindex response treatment,
- protected production bootstrap remains separate from app-core.

## Release decision
The first Virtual Company scenario is **preview-verified as a narrow product slice** at `23abe4ed1ee98a5a867a880f4932e1da024b075f`. It is not production-promoted and must not be marketed as real employment, a complete Virtual Company, or a general competency certification.

The next evidence-layer feature may consume its completed simulation provenance only under the explicit evidence class `simulated_workplace`.
