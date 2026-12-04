# PlaceAI known issues and blockers

**Last updated:** 2026-12-05  
Severity meanings: Critical blocks release; High blocks the affected feature; Medium limits quality/scope; Low is improvement debt.

| ID | Severity | Area | Verified issue / limitation | Required resolution |
|---|---|---|---|---|
| KI-001 | High | Lab persistence | PR #350 preview uses ephemeral SQLite. It is valid for preview testing, not durable production evidence. | Validate additive migration and behaviour on isolated PostgreSQL before stronger release claims. |
| KI-002 | High | Coding runtime | Current engine is a restricted Python subset, not general Python/JavaScript execution. | Design isolated execution architecture before adding general-purpose runtimes. |
| KI-003 | Medium | Learning intelligence | Practice `demonstrated` remains assisted practice, not mastery. A separate versioned independent PlaceAI assessment now exists for `python.variables.v1`, but this does not yet establish broad skill mastery or full competency coverage. | Keep practice and independent evidence separate; expand independent assessments only with versioned rubrics/evaluator provenance and learning-validity review. |
| KI-004 | Medium | Curriculum | Only four current Python missions exist in the enhanced preview. | Expand only through verified vertical slices; next concept should include real visual state and project application. |
| KI-005 | High | Virtual Company | Flagship stateful professional simulation is not implemented. | Design scenario/state engine and one software-engineering vertical slice after shared foundations. |
| KI-006 | High | Skill Passport | Lab evidence is private practice evidence; full public, revocable, privacy-controlled Skill Passport is not implemented. | Build evidence provenance/credential layer with explicit evidence classes. |
| KI-007 | High | Builder Lab | Current Builder Lab is private projects/tasks, not a complete founder/product execution system. | Add evidence-driven stages incrementally after review of current slice. |
| KI-008 | Medium | AI mentor | New lab flow has deterministic hints but no global AI orchestration/grounded mentor. | Introduce only after prompt/tool permission, structured validation, cost and evaluation controls exist. |
| KI-009 | High | Collaboration | Teams/cross-college/repository review workflows are absent. | Define permissions/moderation/contribution evidence before enabling collaboration. |
| KI-010 | High | Industry marketplace | Earn & Learn, employer verification, compensation/dispute/IP workflow are absent. | Requires product, legal and operational design plus real employer verification. |
| KI-011 | Medium | Institutional learning analytics | Broader institutional PlaceAI exists, but learning/competency analytics from the new global vision are not complete. | Build documented metric formulas only after durable evidence model. |
| KI-012 | Medium | Accessibility | Current lab has responsive/reduced-motion contracts and browser checks, but no claim of full WCAG audit. | Perform targeted keyboard/semantic/contrast/zoom audit for each major slice. |
| KI-013 | Medium | Performance/cost | Lab/AI cost per learner and capacity are not yet measured as a production learning business metric. | Add observable usage/cost metrics before broad rollout. |
| KI-014 | Medium | Repository governance | Repository README states public `main` is unprotected and relies on compensating controls. | Configure GitHub ruleset/branch protection through repository administration when appropriate. |
| KI-015 | Medium | Product positioning | Existing public homepage copy still primarily positions PlaceAI as campus placement operations, while the global education-to-employment vision is broader. | Change public positioning only after corresponding capabilities are genuinely available; do not market future features as live. |
| KI-016 | Medium | Serverless efficiency | Exact preview build reported an approximately 269.7 MB Python function bundle before Vercel optimization. The preview still builds and runs, but this is larger than desirable for a long-term serverless application path. | Profile dependency contribution (especially worker/media-only packages), split runtime-only vs worker-only dependencies where safe, and measure cold-start/bundle impact before changing production requirements. |
| KI-017 | High for production promotion | Database migrations | Current CI tests Lab models against isolated PostgreSQL but does not execute the Alembic migration chain through the new independent-assessment revision. | Add isolated PostgreSQL migration verification, validate new table/constraints/indexes/grants where feasible, and keep production promotion blocked until verified. |

## Current release blocker rule
No issue may be hidden by a high aggregate quality score. Critical or High issues block any release that depends on the affected capability.

## Issue lifecycle
Use: Open → In progress → Verification → Resolved.  
A limitation can remain open while a narrower feature ships, provided the UI/documentation does not claim the missing capability.
