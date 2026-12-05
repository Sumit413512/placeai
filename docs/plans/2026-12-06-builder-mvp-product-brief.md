# Builder Lab MVP product brief — implementation plan

**Date:** 2026-12-06  
**Next branch:** `feat/builder-mvp-product-brief-20261206`  
**Required base:** recorded/verified Chunk 9 tracking head; do not branch from an unrecorded functional head.

## Objective
Advance Builder Lab from discovery/validation into the first planning stage required by RQ-BUILD-001/003. A student should be able to convert a current discovery assumption into a bounded MVP product brief without PlaceAI inventing customer needs, market demand or startup readiness.

## Evidence/provenance rule
Every product brief revision is permanently linked to the exact `BuilderDiscoveryRevision` that informed it.

This is mandatory because:
- discovery assumptions evolve,
- validation evidence already belongs to a specific discovery revision,
- an old brief must not silently become the plan for a new assumption.

When new validation evidence is recorded after the current brief:
- the brief remains historical evidence but is marked review-needed,
- the student is prompted to revise it before expanding build scope.

When discovery changes:
- historical briefs remain visible,
- the most recent brief can be reported as stale for the current discovery,
- no brief is silently rewritten or reattached,
- the student is asked to review/create a new brief.

## Proposed durable model
`builder_lab_mvp_brief_revisions`:
- `id`
- `project_id`
- `discovery_revision_id`
- `request_id`
- `user_outcome`
- `value_proposition`
- `must_have_json` — 1–7 bounded short items
- `non_goals_json` — 0–7 bounded short items
- `success_measure`
- `constraints_json` — 0–7 bounded short items
- `created_at`

Required database constraints:
- unique `(project_id, request_id)`,
- FK to project,
- FK to discovery revision,
- bounded payload validation at API and application layer,
- PostgreSQL RLS,
- no direct `anon` or `authenticated` table privileges,
- service/runtime grants only,
- append-only revisions.

## Deterministic state
No startup score, validation percentage or readiness score.

Allowed server-derived state:
- `discovery_required`
- `validation_required`
- `brief_needed`
- `brief_current`
- `brief_review_after_new_evidence`
- `brief_stale_after_discovery_change`

The state must derive from stored revision relationships only.

## UX
Within the existing Builder project detail:
1. Discovery and validation remain the source assumption/evidence stage.
2. Add a compact MVP brief stage below the current discovery/validation summary.
3. Keep the brief form unavailable until the current assumption has validation evidence.
4. Show which assumption revision the brief is based on.
5. Show current vs stale status.
6. Use compact fields/cards rather than one giant prompt.
7. Preserve PlaceAI white/sky-blue design tokens.
8. Keep widths 768/390/320 overflow-safe.

Fields:
- Intended user outcome
- Value proposition
- Must-have MVP scope
- Explicit non-goals
- Observable success measure
- Build constraints

## Truthfulness boundary
Must not:
- say the idea is independently validated,
- claim product-market fit,
- invent customer needs/interview findings,
- invent market size/demand,
- invent features “requested by users,”
- claim investor/mentor approval,
- turn the brief into an employability/founder score.

The brief is student-authored planning evidence.

## API acceptance
- student-only and owner-only,
- creation blocked when discovery is absent,
- creation also blocked until the current discovery revision has at least one validation-evidence record,
- request retry is idempotent,
- same request ID + different payload is 409,
- revision is linked server-side to the active discovery revision,
- new discovery makes the latest prior brief stale,
- historical briefs remain readable,
- bounded list/item/field validation,
- no client-supplied owner or discovery provenance override.

## PostgreSQL acceptance
- new Alembic revision after 0040,
- upgrade/downgrade/re-upgrade in isolated PostgreSQL,
- project/discovery FKs,
- request uniqueness,
- required indexes,
- RLS and least privilege,
- durability/idempotency regression.

## Browser acceptance
End-to-end:
project → discovery → validation → MVP brief → linked learning task → Skill Passport.

Also verify:
- current assumption shown,
- brief becomes stale after discovery revision changes,
- historical brief remains visible,
- no “validated”/PMF copy,
- mobile 768/390/320,
- existing Coding Lab, assessment, Virtual Company and Skill Passport regressions remain green.

## Explicit later slices
Do not overload this slice with:
- requirements-to-task traceability,
- architecture/data/API decision records,
- repository/PR integration,
- testing/deployment records,
- mentor review,
- team collaboration,
- verified pilots,
- founder finance/pricing/GTM,
- public project credentials,
- AI mentor orchestration.

Production promotion remains a separate decision.
