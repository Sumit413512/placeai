# PlaceAI Career Roadmap — evidence-aware starting point

**Designed:** 2026-12-05  
**Status:** implementation starting  
**Parent baseline:** verified Resume/ATS evidence-alignment documentation head `3515f8ab5c5d19f0953977fed634652f32a928b8`

## Purpose

Connect the Career Roadmap to the private Skill Passport evidence layer without silently rewriting student input or creating a mastery/employability score.

The student’s `current_skills` remain self-reported inputs. PlaceAI evidence appears as a separate server-owned snapshot that may help roadmap generation avoid treating unsupported profile claims as proven capability.

## Hard boundaries

- Never delete or rewrite student-entered `current_skills`.
- Never convert absence of PlaceAI evidence into a claim that the student lacks a skill.
- Never create mastery, employability, readiness or hiring scores from Passport evidence.
- Independent assessment means one specific versioned PlaceAI assessment, not broad mastery.
- Practice remains assisted practice.
- Simulation remains simulation, not employment.
- Builder contribution remains student-recorded, not independent verification.
- Market-demand claims remain grounded only in current cited public-market research.
- Skill Passport evidence must not replace, fabricate or count as market evidence.
- No source IDs, digests, raw code, hidden evaluator details or document contents may enter roadmap context.

## Server-owned evidence snapshot

Add a bounded snapshot derived from currently supportable Skill Passport records:

- independently assessed,
- simulated workplace,
- observed practice,
- Builder project contribution.

Exclude:
- self-reported profile evidence from this snapshot,
- unavailable historical records,
- assessment provenance mismatches,
- unsupported mappings.

Each item may contain only:
- evidence class,
- title,
- explicit verification label,
- explicit limitation,
- deterministic skill tags derived from the supported concept mapping.

The snapshot may also expose:
- per-class counts,
- unique supportable skill tags,
- a clear note that tags indicate related PlaceAI evidence, not broad competency.

## Generation behavior

The AI/current-market roadmap generator receives:

1. student profile,
2. explicit student inputs including unchanged `current_skills`,
3. server-owned Skill Passport evidence snapshot,
4. separate current-market research evidence.

Prompt rules:
- treat `current_skills` as student claims,
- treat Passport evidence only according to its evidence class/limitation,
- never infer mastery from evidence tags,
- do not remove a student skill simply because PlaceAI has no evidence for it,
- prefer validation/reinforcement actions where a self-reported skill lacks supportable PlaceAI evidence,
- never cite Passport evidence as proof of market demand.

The deterministic public-market fallback also keeps `current_skills` as student input. It may use the snapshot only to label starting-point evidence; it must not reinterpret market demand.

## Saved response contract

Saved roadmap response receives a separate top-level `evidence_snapshot` block:
- version,
- supportable_record_count,
- counts by evidence class,
- skill_tags,
- items,
- limitations/note.

The AI-generated `roadmap` object and current-market `sources` remain separate.

## UI

Add a compact section near the detailed roadmap:

**Your starting evidence**

Show:
- student-entered current skills,
- supportable PlaceAI evidence records,
- evidence class labels,
- explicit limitations.

Copy must state:
- self-reported skills remain student input,
- PlaceAI evidence does not create a mastery or employability score,
- lack of PlaceAI evidence does not mean the student lacks the skill.

No percentage, readiness badge or ranking.

## Acceptance tests

1. `current_skills` survive generation and serialization unchanged.
2. Independent assessment appears only when its current provenance is supportable.
3. Degraded assessment history is excluded.
4. Observed practice is labelled assisted practice.
5. Simulation is labelled simulation/not employment.
6. Builder contribution is labelled student-recorded.
7. Self-reported profile skills are not duplicated into the server evidence snapshot.
8. Snapshot excludes source IDs, digests, raw code and hidden evaluator data.
9. Snapshot uses only deterministic supported tags.
10. AI prompt explicitly distinguishes self-reported skills from PlaceAI evidence.
11. AI prompt forbids mastery/readiness inference and market-demand inference from Passport evidence.
12. Public-market fallback still uses live market data independently.
13. Saved roadmap response exposes `evidence_snapshot` separately from `roadmap` and `sources`.
14. Latest/history owner isolation remains unchanged.
15. UI shows current skills and evidence separately.
16. UI explicitly says lack of PlaceAI evidence does not prove lack of skill.
17. Existing roadmap sources/citations and print flow remain intact.
18. App/public roadmap assets remain mirrored.
19. Full CI/security/release/capacity gates pass.
20. Production remains unchanged.

## Non-goals

- full competency graph,
- employability scoring,
- automatic Skill Passport credential issuance,
- public evidence sharing,
- automatic job matching,
- rewriting student skills,
- using Passport records as market research,
- changing roadmap purchase/access rules.

## Definition of success

A student can see the difference between “I say I know this” and “PlaceAI currently has related evidence for this,” while the roadmap still respects the student’s input and current cited market research.
