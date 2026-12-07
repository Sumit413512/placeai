# PlaceAI architecture

**Last verified:** 2026-12-06  
**Repository:** `Sumit413512/placeai`

## Verified current production topology
- Canonical public application: `https://www.placeai.in`.
- Primary deployment platform: Vercel.
- Application: FastAPI backend serving the complete web UI.
- Production database: Supabase PostgreSQL (documented in repository README).
- Vercel auto-promotion is intentionally controlled/frozen; source green status does not itself prove production promotion.
- Production at the start of this continuation: commit `d61baa79a4e3763e625aa79ce60182578facc1c3`.
- Labs production release is an early-access foundation. Later evidence, Virtual Company, Skill Passport, Career Roadmap and Builder discovery slices remain preview-only and must not be conflated with production.

## Verified preview architecture for current Builder slice / PR #366
- Branch: `feat/builder-discovery-validation-20261206`.
- Verified functional SHA: `72a61891e09688bc2c4f6765c3f7d952b76358f0`.
- Exact Vercel preview: `dpl_9kd2E7HKVu3UQqFuD2ptGYPTAP8f`.
- Preview uses Vercel and temporary SQLite storage by design; durable schema semantics are verified separately in isolated PostgreSQL CI.
- Labs remain authentication protected and private routes use no-store/noindex response policy.
- Builder discovery revisions are append-only and validation evidence is linked to the exact discovery revision/assumption tested.
- Preview SQLite is ephemeral and must not be represented as durable production founder/learning evidence.

## Existing application pattern
The repository is currently a FastAPI application with server-side routes, SQLAlchemy persistence, static JS/CSS UI, Alembic migrations and GitHub Actions release/security gates.

This is a valid modular-monolith base. Do not introduce distributed services solely to appear "enterprise".

## Target logical domains
As the platform grows, keep clear boundaries for:
1. Identity and access
2. Institutions and tenancy
3. Student profile
4. Learning content
5. Learning intelligence
6. Competency taxonomy/graph
7. Assessment and evaluation
8. Coding/runtime execution
9. Simulation/Virtual Company
10. Builder projects
11. Evidence and credentials
12. Career and opportunity matching
13. Employer/project marketplace
14. Notifications
15. Billing/usage
16. Analytics
17. Administration
18. AI orchestration

A domain boundary does not require a separate deployment.

## Reusable engines

### Learning Intelligence Engine — target
Inputs: diagnostics, attempts, prerequisite graph, recency and learner goals.  
Outputs: documented practice state, next activity and misconception/remediation guidance.

Current status: **partial foundation**. Coding Lab has prerequisite-aware deterministic practice states and recommendations. It does not yet constitute a complete mastery model, spaced-repetition engine or knowledge graph.

### Competency Graph Engine — target
Canonical relationship among concepts, skills, roles, projects, assessments, responsibilities and evidence.

Current status: **not yet a complete engine**. Existing Coding Lab concept IDs and evidence are a seed, not a global skill graph.

### Assessment Engine — target
Objective automated checks, rubric-based evaluation, independent challenges, technical defence, human review/reassessment.

Current status: **partial foundation**. Coding Lab deterministic challenge checks exist. Do not label them full competency certification.

### Interactive Simulation Engine — target
Versioned scenario definitions, state, valid actions, event triggers, consequences, objectives, checkpoints and recovery.

Current status: **partial foundation**. One stateful, versioned software-engineering simulation is preview-verified with persistent session/event state and explicit simulated-workplace evidence. Multi-role departments, team collaboration, repository integration and broader scenario authoring remain incomplete.

### Builder Product Evidence Engine — target
Persistent discovery assumptions, real-world validation records, product requirements, architecture decisions, tasks, source/test/deployment evidence, feedback and launch history.

Current status: **partial founder-workspace foundation**. Private projects/tasks plus append-only discovery revisions and revision-linked student-recorded validation evidence are preview-verified. Draft PR #367 additionally implements a validation-gated, revision-linked MVP product brief with new-evidence review and stale-assumption semantics; its functional head is GitHub-verified, but exact Vercel preview verification is blocked by the daily deployment quota. Requirements traceability, architecture/data/API decisions, repository workflows, deployment records, mentor/pilot verification, collaboration and launch/growth remain incomplete.

### Secure Execution Engine — target
Isolated execution jobs with language runtimes, input/output, traces, tests, resource limits, timeouts, persistent workspace and cleanup.

Current status: **bounded educational Python-subset interpreter only**. It does not execute arbitrary Python bytecode and is intentionally not a general-purpose code runner.

### Evidence and Credential Engine — target
Evidence provenance, assessment version, verification state, public credential verification and revocation.

Current status: **partial private evidence foundation** spanning assisted practice, one versioned independent assessment, one simulated-workplace scenario, student-recorded Builder contribution, private Skill Passport evidence, and evidence-aware Mock Interview/Resume/Roadmap integrations. This is not public credential verification, broad mastery, employer validation or government recognition.

### AI Orchestration Engine — target
Model routing, versioned prompts, structured validation, retrieval/context, tool permissions, cost/latency, fallbacks, evals and privacy.

Current status: provider-backed AI exists in the broader product, but the new global orchestration layer described by the master requirements is **not yet implemented**.


### RoleFit Intelligence Engine — target
Inputs: recruiter-confirmed role criteria, authorized candidate scope, deterministic campus eligibility, Skill Passport evidence classes and versioned scoring policy.  
Outputs: reproducible candidate ranking, required-criteria coverage, evidence-confidence, criterion-level explanations and explicit missing-evidence signals.

Current design: conservative exact/alias skill matching; no LLM ranking, no semantic adjacent-skill inference, no protected-attribute features. Role revisions and match runs are immutable. Real-world employer feedback is required before any predictive-accuracy claim or learned ranking model.

See `docs/ROLEFIT_INTELLIGENCE_ARCHITECTURE.md`.

### Institutional Intelligence Engine — target
Tenant-safe aggregated evidence with documented formulas.

Current status: broader institutional platform exists, but global learning/competency intelligence described in the master requirements is **not yet complete**.

## Data principles
- Server-side authorization is the authority.
- Multi-tenant boundaries must not depend on hidden UI.
- Production evidence requires durable PostgreSQL persistence.
- Idempotency is required for retry-prone learner/project mutations.
- Raw learner source is not stored in current lab evidence; this is an intentional privacy property.
- New tables require reviewed Alembic migrations and isolated PostgreSQL validation before production.

## Execution security
Untrusted student code must never receive:
- application process access,
- production database credentials,
- secrets/environment credentials,
- filesystem/network access outside an explicitly isolated policy,
- cloud control-plane permissions.

The current restricted interpreter is safe precisely because it implements a small AST subset rather than executing Python bytecode. General-purpose languages will require a different isolation architecture.

## Reliability principles
- Separate development, preview and production.
- Long-running work should move to durable jobs only when needed.
- Jobs must expose retry/timeout/idempotency/failure state.
- Failed student work must remain visible/recoverable.
- Release evidence always identifies exact commit and exact deployment.

## Scaling rule
Do not claim "millions of users" readiness without load tests and capacity evidence. Scale the modular monolith until measured bottlenecks justify extraction.
