# Builder Lab problem discovery and validation evidence — implementation plan

**Date:** 2026-12-06  
**Branch:** `feat/builder-discovery-validation-20261206`  
**Base:** `c7c1178a7401abd99fe776cd7002bef908e24c7f`

## Objective
Advance Builder Lab from a private task list toward the founder/product workspace required by RQ-BUILD-001 and RQ-BUILD-002. Students define who has the problem, document the current alternative, name the riskiest assumption, choose an observable success signal, and record real-world findings before increasing build scope.

## Truthfulness boundary
This slice never fabricates customers, interviews, survey responses, demand, product-market fit, mentor approval, pilots, partnerships or revenue. Validation records are student-authored. PlaceAI does not independently verify participants or market demand and does not label an idea “validated” solely because records exist.

## Evidence model
Discovery is append-only. Each revision stores:
- target customer segment,
- current alternative/workaround,
- riskiest assumption,
- observable success signal,
- server record timestamp.

Every validation record is permanently linked to the exact discovery revision it tested. This prevents evidence gathered for an old assumption from being presented as evidence for a newer assumption. When a new discovery revision is created, the current-revision evidence state returns to “evidence needed,” while historical evidence remains visible.

Validation records store:
- method: interview / observation / survey / usability test,
- participant type rather than a participant name/contact field,
- date observed,
- bounded finding,
- outcome: supports / mixed / challenges,
- linked discovery revision,
- server record timestamp.

Request IDs are unique per project for retry safety. Conflicting retries are rejected. This first slice caps projects at 25 discovery revisions and 50 validation records.

## Deterministic guidance
There is no validation percentage or score. The server returns only:
- discovery missing,
- evidence needed,
- evidence recorded.

Challenging evidence prompts revision/retest. Mixed evidence prompts a discriminating follow-up. Supporting-only evidence prompts the student to seek disconfirming evidence. Historical evidence never automatically transfers to the current assumption.

## Security and privacy
- student-only routes,
- owner lookup on every read/mutation,
- validation cannot be created before a discovery brief,
- future-dated evidence is rejected,
- no name/contact field exists for participants,
- UI tells students not to enter participant names, contact details or sensitive information,
- production storage readiness includes the new tables,
- PostgreSQL RLS enabled,
- direct `anon` and `authenticated` table access denied,
- backend runtime/service role limited to required table privileges.

## Migration
Revision `20261206_0040` adds:
- `builder_lab_discovery_revisions`,
- `builder_lab_validation_records`.

CI verifies:
1. `0036 → 0037 → 0038 → 0039 → 0040`,
2. `0040 → 0039` removes the new Builder tables while retaining Virtual Company,
3. `0039 → 0038` removes Virtual Company,
4. re-upgrade to `0040`.

## UX
Builder Lab remains a focused workspace rather than a giant prompt form. Project detail shows current discovery decision, current-revision evidence state, next action, historical validation records, learning-linked tasks and the project evidence journey.

## Acceptance tests
- owner-only discovery and validation,
- role denial,
- validation blocked until discovery exists,
- idempotent retry and conflicting retry rejection,
- append-only discovery revision selection,
- validation permanently tied to the tested revision,
- new assumption resets current evidence state without erasing history,
- future-date and enum rejection,
- deterministic non-scoring summary,
- PostgreSQL durability/constraints/FKs/RLS/rollback,
- browser create → discovery → validation → learning-linked task flow,
- mobile widths 768 / 390 / 320,
- app/public JS and CSS mirrors,
- all exact-head CI/security/release/capacity gates and exact Vercel preview checks.

## Non-goals
AI mentor generation, team collaboration, repository/PR integration, public sharing, mentor/employer verification, institutional pilot marketplace, payments/funding and public Skill Passport credentials are separate slices.

Production promotion is not part of this slice.
