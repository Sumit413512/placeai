# PlaceAI regression checklist

Run the applicable sections before merging or promoting changes. These are preservation contracts, not a claim that every historical feature is perfect.

## Global shell
- [ ] Marketing homepage loads.
- [ ] Official PlaceAI logo renders from approved asset.
- [ ] Brand palette is not replaced by unrelated colours.
- [ ] Get Started/auth entry works.
- [ ] Authenticated shell loads without JS errors.
- [ ] Sidebar navigation remains usable.
- [ ] Topbar search/notification/account controls remain reachable.
- [ ] Account drawer opens reliably and does not move under click.
- [ ] Profile opens.
- [ ] Privacy Centre opens.
- [ ] Help Centre opens.
- [ ] Role-appropriate Profile Approval remains available.
- [ ] No duplicate Help control reintroduced.

## Authentication/security
- [ ] Student sign-in works.
- [ ] Relevant admin/recruiter sign-in contracts remain intact.
- [ ] Password recovery remains privacy preserving/fail-closed.
- [ ] Session expiry has a clear recovery path.
- [ ] Unauthenticated private routes return an auth failure.
- [ ] Role boundaries remain server enforced.

## Student workspace
- [ ] Existing homepage/dashboard data remains real, not hardcoded.
- [ ] Navigation state survives expected transitions.
- [ ] Mobile shell does not introduce horizontal overflow.
- [ ] Approved soft-blue sidebar remains.

## Study Tracker
- [ ] Calendar/date selection works.
- [ ] Date opens the approved small contextual flow.
- [ ] Do Task and PlaceAI Activity behaviour remains intact.
- [ ] Timezone/date rendering remains correct.
- [ ] No large scroll-heavy dialog is reintroduced.

## Resume and ATS
- [ ] Resume upload/parse path still handles supported files.
- [ ] Role-specific evidence-based scoring remains bounded by documented method.
- [ ] PDF generation remains readable.
- [ ] No fabricated achievements are inserted.
- [ ] No universal "95+" guarantee is introduced.

## Mock interview
- [ ] Provider-readiness/fail-closed behaviour remains.
- [ ] Session cannot silently switch to synthetic fake provider output.
- [ ] Feedback remains tied to actual answers/criteria where supported.

## Opportunities
- [ ] Campus opportunities route loads.
- [ ] Job opportunities route loads.
- [ ] Eligibility/application state is not replaced by fake sample state.
- [ ] Previously approved opportunity imagery remains present unless intentionally changed and visually reviewed.

## Homepage approved imagery
- [ ] Resume & profile carousel uses the approved resume/profile image.
- [ ] Campus opportunities uses the approved campus placement image.
- [ ] Job opportunities uses the approved job-listing image.
- [ ] Make in India mark remains visible where currently approved.
- [ ] No broken/missing image placeholders.

## Certificates/verification
- [ ] Existing verification routes still work.
- [ ] No unsupported government/accreditation wording is introduced.
- [ ] Revoked/invalid credentials are not shown as valid.

## Coding Lab
- [ ] Feature gate behaves as intended.
- [ ] Current lessons load.
- [ ] Prediction works.
- [ ] Run produces actual interpreter-derived output.
- [ ] Step trace follows interpreter state.
- [ ] Call stack follows trace state where applicable.
- [ ] Challenge cannot be passed by output-only spoofing for rules that require state/events.
- [ ] Duplicate identical evidence does not inflate progress.
- [ ] Other student's progress remains private.
- [ ] 320/390/768 widths do not horizontally overflow supported lab flow.
- [ ] Reduced-motion preference is respected.

## Builder Lab
- [ ] Owner can create/open project.
- [ ] Other student cannot access project.
- [ ] Task create/update persists in the supported environment.
- [ ] Task concept link opens the correct Coding Lab concept.
- [ ] Return-to-project works.
- [ ] Evidence summary derives from actual records.
- [ ] UI does not claim teamwork, pilots or real employer work when unavailable.

## Release integrity
- [ ] Exact head SHA identified.
- [ ] Required GitHub workflows are green for that SHA.
- [ ] Vercel preview is READY for that SHA.
- [ ] Preview health returns matching SHA.
- [ ] Relevant browser journey passes for exact SHA.
- [ ] No unexpected runtime errors in the verification window.
- [ ] Production is not promoted unless separately authorised.
- [ ] Deployment log updated.
