# PlaceAI RoleFit Intelligence architecture

**Designed:** 2026-12-07  
**Initial implementation branch:** `feat/rolefit-intelligence-foundation-20261207`  
**Product boundary:** explainable candidate-role decision support; the recruiter remains the hiring decision-maker.

## Problem
Companies and placement teams can have hundreds or thousands of potentially eligible students for a role. Resume-only filtering is slow, inconsistent and weakly connected to demonstrated capability. PlaceAI already holds several evidence classes—self-reported profile skills, server-observed practice, versioned independent assessments, simulated workplace evidence and Builder contribution evidence—plus campus eligibility rules. RoleFit turns those existing, permissioned signals into a role-specific, auditable shortlist.

## Non-negotiable truthfulness
- Do not promise 100% prediction accuracy or guaranteed hiring success.
- PlaceAI may guarantee **score traceability**: every criterion score is tied to an explicit role criterion and evidence source class.
- LLM output may help draft a role blueprint later, but an LLM must never directly produce the final candidate rank.
- A recruiter must confirm the role blueprint before scoring.
- Protected/sensitive traits are not ranking features.
- Missing PlaceAI evidence is not proof that a student lacks a skill.
- Self-reported evidence is lower-confidence evidence, not verified competence.
- Simulated evidence is not employment history.

## Authorization and candidate scope
### Campus role
RoleFit may score an institution's students only when all are true:
1. recruiter owns the job,
2. job is a campus job targeted to that institution,
3. job is approved and active,
4. an open, non-expired placement drive exists for the job,
5. student belongs to the institution,
6. student is institution-verified,
7. student has placement opt-in enabled.

The institution's existing deterministic drive eligibility engine runs before RoleFit ranking. Ineligible students remain visible only as excluded counts/reasons in authorized administrative contexts; they are not ranked as qualified candidates.

### Public role
RoleFit may score only students who applied to that recruiter-owned job and remain placement-opted-in. It does not expand recruiter access to the global student population.

## Role blueprint
Every scoring run uses an immutable role revision:
- job identity,
- role revision/version,
- recruiter-confirmed criteria,
- criterion canonical key,
- human-readable label,
- importance: required or preferred,
- integer weight,
- scoring policy version,
- creation timestamp,
- canonical criteria digest.

Changing criteria creates a new revision; historical runs never silently change.

## Skill normalization v1
Version 1 deliberately uses a conservative canonical alias map rather than semantic inference. Examples:
- js / javascript -> javascript
- node / node.js -> nodejs
- postgres / postgresql -> postgresql
- react.js -> react
- rest api / restful api -> rest
- amazon web services -> aws

No adjacent-skill inference (for example Django => FastAPI) is allowed in v1. Semantic/embedding retrieval can be added only after an evaluated ontology exists.

## Evidence policy v1
The coefficients below are **policy priors**, not measured predictive accuracy. They exist only to distinguish evidence strength and are versioned for later calibration.

| Evidence class | Policy coefficient |
|---|---:|
| independently_assessed | 1.00 |
| simulated_workplace | 0.90 |
| practice_observed | 0.65 |
| project_contribution | 0.55 |
| self_reported | 0.30 |
| no evidence | 0.00 |

For each role criterion, RoleFit chooses the strongest supportable matching evidence class. Unavailable/degraded historical evidence is excluded.

## Scoring v1
For criterion i with recruiter-confirmed weight w_i:
- `matched_i` = 1 when at least one canonical evidence tag matches, otherwise 0.
- `strength_i` = strongest versioned evidence coefficient for that criterion.
- `coverage_score = 100 * Σ(w_i * matched_i) / Σ(w_i)`.
- `evidence_adjusted_score = 100 * Σ(w_i * strength_i) / Σ(w_i)`.
- `required_coverage = 100 * Σ(required w_i * matched_i) / Σ(required w_i)`.
- `evidence_confidence = 100 * Σ(w_i * strength_i) / Σ(w_i * matched_i)` over matched criteria, or 0 when no criteria match.
- `rolefit_score = coverage_score * (0.60 + 0.40 * evidence_confidence/100)`.

The 60/40 confidence adjustment is a **versioned v1 policy choice**, not a scientific claim. Real-world pilot outcomes will determine whether it should change.

Ranking order is deterministic:
1. eligible candidates before ineligible candidates,
2. all-required-criteria-met before candidates missing required criteria,
3. rolefit_score descending,
4. evidence_adjusted_score descending,
5. stable student id.

## Explainability
Each candidate result must expose:
- eligibility result and reasons,
- overall RoleFit score,
- requirement coverage,
- evidence-adjusted score,
- evidence-confidence score,
- required-criteria coverage,
- each criterion's matched/missing state,
- strongest evidence class,
- bounded supporting evidence titles,
- explicit limitations,
- scoring policy version.

The UI must never display only a black-box number.

## Persistence
Persist immutable:
- role blueprint revisions,
- match runs,
- per-candidate match summaries and criterion explanations,
- scoring policy version,
- role revision id,
- candidate/evidence snapshot digest,
- timestamp.

This enables reproducibility, later calibration and dispute/audit analysis.

## Real-world calibration plan
After technical implementation verification, run controlled pilots against recruiter decisions.

Primary offline/online metrics:
- Recall@K of recruiter-approved/interview-worthy candidates,
- Precision@K,
- NDCG@K,
- false-negative rate for required profiles,
- recruiter shortlist acceptance rate,
- interview conversion,
- offer conversion,
- time-to-shortlist.

Calibration procedure:
1. freeze a versioned pilot scoring policy,
2. collect recruiter decisions/outcomes without changing the policy mid-sample,
3. split calibration and holdout cohorts,
4. tune only non-protected role/evidence parameters,
5. evaluate on holdout,
6. publish a new scoring-policy version only when metrics improve without unacceptable subgroup disparity,
7. preserve all historical results under their original policy.

No model may use protected traits to improve ranking.

## Review correction: v2 evidence-support scoring (unreleased)

The v1 proposal above is historical, not the current implementation. v2 uses `100 × Σ(weight × strongest evidence coefficient) / Σ(weight)` as the RoleFit evidence-support index. Coverage and conditional evidence strength remain separate diagnostics, not hiring probabilities. A self-reported match contributes 30% of its criterion weight, not 72%; a narrow Python variables assessment does not support broad Python proficiency. Required evidence is independently assessed only and does not act as an automatic ranking gate. Initial criteria are restricted to a reviewed technical skill allowlist; arbitrary demographic/proxy criteria and unreviewed custom drive rules are not supported. Stored historical results are filtered against current candidate scope and opt-out on every read. The API is isolated-test-only, with hosted environments disabled until role-specific consent, revocation/retention, explicit pilot authorization, rate limits and end-to-end review are implemented. No real candidate data is authorized for this slice. The existing campus eligibility rules require a separate policy review before pilot activation.

## Future architecture after v1 validation
Only after evidence supports the need:
- normalized competency graph,
- pgvector semantic retrieval,
- learning-to-rank trained on consented, role-relevant hiring outcomes,
- calibrated role-family models,
- employer feedback labels,
- institution demand/supply analytics,
- assessment requests for insufficient evidence,
- fairness monitoring and model cards.

Do not introduce those components merely to appear sophisticated; measured pilot failure modes must justify them.
