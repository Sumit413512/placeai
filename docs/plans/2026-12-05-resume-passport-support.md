# PlaceAI Resume/ATS — Skill Passport support slice

**Designed:** 2026-12-05  
**Status:** implementation starting  
**Parent functional head:** `e1b2b2acf370e921079557f1be5a8cc3c5eccf78` (Mock Interview evidence-defence slice; parent CI verification remains authoritative before this child slice can be considered releasable)

## Purpose

Connect the Resume & ATS workspace to the private Skill Passport without corrupting the existing evidence-based ATS methodology.

Passport evidence helps a student decide what truthful proof they can document or defend. It does **not** change the ATS/document score unless the resume PDF itself contains relevant documentary evidence.

## Hard scoring boundary

The existing Resume Evidence score remains derived from:
- the uploaded PDF,
- the student-selected target role/checklist,
- deterministic document checks and quoted PDF evidence.

The following must never add ATS points by themselves:
- Skill Passport assessment records,
- Virtual Company simulation records,
- Builder task records,
- profile claims,
- AI coaching,
- learning completion.

## Supportable Passport evidence

Show only currently supportable private evidence:
1. independently assessed PlaceAI evidence,
2. simulated workplace evidence,
3. Builder project contribution records.

Exclude:
- self-reported skills,
- assisted practice alone,
- degraded/unavailable historical provenance,
- provenance mismatches.

## UI

Add one compact section to Resume & ATS:

**Evidence you can substantiate**  
Private PlaceAI records you may use to decide what truthful evidence to document. These records do not change your ATS match until your resume PDF itself contains relevant evidence.

Each item shows:
- evidence class,
- bounded title,
- verification label,
- explicit limitation,
- safe documentation guidance.

Examples:
- assessment: list the specific assessment only if relevant; do not convert it into project/work experience,
- simulation: always label it simulated; never present it as employment,
- Builder: describe only the work actually completed; record remains student-owned/student-recorded unless independently verified.

Provide a route back to Skill Passport for full provenance. Do not add one-click auto-writing into the resume in this slice.

## API

Extend the private student Resume Evidence response with a bounded `passport_evidence` array.

Never return:
- source IDs,
- digests,
- hidden evaluator rules,
- raw code/workspace content,
- private documents,
- employer-only data.

## Acceptance tests

1. Resume endpoint returns only owner-private supportable evidence.
2. Degraded historical records are excluded.
3. Self-reported/practice-only records are excluded.
4. No IDs/digests/raw code are returned.
5. Existing ATS score is identical with or without Passport evidence.
6. Draft generation remains source-preserving and does not auto-insert Passport claims.
7. Re-running ATS after Passport evidence creation still scores only PDF content.
8. Other student evidence never appears.
9. UI copy states Passport evidence does not change ATS score.
10. Simulation copy explicitly says simulated/not employment.
11. Builder copy states student-recorded/not independently verified.
12. Mobile widths 768/390/320 have no horizontal overflow.
13. Existing Resume & ATS browser workflow remains green.
14. Parent Mock Interview evidence integration must be green before child verification is accepted.
15. Production remains unchanged.

## Non-goals

- changing role score,
- auto-editing resume from Passport records,
- public credentials,
- employer validation,
- AI ranking,
- rewriting resume without user confirmation,
- treating simulation as work experience,
- treating Builder tasks as verified competency.

## Definition of success

Resume & ATS becomes aware of the student's strongest private PlaceAI evidence while preserving the strict rule that **only the resume document itself can earn resume/ATS evidence credit**.
