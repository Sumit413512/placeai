# PlaceAI independent assessment evidence slice

**Designed:** 2026-12-05  
**Status:** implemented and preview-verified at `8ed15fa3623c4f56bab66f3910f9f8b1c0334672`  
**Parent functional baseline:** `0ade74d08f355e6ed95dcfc0048d320699557208`

## Why this is the next slice
The current Coding Lab produces useful server-checked **practice evidence**, but practice can include graduated hints and a reference solution. Therefore it must not be represented as independent mastery or used directly as verified Skill Passport evidence.

Before adding more curriculum breadth, PlaceAI needs one end-to-end example of evidence that is explicitly separated from assisted learning.

## Slice boundary
Implement independent assessment for **one existing Python concept first**. Do not build a universal exam platform in this slice.

The assessment will:
- use the existing bounded deterministic interpreter,
- present a server-owned, versioned task,
- provide no PlaceAI hint/reference-solution endpoint inside the assessment,
- allow the learner to run their code because normal professional engineering includes execution and debugging,
- evaluate the final submission deterministically,
- store owner-scoped assessment provenance separately from practice evidence,
- state clearly that PlaceAI does not claim to prevent use of external AI/tools outside the platform.

## Required data provenance
Create a dedicated assessment attempt record rather than overloading `CodingEvidence`.

Minimum fields:
- attempt ID,
- user ID,
- concept/assessment ID,
- assessment version,
- evidence mode = `independent_platform_assessment`,
- task variant/version identifier,
- state (started/submitted),
- pass/fail,
- submission digest rather than raw source unless a later documented policy explicitly requires source retention,
- started/submitted timestamps,
- evaluator version.

All mutations must be owner-scoped and idempotent.

## API contract
### Start
Creates or resumes an owner-scoped attempt and returns:
- attempt ID,
- concept,
- task instructions,
- starter code if pedagogically justified,
- assessment/evaluator version,
- explicit assistance policy.

It must not return expected output, hidden rubric values, reference solution or hint data that reveals the answer.

### Run
May reuse the bounded execution engine for the learner's own code. This is execution feedback, not answer assistance.

### Submit
- validates ownership and assessment version,
- runs the deterministic evaluator,
- records the outcome once,
- returns evidence wording that describes the exact scope assessed,
- does not call the result general skill mastery.

## UI
After a learner has sufficient practice evidence, show one clear secondary action such as **Verify independently**.

Assessment workspace:
- concise task,
- editor,
- Run,
- Submit for verification,
- no Learn/Debug/Hint/Reference controls,
- no decorative proctoring or unsupported “AI cheating detection” claims,
- clear statement: “PlaceAI assistance is disabled in this assessment. External tool use cannot be technically guaranteed by this browser session.”

On completion, show:
- task result,
- assessed concept,
- assessment version,
- evidence level,
- what the result does and does not prove.

## Security and integrity
- student auth required,
- other students receive 404/denial for attempt IDs,
- no client-supplied pass/fail,
- no client-supplied rubric,
- bounded execution limits remain active,
- duplicate submit is idempotent,
- submitted source is not persisted in this slice; retain digest and deterministic result evidence,
- no production enablement without reviewed migration.

## Acceptance tests
1. Start attempt as authenticated student.
2. Another student cannot read/submit it.
3. Task payload does not contain reference solution or hidden evaluator fields.
4. Supported code runs under existing limits.
5. Correct solution passes deterministic checks.
6. Output-only or state-invalid spoof does not pass when rubric requires state/events.
7. Incorrect solution records a failed assessment attempt.
8. Duplicate submission cannot create duplicate evidence.
9. Practice hints do not count as independent assessment evidence.
10. Progress/Skill Passport-facing API distinguishes `practice` from `independent_platform_assessment`.
11. Refresh can recover the active assessment.
12. 320/390/768 responsive checks pass.
13. Existing Learn/Debug/Challenge journey remains unchanged.
14. Full repository CI/security/release gates pass.

## Explicit non-goals
- no claim that external AI usage is prevented,
- no face/emotion/proctor inference,
- no public Skill Passport yet,
- no employer certification claim,
- no broad mastery score,
- no additional programming language,
- no new AI tutor in this slice.

## Definition of success
A student can practise with assistance, then enter a visibly separate assessment mode and produce a versioned, owner-scoped, server-evaluated evidence record whose meaning is precise and auditable.


## Verification result
The implemented slice passed the exact-head verification gates:
- PlaceAI CI — success.
- PlaceAI Security Audit — success.
- PlaceAI Release Integrity — success.
- PlaceAI Assessment Capacity Guard — success.
- Browser learner journey — success.
- Exact Vercel preview — READY.
- Runtime error/fatal scan — clean in verification window.

The slice deliberately remains narrower than "mastery":
- only `python.variables.v1` has an independent assessment,
- code execution/debugging remains available,
- PlaceAI hints/reference solutions are blocked for the assessed concept while an attempt is active,
- external tool use is not claimed to be prevented,
- public Skill Passport verification is not yet implemented.
