# PlaceAI master requirements

**Version:** 2026-12-05  
**Status:** canonical product directive  
**Applies to:** product, architecture, UX, AI, data, security, testing and release work

## Product mission
PlaceAI is to evolve from a campus placement operating system into a connected **education → practice → professional experience → verified competency → opportunity → employment or entrepreneurship** platform for Indian students and institutions, using globally competitive interaction patterns without copying proprietary products.

The platform must not become a generic LMS, course catalogue, chatbot collection, static dashboard or prompt-to-output wrapper.

## Requirement status vocabulary
- Not started
- Researching
- Designed
- In development
- Implemented
- Testing
- Failed verification
- Verified
- Deployed
- Production verified
- Blocked

### RQ-GOV — execution and truthfulness
- **RQ-GOV-001:** Complex requirements must not be silently replaced with simpler approximations.
- **RQ-GOV-002:** No feature may be called complete solely because its frontend exists.
- **RQ-GOV-003:** No invented statistics, recommendations, employers, opportunities, credentials, partnerships, mastery or outcomes.
- **RQ-GOV-004:** Every production feature must have a user problem, meaningful interaction, actual processing, persistence where applicable, measurable value and verification.
- **RQ-GOV-005:** Every requirement must map to evidence and tests.
- **RQ-GOV-006:** Existing approved functionality must not regress while new work is introduced.
- **RQ-GOV-007:** Production claims must identify the exact deployed commit and post-deployment verification.
- **RQ-GOV-008:** Work must proceed in small independently reviewable vertical slices.

### RQ-ID — PlaceAI identity and journey
- **RQ-ID-001:** Student experience is continuous, not a collection of disconnected tools.
- **RQ-ID-002:** The system progressively understands demonstrated knowledge, gaps, competencies, goals, project evidence and next useful activity.
- **RQ-ID-003:** Student homepage answers: what to learn, what is in progress, where the student is struggling, what can be unlocked next and how progress is evidenced.
- **RQ-ID-004:** Recommended top-level student information architecture is Home, Learn, Labs, Career, Opportunities and My Workspace, subject to usability validation.
- **RQ-ID-005:** PlaceAI must remain useful across the college journey, not only during final-year placements.

### RQ-UX — interaction and design
- **RQ-UX-001:** Use the official PlaceAI logo and logo-derived blue/navy/white visual system.
- **RQ-UX-002:** Use progressive disclosure; beginners see the next useful action before advanced controls.
- **RQ-UX-003:** Major activities use an appropriate subset of Observe, Interact, Predict, Experiment, Build, Test, Reflect, Verify and Apply.
- **RQ-UX-004:** Educational animations must be driven by real execution state or explicitly documented deterministic simulation state.
- **RQ-UX-005:** Avoid oversized dialogs, unnecessary cards, long explanatory copy, duplicate navigation, decorative animation and generic AI-generated dashboard aesthetics.
- **RQ-UX-006:** Meaningful activities should normally be reachable in two or three interactions.
- **RQ-UX-007:** Responsive and keyboard-accessible interaction is mandatory.
- **RQ-UX-008:** Advanced engineering workspaces may target desktop/laptop while learning, planning, progress and review remain mobile accessible.

### RQ-ARCH — platform architecture
- **RQ-ARCH-001:** Preserve the current stack when suitable; prefer modular monolith/domain separation before unnecessary microservices.
- **RQ-ARCH-002:** Separate domains for identity, institutions, profiles, competency, learning, assessment, code execution, simulations, projects, career, evidence, credentials, opportunities, entrepreneurship, notifications, billing, analytics, administration and AI orchestration as implementation grows.
- **RQ-ARCH-003:** Reusable engines must power multiple features instead of duplicating feature-specific logic.
- **RQ-ARCH-004:** Long-running or unsafe execution must not depend on request-bound frontend hosting.
- **RQ-ARCH-005:** Durable background processing must use retries, timeouts, idempotency, failure visibility and recovery where required.

### RQ-LEARN — learning intelligence
- **RQ-LEARN-001:** Diagnostics and practice evidence inform concept state.
- **RQ-LEARN-002:** Prerequisites are explicit and versioned.
- **RQ-LEARN-003:** Mastery claims require documented assessment evidence; arbitrary AI confidence is prohibited.
- **RQ-LEARN-004:** Adaptive difficulty, misconception handling, spaced practice and retention are target capabilities.
- **RQ-LEARN-005:** Time spent or content opened is not mastery evidence.

### RQ-COMP — competency graph and evidence
- **RQ-COMP-001:** Concepts, skills, career roles, assessments, projects, responsibilities and evidence are related through a maintainable canonical taxonomy.
- **RQ-COMP-002:** Skill state distinguishes self-reported, guided practice, independently assessed, human-verified and employer-validated evidence.
- **RQ-COMP-003:** Evidence stores provenance, assessment/rubric version and verification state.
- **RQ-COMP-004:** Repeated identical attempts must not inflate competency evidence.
- **RQ-COMP-005:** Simulated experience must never be represented as real employment.

### RQ-CODE — Adaptive Coding Lab
- **RQ-CODE-001:** PlaceAI Learn remains separate from interactive Coding Lab.
- **RQ-CODE-002:** Supported code actually executes through a safe bounded or isolated execution mechanism.
- **RQ-CODE-003:** Edited code must drive the visualisation; fixed decorative animation is insufficient.
- **RQ-CODE-004:** Learning flow includes prediction, execution, trace inspection, debugging, independent challenge and application.
- **RQ-CODE-005:** Tutor guidance uses graduated hints and does not immediately disclose complete solutions.
- **RQ-CODE-006:** Guided, experimental, independent, AI-assisted professional and formal-assessment modes are distinct.
- **RQ-CODE-007:** Infinite/expensive execution is bounded and terminated safely.
- **RQ-CODE-008:** Progress persists durably before production learning claims are made.
- **RQ-CODE-009:** One student's workspace/evidence is inaccessible to another student.
- **RQ-CODE-010:** Cost/resource use is bounded and observable.

### RQ-SIM — Virtual Company
- **RQ-SIM-001:** Virtual Company is stateful professional simulation, not a role-play chatbot.
- **RQ-SIM-002:** First validated department is software engineering.
- **RQ-SIM-003:** Simulation supports onboarding, architecture, codebase, issues, sprint work, tests, review, quality, deployment simulation, incidents and communication.
- **RQ-SIM-004:** State transitions are deterministic/validated where possible; generative AI cannot arbitrarily alter authoritative state.
- **RQ-SIM-005:** Deliverables receive objective evaluation when objective rules exist.
- **RQ-SIM-006:** Sessions are recoverable and produce correctly labelled evidence.

### RQ-PASS — Skill Passport
- **RQ-PASS-001:** Each verified skill claim links to traceable supporting evidence.
- **RQ-PASS-002:** Students cannot directly edit verified results.
- **RQ-PASS-003:** Credentials support unique IDs, public verification, status/revocation and privacy-controlled sharing.
- **RQ-PASS-004:** Government/accreditation claims require formal evidence.
- **RQ-PASS-005:** Simulated, independently assessed, human-verified and real employer evidence remain visibly distinct.

### RQ-EARN — Earn & Learn
- **RQ-EARN-001:** Only verified real businesses/opportunities may be presented as real.
- **RQ-EARN-002:** Workflow includes employer verification, scope, deliverables, compensation, eligibility, selection, milestones, submission, acceptance, feedback and evidence.
- **RQ-EARN-003:** Payment custody/escrow requires appropriate provider and legal arrangements.
- **RQ-EARN-004:** Include student protection, dispute, IP and fair-compensation policies before production marketplace expansion.

### RQ-BUILD — Builder Lab
- **RQ-BUILD-001:** Builder Lab teaches discovery, research, validation, planning, design, building, testing, deployment, launch and growth; it is not prompt-to-site generation.
- **RQ-BUILD-002:** Founder workspace maintains persistent evidence and evolving assumptions.
- **RQ-BUILD-003:** Product workspace covers requirements, architecture, data/API planning, tasks, code, tests, deployment, security and documentation.
- **RQ-BUILD-004:** AI mentor should increase student understanding and verification ability, not dependence on generated code.
- **RQ-BUILD-005:** External mentors, incubators, programmes, funding or credits are labelled as public resources unless a real PlaceAI partnership exists.

### RQ-ASSESS — AI-independent competency verification
- **RQ-ASSESS-001:** Independent and AI-assisted competence are measured separately.
- **RQ-ASSESS-002:** Technical defence measures explanation, trade-offs, limitations, security and alternatives.
- **RQ-ASSESS-003:** Modification and unfamiliar-code debugging challenges test transfer.
- **RQ-ASSESS-004:** Do not use unreliable AI-content detection as proof of misconduct.
- **RQ-ASSESS-005:** Consequential assessment supports appropriate human review and appeal.

### RQ-CAREER — Career Discovery Lab
- **RQ-CAREER-001:** Career exploration uses actual tasks and decisions, not only career descriptions.
- **RQ-CAREER-002:** Initial targets include engineering, AI/data, cloud/DevOps, cybersecurity, product, design and sales/business development.
- **RQ-CAREER-003:** Recommendations may use observed interest/performance but must preserve student choice.

### RQ-CAMPUS — Campus Intelligence
- **RQ-CAMPUS-001:** Institution roles include faculty, TPO/placement, department and authorised mentor views as appropriate.
- **RQ-CAMPUS-002:** Every institutional metric has a documented source, calculation and interpretation.
- **RQ-CAMPUS-003:** Institution-level data isolation is server-enforced.
- **RQ-CAMPUS-004:** Support cohort, assignment, assessment, progress, role-readiness, project and entrepreneurship workflows over time.
- **RQ-CAMPUS-005:** Predicted placement outcomes must not be represented as guaranteed.

### RQ-COLLAB — Cross-college collaboration
- **RQ-COLLAB-001:** Collaboration revolves around meaningful projects/challenges, not an empty social feed.
- **RQ-COLLAB-002:** Support team roles, invitations, milestones, contribution evidence, reviews, communication, reporting/blocking and privacy.
- **RQ-COLLAB-003:** Cross-college access must respect tenant and project permissions.

### RQ-LABS — Virtual engineering laboratories
- **RQ-LABS-001:** Provide actual or accurately documented simulated systems.
- **RQ-LABS-002:** System-design outcomes use documented assumptions rather than invented latency/cost/scalability numbers.
- **RQ-LABS-003:** Database labs allow controlled query-plan/index experiments.
- **RQ-LABS-004:** DevOps labs use restricted environments.
- **RQ-LABS-005:** Security labs are isolated and defensive with no unauthorised external targets.

### RQ-EXIST — existing feature integration
- **RQ-EXIST-001:** Mock interviews use target-role/profile/evidence context, structured criteria and meaningful follow-ups.
- **RQ-EXIST-002:** Resume/ATS recommendations do not fabricate achievements or guarantee universal ATS scores.
- **RQ-EXIST-003:** Study Tracker connects planning to learning, projects, gaps, assessments, interviews and career goals while preserving its approved simple calendar/date-dialog UX.
- **RQ-EXIST-004:** Existing homepage, login/authentication, account, Profile, Privacy Centre, Help Centre, Profile Approval, notification design, Campus Opportunities and certificate/verification behaviour must be regression protected.

### RQ-INDIA — Indian-market optimisation
- **RQ-INDIA-001:** Support lower-power devices, variable connectivity, limited budgets, varied English proficiency and different institutional resources.
- **RQ-INDIA-002:** Provide recoverable sessions and low-bandwidth/responsive paths.
- **RQ-INDIA-003:** Preserve industry-standard English terminology while allowing useful bilingual explanations.
- **RQ-INDIA-004:** No unsupported government, AICTE, UGC, recognised-certificate, academic-credit or placement-guarantee claims.

### RQ-DATA — database and persistence
- **RQ-DATA-001:** Critical entities use foreign keys, uniqueness, indexes, transactions, pagination and migration versioning as appropriate.
- **RQ-DATA-002:** Mutating requests that may be repeated should be idempotent where practical.
- **RQ-DATA-003:** Critical business rules are enforced server-side.
- **RQ-DATA-004:** Retention and deletion policies are defined for learner evidence and uploaded content.
- **RQ-DATA-005:** Production learning evidence must use durable storage; ephemeral preview SQLite is not production evidence.

### RQ-SEC — security and privacy
- **RQ-SEC-001:** Server-side authentication/authorization and role/tenant isolation are mandatory.
- **RQ-SEC-002:** Validate inputs, uploads and outputs; maintain secure sessions, rate limits, secrets, audit logging and least privilege.
- **RQ-SEC-003:** Threat-model prompt injection, unsafe tool use, sensitive-data exposure, malicious files, untrusted code and resource exhaustion.
- **RQ-SEC-004:** Student execution environments must not receive unrestricted infrastructure access.
- **RQ-SEC-005:** Apply data minimisation, consent, deletion and retention controls.

### RQ-AI — AI orchestration
- **RQ-AI-001:** Centralise model routing, structured-output validation, prompt versioning, context, tool permissions, budgets, fallback, evaluation and privacy controls.
- **RQ-AI-002:** Do not delegate deterministic calculations, permissions, database integrity, payment decisions or objective assessment rules to generative AI.
- **RQ-AI-003:** AI failure must fail clearly, not invent synthetic success.
- **RQ-AI-004:** Track AI latency and cost separately from normal application operations.

### RQ-QA — testing and verification
- **RQ-QA-001:** Unit, integration, API, database, end-to-end, permission, regression, security, accessibility, responsive, performance, AI-evaluation, educational-correctness and production-smoke testing are used as applicable.
- **RQ-QA-002:** Required personas include novice/advanced students, limited-English, mobile/weak-network, faculty, placement, admin, mentor, employer, founder and unauthorised users.
- **RQ-QA-003:** Required failure tests include AI outage/invalid output, execution failure/infinite loop, refresh/network interruption/session expiry, DB failure, invalid upload, duplicate mutation, cross-tenant access, incomplete submission, malicious input and deployment regression.
- **RQ-QA-004:** Quality scorecard is 20 user value + 20 functional completeness + 15 educational effectiveness + 15 maintainability + 10 security/privacy + 10 UX/accessibility + 10 reliability/performance.
- **RQ-QA-005:** Target >=90/100 does not override a critical security, privacy, functionality or integrity failure.
- **RQ-QA-006:** Independent verification must actively look for reasons a feature is not complete.

### RQ-REL — release and deployment
- **RQ-REL-001:** Record baseline before changes.
- **RQ-REL-002:** Major work stays on recoverable branches with preview verification.
- **RQ-REL-003:** Exact-commit automated gates and realistic journeys must pass before production consideration.
- **RQ-REL-004:** Production release requires rollback strategy and post-deploy smoke checks.
- **RQ-REL-005:** Production must not be described as updated when only preview/source changed.
- **RQ-REL-006:** No destructive migration, data overwrite, secret exposure, new cost or external commitment without appropriate authority.

## Phased delivery
- **Phase 0:** audit, baseline, requirements, test and security controls.
- **Phase 1:** shared assessment/competency/evidence/AI/execution/design foundations.
- **Phase 2:** one deep flagship journey connecting Adaptive Coding Lab → Virtual Company → independent assessment → Skill Passport → institutional evidence.
- **Phase 3:** integrate existing mock interview, resume/ATS, Study Tracker, opportunities, certificates and profiles.
- **Phase 4:** Builder Lab, Career Discovery and advanced labs.
- **Phase 5:** controlled institutional pilot with measured before/after outcomes.
- **Phase 6:** verified employers, real projects, micro-internships, mentors and cross-college teams.
- **Phase 7:** expand only from verified demand, outcomes and sustainable operations.

## Current delivery rule
Depth is preferred to breadth. The next implementation slice must improve the existing verified Coding Lab/Builder Lab path without claiming capabilities that are still absent.

### RQ-ROLEFIT — Employer RoleFit Intelligence
- **RQ-ROLEFIT-001:** RoleFit separates deterministic eligibility from capability ranking.
- **RQ-ROLEFIT-002:** Recruiter scoring is allowed only for candidates already authorized by job/application/campus-drive privacy boundaries.
- **RQ-ROLEFIT-003:** Every role scoring run uses an immutable recruiter-confirmed role blueprint revision.
- **RQ-ROLEFIT-004:** The final rank is deterministic/versioned and must not be directly generated by an LLM.
- **RQ-ROLEFIT-005:** Every displayed score is decomposable to role criteria, weights, evidence class and explicit limitations.
- **RQ-ROLEFIT-006:** Self-reported, assisted practice, independent assessment, simulation and student-recorded project evidence remain distinct.
- **RQ-ROLEFIT-007:** Missing PlaceAI evidence must not be represented as proof that the student lacks a skill.
- **RQ-ROLEFIT-008:** Protected/sensitive attributes are excluded from ranking inputs.
- **RQ-ROLEFIT-009:** Historical role revisions and match runs are immutable and reproducible under their recorded scoring-policy version.
- **RQ-ROLEFIT-010:** Real-world accuracy claims require versioned pilot evaluation with Precision@K, Recall@K/NDCG, false-negative analysis and hiring-funnel outcomes.
- **RQ-ROLEFIT-011:** Semantic skill expansion or learning-to-rank may be introduced only after an evaluated competency ontology and holdout dataset exist.
- **RQ-ROLEFIT-012:** Recruiters retain final hiring authority and can inspect/override recommendations; RoleFit is decision support, not autonomous hiring.
