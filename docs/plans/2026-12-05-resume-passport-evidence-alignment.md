# PlaceAI Resume/ATS — Skill Passport evidence alignment slice

**Designed:** 2026-12-05  
**Status:** implementation starting  
**Parent baseline:** verified Mock Interview evidence integration documentation head `37ce62a335143de998cfbad78de95e819e45d705`

## Purpose

Connect the existing Resume & ATS workflow to the private Skill Passport evidence layer without changing any ATS/document score.

The current resume score remains based only on visible resume text and the selected role checklist. PlaceAI evidence is shown separately so a student can see which resume claims have related supportable evidence and which remain document-only or unsupported.

## Hard boundaries

- Never add Passport evidence to `role_score`.
- Never add Passport evidence to revised-PDF score.
- Never auto-write a resume claim from evidence.
- Never call an assessed concept broad mastery.
- Simulation remains simulation, not employment.
- Builder contribution remains student-recorded, not independent verification.
- Self-reported profile skills and assisted practice do not count as strong resume evidence in this slice.
- No cross-student lookup.
- No public credential/QR behavior.

## Matching model

Use exact deterministic evidence tags only.

Current supported mapping:
- concept IDs beginning `python.` may support the tag `Python`,
- concept titles may support exact meaningful tokens such as variables/expressions,
- Virtual Company evidence inherits tags only from its explicit scenario-to-concept mapping,
- Builder contribution inherits tags only from its explicit linked concept.

Do not infer FastAPI, backend engineering, SQL, cloud, deployment, employment or other skills unless an explicit current evidence mapping supports them.

## Response contract

Extend `GET /students/resume/evidence` with a separate `passport_alignment` block:
- target role,
- selected requirements,
- evidence class summaries,
- per-requirement status,
- count of requirements with related supportable evidence,
- explicit note that this block does not affect ATS/document score.

Per-requirement statuses:
- `independent_or_simulated`
- `student_recorded_project`
- `no_supportable_placeai_evidence`

The first status is stronger than the second, but neither is a universal competency claim.

## UI

Under the ATS result, render one compact section:
**PlaceAI evidence alignment — does not change ATS score**

For each selected requirement:
- show document status from the existing review separately,
- show related PlaceAI evidence class if available,
- otherwise state no supportable PlaceAI evidence yet,
- provide a single action to open Skill Passport for stronger evidence paths.

No extra score, progress percent or employability badge.

## Acceptance tests

1. Existing role score is unchanged before/after Passport evidence exists.
2. Python independent assessment maps only to Python-related requirement labels.
3. Simulation inherits only explicitly mapped concept tags.
4. Builder contribution is labelled student-recorded.
5. SQL/FastAPI/cloud requirements receive no evidence unless explicitly mapped.
6. Degraded historical evidence is excluded.
7. Self-reported and practice-only records are excluded from strong alignment.
8. Cross-student evidence is excluded.
9. API exposes no source IDs, digests, raw code or hidden evaluator data.
10. UI states the alignment does not change ATS score.
11. Existing resume quote/scoring view remains intact.
12. Existing draft/PDF score remains document-only.
13. Browser resume workflow remains functional.
14. Full CI/security/release/capacity gates pass.
15. Production remains unchanged.

## Definition of success

Students can distinguish “my resume mentions this” from “PlaceAI also has related evidence for this” without either system pretending that evidence changes the ATS score or proves broad mastery.
