# PlaceAI Mock Interview — evidence-grounded defence slice

**Designed:** 2026-12-05  
**Status:** implementation starting  
**Parent baseline:** verified private Skill Passport review head `91dd604ed6e48049120b565244983796c30ec80a`

## Purpose

Connect the existing production-style Mock Interview system to currently supportable PlaceAI evidence without turning prior evidence into interview score credit.

The candidate must still answer the question. Prior PlaceAI evidence only determines **what the interviewer challenges or asks the student to defend**.

## Slice boundary

For the standardized 50-item assessment:
- preserve the exact 50-item blueprint,
- preserve 4 Resume & Project Defence items,
- replace exactly one existing resume-defence item with one server-owned evidence-grounded defence question when supportable evidence exists,
- do not add a 51st item,
- do not alter section weighting or scoring,
- do not inject a question when only degraded/unavailable historical provenance exists.

Practice rounds remain unchanged in this first slice.

## Supportable evidence context

Use the private Skill Passport source-of-truth logic, but expose only a bounded interview-safe context.

Eligible evidence:
1. current independently assessed evidence,
2. current simulated workplace evidence,
3. current Builder project-contribution evidence.

Not eligible in this first slice:
- self-reported profile claims,
- assisted practice alone,
- unavailable historical records,
- provenance-mismatched assessment history.

Never send raw source code, submission digests, internal IDs, hidden evaluator rules or document contents into the interview question prompt.

## Safe evidence examples

Independent assessment:
- concept title,
- assessment version,
- evidence class,
- explicit limitation that this is one specific assessment, not broad mastery.

Simulated workplace:
- simulated role,
- ticket,
- scenario version,
- explicit simulated/not-employment label.

Builder contribution:
- task title,
- private project title,
- optional concept title,
- explicit student-recorded/not-independently-verified label.

## Question behavior

### Independent assessment
Ask the candidate to explain the concept with a **fresh example** and how they would validate it for the selected role. Do not imply knowledge of the candidate's prior answer or implementation.

### Simulated workplace
Ask the candidate to defend the reasoning process from reproduction → fix → review using the known simulated ticket. Keep the word **simulated** in the question.

### Builder contribution
Ask the candidate to explain their actual contribution and distinguish what is student-recorded from what is independently evidenced.

## AI context

AI generation may receive the same bounded safe evidence context so it can avoid contradicting known PlaceAI records.

Prompt rule:
- evidence is context for questioning only,
- it is not broad mastery,
- simulation is not employment,
- Builder completion is not independent verification,
- never infer achievements beyond the supplied fields,
- never award points because an evidence record exists.

The deterministic server-owned defence question remains authoritative even if the AI provider is unavailable.

## API response

The start response may include a bounded, non-sensitive summary:
- whether evidence-aware questioning was used,
- number of safe evidence records considered,
- evidence classes used.

Do not expose:
- source IDs,
- digests,
- hidden evaluator data,
- private document content,
- other students' evidence.

## UI

In the secure preflight screen, add one compact PlaceAI-style notice only when evidence-aware questioning is active:

**Evidence-aware questioning**  
PlaceAI will ask you to defend one of your supportable private evidence records. The record does not add points to your assessment; your answer is evaluated normally.

Keep the existing Mock Interview layout and brand. Do not redesign the assessment.

## Security / privacy

- owner/student context only,
- no cross-user evidence lookup,
- no public Skill Passport endpoint,
- no evidence record sent to the browser beyond bounded safe summary,
- no degraded historical provenance used,
- no evidence-based score bonus,
- no score/ranking generated from Skill Passport.

## Acceptance tests

1. Supportable independent assessment produces one safe context item.
2. Supportable simulated workplace produces one safe context item labelled simulated.
3. Builder contribution is labelled student-recorded, not independently verified.
4. Degraded historical assessment/practice/simulation records are excluded.
5. Raw digests/source IDs/code are absent from interview evidence context.
6. Full assessment remains exactly 50 questions.
7. Resume section remains exactly 4 questions.
8. Exactly one resume question is evidence-grounded when eligible evidence exists.
9. Evidence question remains deterministic if AI generation fails.
10. No evidence-grounded question is injected when no eligible supportable evidence exists.
11. Evidence records do not modify the scoring/weighting contract.
12. User A evidence never appears in user B interview.
13. Client start response exposes only bounded safe metadata.
14. Preflight notice appears only when evidence-aware questioning is active.
15. Existing Mock Interview browser/system/proctoring flow remains intact.
16. Full PlaceAI CI/security/release/capacity gates pass.
17. Production remains unchanged.

## Non-goals

- changing ATS/resume score,
- changing interview score weights,
- public Skill Passport sharing,
- employer validation,
- AI-based employability ranking,
- multiple evidence-grounded interview questions,
- live Tavus integration changes,
- new proctoring logic,
- broad mock-interview redesign.

## Definition of success

A student with supportable PlaceAI evidence receives one clearly grounded defence question in the existing standardized assessment, and the UI explains that evidence chooses the question but never grants score credit.
