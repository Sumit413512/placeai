# PlaceAI Skill Passport — private evidence foundation

**Designed:** 2026-12-05  
**Status:** implemented and preview-verified at functional SHA `65d0aaeef9c0225330e4ed281ec55dac914424d3`; not production-promoted  
**Parent reviewed baseline:** `9600f00912c5d35883e389c323adca4a389a10f3`

## Purpose

Build the first evidence-driven Skill Passport that helps a student understand what PlaceAI can actually support with records already produced by the platform.

This slice is deliberately private and non-credentialing. It must not:
- invent a mastery percentage,
- convert course completion into verified competence,
- convert resume mentions into verified skills,
- present simulated work as employment,
- expose evidence publicly,
- create QR credentials,
- claim government/employer recognition.

Public sharing, revocation and interoperable credentials are separate later slices after privacy and issuer controls exist.

## Evidence classes

The first passport must preserve source meaning instead of flattening everything into one score.

### 1. Self reported
Source: StudentProfile skills.
Meaning: the student says they know or are learning the skill.
Verification: none.
Display must say self-reported.

### 2. Practice observed
Source: unique server-checked successful Coding Lab challenge evidence.
Meaning: the student completed a bounded PlaceAI practice task.
Verification: server-observed practice only.
Display must not call this mastery or independent assessment.

### 3. Independently assessed
Source: passed, submitted CodingAssessmentAttempt records.
Meaning: the student passed a specific versioned PlaceAI assessment under the PlaceAI no-hints/reference-solution assessment interface.
Required provenance:
- concept ID,
- assessment ID,
- assessment version,
- evaluator version,
- submitted timestamp.
Display must retain the existing external-tool limitation and must not claim broad language mastery.

### 4. Simulated workplace application
Source: completed VirtualCompanySession records.
Meaning: the student completed a versioned PlaceAI simulated workplace scenario.
Required provenance:
- scenario ID/version,
- evaluator version from immutable scenario definition,
- ticket,
- completion timestamp,
- initial/final patch digests.
Display must explicitly say simulated workplace and not employment history.

### 5. Project contribution
Source: completed BuilderTask records inside student-owned BuilderProject records.
Meaning: a student marked a private PlaceAI project task complete.
Verification: contribution record only unless separately supported by assessment evidence.
Display must not promote a completed checkbox into skill mastery.

## Aggregation rules

- Evidence is derived from source records; do not duplicate the underlying source of truth.
- Collapse exact duplicate practice claims where the source evidence is duplicate/retried.
- Keep evidence classes separate.
- Do not calculate a universal score.
- Do not rank students.
- Do not infer employability.
- Do not infer personality or soft skills.
- Do not treat resume evidence as competency verification.
- Do not label self-reported skills verified.
- Newer evidence does not erase older provenance.
- If a source version cannot be resolved, fail narrowly and label it unavailable rather than fabricating context.

## First API

Create an owner-only route under `/skill-passport`.

Minimum endpoints:
- `GET /skill-passport/status`
- `GET /skill-passport`

The passport response should contain:
- student identity display fields already authorised for the owner,
- evidence class definitions,
- evidence items,
- source counts,
- limitations,
- generated timestamp/version.

No public identifier, QR code or share token in this slice.

## UI

Add **Skill Passport** to the student Career/My Workspace journey only when the preview feature is enabled.

The interface should answer:
- What can PlaceAI currently support with evidence?
- Which claims are only self-reported?
- Which concepts were independently assessed?
- Which simulated professional work was completed?
- Which project contributions are recorded?
- What should the student do next to strengthen evidence?

Use progressive disclosure:
- summary by evidence class,
- strongest evidence first,
- expandable provenance/details,
- clear “not a score” and “not employment” language.

Do not create a dashboard full of invented percentages or badges.

## Recommendation behavior

Recommendations must be deterministic and evidence-based:
- if self-reported skill lacks practice: recommend relevant supported practice only when a known concept mapping exists;
- if practice exists without independent assessment and an assessment exists: recommend independent verification;
- if independent evidence exists but no simulated application: recommend available matching simulation only when there is an explicit mapping;
- otherwise state that no stronger PlaceAI evidence path is currently available.

No AI-generated career ranking in this slice.

## Security/privacy

- student authentication required,
- owner-only response,
- recruiter/institution/platform roles denied by student dependency unless a later explicit consent model is designed,
- private/no-store/noindex response treatment,
- no cross-student lookup parameter,
- no public endpoint,
- no raw source code in passport output,
- no sensitive resume/document content.

## Testing

Required tests:
- unauthenticated denial,
- non-student denial,
- cross-user evidence isolation,
- self-reported skills remain self-reported,
- successful practice remains practice only,
- independent assessment carries exact provenance,
- simulated workplace evidence is not employment,
- Builder completion remains project contribution,
- duplicate practice evidence collapses,
- no numeric mastery/employability score appears,
- unresolved historical version fails safely,
- responsive browser view at 768/390/320,
- private/no-store/noindex headers,
- bootstrap/app-core mirroring remains intact,
- regression of Coding Lab, Virtual Company and Builder Lab.

## Non-goals

- public passport,
- QR verification,
- credential issuance/revocation,
- employer validation,
- mentor reviews,
- government recognition,
- Open Badges / Verifiable Credentials,
- ranking or hiring decisions,
- broad competency graph.

## Definition of success

A student can open one simple private page and see a truthful, provenance-backed distinction between what they claim, what they practised, what they independently passed, what they applied in simulation and what they contributed to a project—without PlaceAI overstating any of those records.


## Verification result — 2026-12-05
The private evidence foundation meets this slice's definition of success at functional SHA `65d0aaee...`.

Verified behavior:
- private student-only evidence page,
- no public sharing or QR,
- no universal score,
- supportable current evidence counts separated from total historical record counts,
- degraded historical lesson/assessment/simulation provenance remains visible but cannot inflate supportable counts or unlock stronger recommendations,
- deterministic evidence-path recommendations,
- responsive browser journey,
- exact preview/runtime/security verification,
- full PlaceAI CI/security/release/capacity gates passed.

Remaining work belongs to later slices and must not be implied as live.
