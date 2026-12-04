"""Fail-closed rollout rules shared by the private learning labs."""
import os


LEGACY_PREVIEW_BRANCH = "feat/coding-lab-foundation-20261204"
REVIEW_PREVIEW_PREFIX = "feat/placeai-labs-"


def approved_preview_branch() -> bool:
    branch = os.getenv("VERCEL_GIT_COMMIT_REF", "")
    return branch == LEGACY_PREVIEW_BRANCH or branch.startswith(REVIEW_PREVIEW_PREFIX)
