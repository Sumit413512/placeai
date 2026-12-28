# PlaceAI hiring showcase demo data

The hiring showcase dataset is synthetic and exists only to demonstrate the recruiter workflow. It is not evidence of real applicants, real hiring decisions, or actual placement outcomes.

## What it creates

- A dedicated demo employer and demo campus (only when explicitly requested).
- One recruiter-owned, campus-scoped job titled **DEMO SHOWCASE - Graduate Software Engineer** for the dedicated demo campus.
- 100 synthetic student accounts named **Demo Candidate 001** through **Demo Candidate 100**.
- 100 individually generated PDF resumes. Every PDF is watermarked **SYNTHETIC DEMO - NOT A REAL PERSON**.
- Parsed resume evidence across skills, projects, internships, achievements, education and certifications.
- Illustrative match scores using the same 30/25/20/15/10 category weighting as the recruiter AI ranking rubric.
- A demonstration funnel: 5 hired, 8 offered, 12 interview, 15 shortlisted and 60 not selected. The not-selected reason explicitly states that missing resume evidence does not prove a candidate lacks a skill.

All candidate emails use the reserved `.test` domain; student accounts are inactive and their profiles are not marked as verified students. No emails or notifications are sent, and no existing real resume or application may be overwritten.

## Run a dry preview

From the application repository root:

```bash
python -m scripts.seed_hiring_showcase --create-demo-workspace
```

## Explicitly create the demo data

Use a dedicated demo database / demo environment, not the live student tenant. Set a strong password for the isolated demo recruiter account:

```bash
PLACEAI_ALLOW_DEMO_SEED=1 PLACEAI_DEMO_RECRUITER_PASSWORD='use-a-strong-demo-only-password' python -m scripts.seed_hiring_showcase --create-demo-workspace --execute --confirm-demo-only
```

If the demo employer and verified demo recruiter have already been provisioned, omit `--create-demo-workspace` and pass their reserved `.test` recruiter email and demo campus slug.

The script is never called at startup. Writes require **both** `--execute --confirm-demo-only` and `PLACEAI_ALLOW_DEMO_SEED=1`. It commits only after all 100 profiles, resumes and applications have been prepared successfully. It is idempotent for the specifically marked demo rows and refuses to reuse a live recruiter, active student account, non-demo resume, or non-demo application.

## Important showcase note

The precomputed scores are illustrative, not scores returned by a live AI provider. Run the recruiter **Run AI screening** action during the showcase to replace them with live role-specific AI scoring when the configured provider is available. Present the dataset as a product demonstration only.
