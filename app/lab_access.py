"""Fail-closed rollout rules shared by the private learning labs."""
import os


APPROVED_PREVIEW_BRANCHES = frozenset({
    "feat/coding-lab-foundation-20261204",
    "feat/placeai-labs-evidence-slice-20261204",
    "feat/virtual-company-first-slice-20261205",
    "feat/skill-passport-evidence-20261205",
    "feat/builder-discovery-validation-20261206",
    "feat/builder-mvp-product-brief-20261206",
    "feat/builder-requirements-architecture-20261206",
})


def approved_preview_branch() -> bool:
    """Allow only explicitly reviewed preview branches, never a name prefix."""
    return os.getenv("VERCEL_GIT_COMMIT_REF", "") in APPROVED_PREVIEW_BRANCHES
