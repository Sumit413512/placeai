# PlaceAI Career Roadmap — evidence-aware starting point

**Designed:** 2026-12-05  
**Status:** implementation starting  
**Parent baseline:** verified Resume/ATS evidence-alignment documentation head `3515f8ab5c5d19f0953977fed634652f32a928b8`

## Purpose

Make Career Roadmap distinguish what a student says they know from what PlaceAI can currently support with private evidence.

The student keeps full control of `current_skills`. PlaceAI must not rewrite or hide that input. A separate server-owned evidence snapshot helps the roadmap choose whether a market-priority skill should be learned, validated, deepened or applied.

## Hard boundaries

- `current_skills` stays student-reported input.
- Profile skills stay self-reported unless separately supported.
- No mastery, employability, placement or hiring-readiness score.
- Independent assessment proves only the specific assessed concept.
- Simulation remains simulation, not employment.
- Builder contribution remains student-recorded, not independent verification.
- Assisted practice and self-report alone are not strong supportable evidence.
- Degraded historical provenance is excluded.
- Public-market demand claims still require fresh sources.
- Evidence must never substitute for market research.
- No cross-student evidence.
- No public Skill Passport sharing.

## Evidence snapshot

At generation time, create a bounded private snapshot containing only:
- supportable evidence class,
- human title,
- explicit tags derived from current supported concept/scenario links,
- verification class,
- narrow limitation.

Exclude:
- source IDs,
- request IDs,
- digests,
- source code,
- hidden evaluator data,
- raw documents,
- historical unavailable/mismatched records.

The snapshot is attached by the server after roadmap normalization so the research provider cannot fabricate or mutate it.

## Starting-point semantics

For each current market skill:
1. **evidence_backed** — the skill is both student-reported or market-relevant and explicitly mapped to supportable PlaceAI evidence.
2. **reported_only** — the student reports the skill but PlaceAI does not currently have mapped supportable evidence.
3. **not_reported** — the skill is not in the student's current-skill input and has no supportable evidence.

Planning rule:
- evidence-backed → deepen/apply/transfer, but never call broad mastery;
- reported-only → validate with a project/assessment before treating it as proven;
- not-reported → learn/build/verify.

## Primary research path

Live market-research prompt receives:
- student profile,
- student input,
- bounded evidence snapshot,
- public PlaceAI market context.

Prompt must explicitly distinguish self-report from supportable evidence and forbid using evidence as proof of broad mastery or employability.

## Public-market fallback

The deterministic fallback must apply the same distinction:
- reported-only market skills stay in the priority plan as **validate/strengthen** needs;
- unsupported/unreported skills stay **learn/build** needs;
- evidence-backed market skills are lower-priority for foundational work and should be used for deepen/apply steps.

The fallback must still be based on fresh public job-feed evidence and cited sources.

## Persistence

Persist the safe server-owned snapshot inside the saved roadmap payload under an internal evidence key. Serialization returns it separately as `evidence_snapshot` and keeps the existing public roadmap structure stable.

Old saved roadmaps without a snapshot remain readable.

## UI

Add one compact saved-roadmap section:
**Your PlaceAI evidence starting point**

Show:
- student-reported current skills,
- evidence-backed tags/records,
- distinction between reported-only and evidence-backed,
- explicit note: no score, not broad mastery, simulation is not employment.

Do not display a percentage.

## Acceptance tests

1. Student `current_skills` is persisted unchanged.
2. Snapshot is server-owned and cannot be supplied by the client model.
3. Valid Python assessment produces bounded Python evidence.
4. Simulation contributes only explicit scenario-linked tags.
5. Builder contribution is labelled student-recorded.
6. Self-report/practice/degraded history does not enter supportable snapshot.
7. Cross-student evidence is excluded.
8. No IDs/digests/raw code/hidden evaluator data leave the service.
9. Primary research prompt distinguishes self-reported vs evidence-backed.
10. Primary provider cannot overwrite the server-owned snapshot.
11. Public fallback distinguishes evidence-backed, reported-only and not-reported market skills.
12. Public fallback still requires current public sources.
13. Saved roadmap preserves generation-time snapshot even if evidence changes later.
14. Old roadmap without snapshot serializes safely.
15. UI shows no score/percentage/employability badge.
16. Existing roadmap market evidence/source section remains intact.
17. App/public roadmap JS remains mirrored.
18. Study Tracker's existing “Track this roadmap” integration remains unchanged.
19. Private roadmap responses remain non-cacheable/noindex.
20. Full CI/security/release/capacity gates pass.
21. Production remains unchanged.

## Definition of success

Career Roadmap can say, in effect, “you report Python, and PlaceAI has narrow evidence for these Python concepts” or “you report SQL, but PlaceAI has no supportable SQL evidence yet,” while still grounding market priorities in current external sources and never producing a skill score.
