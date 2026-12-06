# Builder Lab engineering evidence slice — 2026-12-06

## Objective
Advance RQ-BUILD-003 from planning into an implementation evidence trail without pretending that PlaceAI has verified external GitHub, CI, deployment or security systems.

## Product boundary
This slice records append-only student-authored HTTPS references for repository/code, pull request/review, test run, deployment, security review and documentation. Every record is server-labelled `student_recorded`.

## Provenance and privacy
Records may link to an owner-scoped Builder task and/or exact current requirement revision. Cross-project references are rejected, and a task/requirement mismatch is rejected.

## Persistence and security
Alembic `20261206_0043` adds `builder_lab_engineering_artifacts`. PostgreSQL uses RLS, denies direct browser roles and grants runtime/service roles only `SELECT, INSERT`.

## UI
Builder shows a Build evidence panel with explicit unverified wording, task/requirement traceability and safe external links.

## Non-goals
No GitHub OAuth, repository cloning, webhook ingestion, CI-provider verification, deployment execution, security certification, mentor approval, team collaboration, First Pilot or production promotion.

## Verification gate
Do not call the slice preview-verified until exact-head CI/security/release/capacity gates, API/browser regressions, PostgreSQL upgrade/downgrade/re-upgrade, and exact hosted preview health/privacy/assets/log checks are green.
