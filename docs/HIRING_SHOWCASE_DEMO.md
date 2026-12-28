# PlaceAI hiring showcase demo data

The showcase contains **100 synthetic candidate profiles** and **100 individually generated PDF resumes**. It demonstrates the recruiter workflow only; it is not evidence of real applicants, hiring decisions or placement outcomes.

## Create the demo recruiter from PlaceAI

A platform administrator can open the Platform Admin overview and select **Create / refresh 100 demo candidates**.

The action uses the existing PlaceAI deployment and database. It does not create a paid Supabase branch, Render service or other infrastructure. To stay within the existing free serverless execution limits, the browser submits five sequential batches of 20 candidates and shows progress as each batch completes. The operation can be safely retried; each batch is idempotent for demo-marked records.

It provisions a dedicated demo employer, demo campus, demo recruiter and campus-scoped demo job. The 100 synthetic student profiles, resumes and applications belong to that demo campus.

- Candidate names are Demo Candidate 001–100 and emails use the reserved `.test` domain.
- Student accounts are inactive and unverified.
- Every PDF is watermarked **SYNTHETIC DEMO - NOT A REAL PERSON** and includes a footer stating it is fictional.
- The recruiter is a separate demo-only account. A strong temporary password is shown to the platform administrator when batch 1 completes.
- The job is restricted to the demo campus. Demo records do not appear in real institutions' student rosters.
- Only demo-prefixed rows are updated; non-demo users, resumes and applications are protected.
- The admin action sends no emails. Refreshing rotates the demo recruiter's password and invalidates previous sessions.

The demo records share the existing PlaceAI database infrastructure but remain tenant-scoped under the dedicated demo employer and campus. They are never written into genuine student accounts.

## Demo funnel

The example cohort contains 5 hired, 8 offered, 12 interview, 15 shortlisted and 60 not-selected examples. Match scores are illustrative precomputed values, not scores returned by a live AI provider. A recruiter can run **Run AI screening** to replace them with live role-specific AI results when the configured provider is available.

## CLI alternative

For local testing, the seeder remains available as:

```bash
python -m scripts.seed_hiring_showcase
```

Writes from the CLI require a dedicated demo database/environment, `PLACEAI_ALLOW_DEMO_SEED=1`, `--execute --confirm-demo-only`, and a strong `PLACEAI_DEMO_RECRUITER_PASSWORD`. Do not point the CLI at a live student tenant.
