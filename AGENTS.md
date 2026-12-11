# PlaceAI engineering execution contract

This file is the persistent operating contract for any coding agent working in this repository.

## Source of truth
Read these files before changing product code:
1. `docs/PLACEAI_MASTER_REQUIREMENTS.md`
2. `docs/PLACEAI_ARCHITECTURE.md`
3. `docs/PLACEAI_DESIGN_SYSTEM.md`
4. `docs/PLACEAI_DEVELOPMENT_TRACKER.md`
5. `docs/PLACEAI_TEST_MATRIX.md`
6. `docs/PLACEAI_REGRESSION_CHECKLIST.md`
7. `docs/PLACEAI_KNOWN_ISSUES.md`
8. `docs/PLACEAI_DEPLOYMENT_LOG.md`
9. Feature-specific trackers such as `docs/coding-lab-builder-lab-tracker.md`.

## Non-negotiable rules
- Do not convert a complex requirement into a superficial UI approximation.
- Do not call a feature complete because a screen exists or a deployment succeeds.
- Do not fabricate employers, opportunities, partnerships, mastery, placement outcomes, accreditation, AI scores, metrics, tests, deployments or user evidence.
- Do not implement critical authorization or business rules only in the browser.
- Do not expose production credentials, provider secrets or database credentials.
- Do not execute untrusted learner code inside the main application process.
- Do not weaken or delete meaningful tests to obtain a green build.
- Do not silently revert approved homepage, login, account, navigation, Study Tracker, resume/ATS, mock interview, opportunity, certificate or lab behaviour.
- Treat `public/static/app.js` as the protected production bootstrap loader; application runtime mirrors belong in `public/static/app-core.js`, never over the bootstrap.
- Keep simulated professional experience clearly distinct from genuine employment.
- Preserve student privacy and tenant isolation.
- Prefer deterministic evaluation for deterministic tasks; use generative AI only where it adds justified value.
- Use small, reviewable vertical slices. One slice must be verified before the next expands its scope.

## Completion states
Use only these meanings:
- **Implemented**: code exists.
- **Testing**: verification is in progress.
- **Verified**: required automated and realistic tests passed for the exact commit.
- **Deployed**: a deployment exists for the exact commit.
- **Production verified**: the exact production deployment passed post-release verification.
- **Blocked**: a named dependency prevents safe completion.

Never collapse these states into "done".

## Change workflow
For every product slice:
1. Read the current tracker and known issues.
2. Record the exact base commit/deployment.
3. Define requirement IDs and acceptance criteria.
4. Preserve existing contracts with regression tests.
5. Implement the smallest valuable end-to-end slice.
6. Run focused tests first.
7. Run full CI/security/regression gates.
8. Verify the exact preview commit.
9. For schema changes, run the isolated PostgreSQL migration boundary gate including rollback/re-upgrade before production consideration.
10. Record failures and fixes.
11. Update trackers and deployment evidence.
12. Do not promote to production unless explicitly authorized and all production gates are satisfied.

## Product principle
PlaceAI must be an interactive education-to-employment and entrepreneurship system, not a collection of prompt boxes. Major learning flows should use an appropriate subset of:

**OBSERVE → INTERACT → PREDICT → EXPERIMENT → BUILD → TEST → REFLECT → VERIFY → APPLY**

The student interface should remain simple while the underlying system remains evidence-driven, secure and maintainable.
