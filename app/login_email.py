"""Narrow login-only validation for PlaceAI's synthetic recruiter account.

The reserved .test domain must stay non-deliverable for demo identities, so the exact
showcase account is accepted only on sign-in. Public registration and email collection
continue using Pydantic's standard EmailStr validator.
"""
from __future__ import annotations

from typing import Annotated, Any

from pydantic import BeforeValidator, EmailStr, TypeAdapter

SHOWCASE_RECRUITER_EMAIL = "showcase-recruiter@placeai.test"
_EMAIL_ADAPTER = TypeAdapter(EmailStr)


def _validate_login_email(value: Any) -> str:
    if isinstance(value, str):
        normalized = value.strip()
        if normalized.casefold() == SHOWCASE_RECRUITER_EMAIL:
            return SHOWCASE_RECRUITER_EMAIL
        value = normalized
    return str(_EMAIL_ADAPTER.validate_python(value))


LoginEmail = Annotated[
    str,
    BeforeValidator(_validate_login_email, json_schema_input_type=EmailStr),
]
