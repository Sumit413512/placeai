from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.login_email import LoginEmail, SHOWCASE_RECRUITER_EMAIL
from app.routers.access import RoleLoginRequest
from app.schemas import LoginJSON, UserAuth


def test_showcase_email_is_valid_only_for_login_models():
    login_json = LoginJSON(email=SHOWCASE_RECRUITER_EMAIL, password="demo")
    role_login = RoleLoginRequest(
        email=SHOWCASE_RECRUITER_EMAIL,
        password="demo",
        role="recruiter",
    )
    assert login_json.email == SHOWCASE_RECRUITER_EMAIL
    assert role_login.email == SHOWCASE_RECRUITER_EMAIL


def test_showcase_login_email_normalizes_case_and_surrounding_whitespace():
    assert LoginJSON(
        email="  SHOWCASE-RECRUITER@PlaceAI.Test ",
        password="demo",
    ).email == SHOWCASE_RECRUITER_EMAIL


def test_login_validation_does_not_allow_other_reserved_domains_or_bad_addresses():
    for email in ("person@another.test", "person@example.invalid", "not-an-email"):
        with pytest.raises(ValidationError):
            LoginJSON(email=email, password="demo")


def test_public_signup_still_rejects_reserved_showcase_email():
    with pytest.raises(ValidationError):
        UserAuth(
            username="showcase-recruiter",
            email=SHOWCASE_RECRUITER_EMAIL,
            password="Strong-Demo-Signup-123!",
            role="student",
        )
