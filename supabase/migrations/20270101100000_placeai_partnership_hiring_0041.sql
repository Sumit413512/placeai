-- Additive rollout for partnership listings and internal agreement references.
ALTER TABLE public.recruiter_profiles
    ADD COLUMN IF NOT EXISTS agreement_reference varchar(120),
    ADD COLUMN IF NOT EXISTS agreement_signed_on date;

ALTER TABLE public.jobs
    ADD COLUMN IF NOT EXISTS partnership_hiring boolean NOT NULL DEFAULT false;
