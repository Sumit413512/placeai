"""Shared gates for opt-in partnership listings."""
from app.models import Job, RecruiterProfile, StudentProfile
from app.profile_completeness import profile_completion


def agreement_recorded(recruiter: RecruiterProfile | None) -> bool:
    return bool(recruiter and recruiter.is_verified and recruiter.agreement_reference and recruiter.agreement_signed_on)


def application_readiness(job: Job, student: StudentProfile) -> dict:
    missing = profile_completion(student)["missing"] if job.partnership_hiring else []
    agreement_ready = not job.partnership_hiring or agreement_recorded(job.recruiter)
    return {
        "required": bool(job.partnership_hiring),
        "agreement_ready": agreement_ready,
        "missing": missing,
        "ready": agreement_ready and not missing,
    }
