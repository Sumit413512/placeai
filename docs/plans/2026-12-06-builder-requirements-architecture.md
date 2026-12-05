# Builder Lab requirements and architecture decisions — proposed Chunk 11 plan

**Prepared:** 2026-12-06  
**Do not attach implementation until:** Chunk 10 has final exact-head CI and runtime verification recorded.

## Requirement alignment

This slice advances:
- RQ-BUILD-001: planning/design,
- RQ-BUILD-002: persistent evolving evidence,
- RQ-BUILD-003: requirements, architecture, data/API planning and task traceability.

It does not implement repository integration, deployment execution, team collaboration, mentor review or First Pilot.

## Product objective

After an evidence-linked MVP brief exists, let a student turn that brief into a small engineering decision record rather than jumping directly into generated code.

The workspace should answer:
1. What product requirements are in scope?
2. Which requirement came from which MVP must-have?
3. What architecture/data/API decisions were made?
4. What alternatives were considered?
5. What trade-offs/risks were accepted?
6. Which Builder task implements which requirement?

## Provenance model

Every product requirement revision must be linked to:
- project,
- current MVP brief revision,
- immutable requirement ID.

Every architecture decision record must be linked to:
- project,
- current MVP brief revision,
- one or more requirement IDs where relevant.

A later MVP brief must make previous current planning records visibly stale. Nothing is silently reattached.

## Proposed durable records

### builder_lab_requirement_revisions
- id
- project_id
- mvp_brief_revision_id
- requirement_key
- request_id
- title
- description
- acceptance_criteria_json
- priority: must / should / could
- created_at

### builder_lab_architecture_decisions
- id
- project_id
- mvp_brief_revision_id
- request_id
- decision_type: architecture / data / api / security
- decision
- rationale
- alternatives_json
- risks_json
- requirement_keys_json
- created_at

## Truthfulness / learning boundary

Do not:
- invent requirements from customer interviews,
- claim a decision is industry-best or scalable without evidence,
- invent latency/cost/load numbers,
- claim mentor/architect approval,
- auto-generate a full architecture and ask the student to accept it,
- hide alternatives/trade-offs behind AI output.

The student must author or explicitly choose the decision; any later AI mentor must explain and challenge it rather than replacing the student.

## Deterministic state

No architecture/readiness score.

Suggested states:
- mvp_brief_required
- requirements_needed
- requirements_current
- architecture_needed
- planning_current
- planning_stale_after_mvp_change

## Task traceability

Extend Builder tasks with an optional requirement key only after the requirement exists.

Task evidence should then be able to say:
- which requirement it implements,
- linked Coding Lab concept if any,
- completion state.

It must not claim the task proves product success.

## Security / persistence

- owner-only,
- strict request schemas,
- server-owned provenance,
- append-only decision history,
- idempotent request IDs,
- PostgreSQL FKs/uniqueness/indexes,
- RLS/direct browser-role denial,
- minimum runtime privileges,
- bounded arrays/text,
- no arbitrary HTML.

## UX

Keep the founder workspace compact:
- MVP brief summary first,
- requirements in small cards/table,
- architecture decision records in collapsible cards,
- task traceability visible without a giant side panel,
- PlaceAI white/sky-blue design system,
- responsive at 768 / 390 / 320,
- history collapsed by default.

## Acceptance tests

API:
- cannot create requirement without current MVP brief,
- requirement server-bound to current brief,
- same key supports append-only revisions,
- decision cannot reference unknown requirement keys,
- client cannot override provenance,
- cross-student and non-student denial,
- idempotent retry/conflict rejection,
- new MVP brief makes old planning state stale.

PostgreSQL:
- new migration after 0041,
- upgrade/downgrade/re-upgrade,
- FKs to project/MVP brief,
- requirement-key indexes,
- request uniqueness,
- append-only runtime grants,
- RLS/least privilege.

Browser:
- discovery → validation → MVP brief → requirements → architecture decision → task traceability,
- stale state after revised MVP brief,
- history remains visible,
- no unsupported scalability/approval claims,
- mobile overflow checks,
- existing Coding Lab/Virtual Company/Skill Passport regressions remain green.

## Explicit later slices

- repository/PR integration,
- code/test artifacts,
- deployment evidence,
- security review workflow,
- teams/collaboration,
- mentor/employer verification,
- First Pilot,
- AI mentor orchestration,
- launch/growth/pricing/GTM.
