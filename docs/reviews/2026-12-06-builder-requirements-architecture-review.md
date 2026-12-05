# Builder Lab requirements and architecture decisions — independent review checklist

**Prepared:** 2026-12-06  
**Target branch:** `feat/builder-requirements-architecture-20261206`  
**Target migration:** `20261206_0042`  
**Status:** checklist prepared before implementation attachment; do not mark verified until exact-head gates complete.

## Review objective
Verify that Builder Lab turns a current evidence-linked MVP brief into explicit engineering requirements and decision records without inventing customer needs, hiding trade-offs, claiming optimal architecture, or losing provenance when requirements/MVP assumptions change.

## Acceptance checklist

### Requirement provenance
1. Requirements cannot be created until the MVP brief is current.
2. New requirement provenance is server-owned; client cannot supply/override MVP brief provenance.
3. A requirement gets an immutable logical requirement key.
4. Revisions retain the same logical key and create a new append-only record.
5. Requirement acceptance criteria are bounded, observable text items.
6. Duplicate criteria are rejected case-insensitively.
7. Requirement priorities are bounded to must / should / could.
8. Current requirements are sorted must → should → could.
9. New MVP brief makes prior requirement revisions historical/stale rather than silently current.

### Architecture / data / API / security decisions
10. Decision type is bounded to architecture / data / API / security.
11. A new decision can reference only current/latest requirement revisions for the current MVP brief.
12. Unknown, cross-project, old-MVP or superseded requirement revisions are rejected for new decisions.
13. Alternatives and risks are required and bounded.
14. Decision rationale is required.
15. Decision revision retains an immutable logical decision key.
16. Existing idempotent decision replay remains stable even after the referenced requirement is later revised.
17. New decision revisions must reference current requirement revisions.
18. No architecture/readiness/scalability score exists.
19. UI/API do not claim the chosen decision is optimal, scalable, secure or mentor-approved.

### Task traceability
20. Task may optionally reference one exact requirement revision.
21. New linked tasks may reference only a current requirement revision.
22. Existing tasks retain the exact requirement revision they were created against after requirement/MVP revisions.
23. Task traceability does not claim implementation success or market success.
24. Existing Coding Lab concept linkage remains independent and intact.

### Persistence and security
25. Requirement and decision revisions are append-only at runtime privilege level.
26. Association records are append-only.
27. RLS is enabled.
28. `anon` and `authenticated` have no table privileges.
29. Runtime/service roles have only `SELECT, INSERT` on new planning evidence tables.
30. Project/MVP/requirement/decision FKs and request uniqueness are verified.
31. Migration `0042 → 0041` removes only the new planning layer and task traceability column while preserving MVP brief data.
32. Full rollback chain and re-upgrade remain green.

### UX / regression
33. Current requirements and current decisions are visually distinct from history.
34. Revision controls are explicit; no in-place history rewrite.
35. Architecture decisions show linked requirement keys.
36. Task UI shows linked requirement key/title.
37. Planning blocks while MVP brief is review-needed/stale.
38. Responsive widths 768 / 390 / 320 have no horizontal overflow.
39. App/public core JS mirror.
40. App/public Lab CSS mirror.
41. App/public/embedded shell parity and bootstrap sentinel.
42. Existing Coding Lab, assessment, Virtual Company, Builder discovery/MVP and Skill Passport journeys remain green.

## Truthfulness boundary
This slice must not:
- invent requirements from customer research,
- manufacture performance/latency/load/cost numbers,
- claim architecture is “industry standard” without documented basis,
- claim mentor/security approval,
- claim requirements prove product-market fit,
- auto-generate code as a substitute for student decisions.

## Release boundary
Production promotion is excluded. If Vercel’s daily quota still prevents exact preview deployment, record GitHub verification and runtime blocker separately; do not mark the slice preview-verified.
