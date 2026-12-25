from __future__ import annotations

from types import SimpleNamespace
from datetime import timedelta
import re
from unittest.mock import Mock

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import google_login
from app.database import Base, get_db
from app.dependencies import get_current_user, require_platform_admin
from app.models import (
    AccountProtection, AuditEvent, GoogleIdentity, Organization, RateLimitBucket, RecruiterProfile, RefreshSession,
    StudentProfile, User, UserRole,
)
from app.routers import auth
from app.utils import get_hashed_password, verify_password

PASSWORD = "Account-linking-test-123!"
CREDENTIAL = "synthetic-google-id-token-for-tests"


@pytest.fixture
def google_auth(monkeypatch):
    """Exercise real endpoints, sessions, password hashes and rate limits in isolation."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    tables = [Organization, User, GoogleIdentity, StudentProfile, RecruiterProfile, RefreshSession, RateLimitBucket, AccountProtection, AuditEvent]
    Base.metadata.create_all(engine, tables=[model.__table__ for model in tables])
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(auth.settings, "google_client_id", "placeai-test.apps.googleusercontent.com")
    monkeypatch.setattr(auth.settings, "environment", "test")
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", False)
    monkeypatch.setattr(google_login, "get_settings", lambda: auth.settings)
    claims = {"sub": "google-subject-1", "email": "student@gmail.com", "email_verified": True, "name": "Test Student"}
    verifier = Mock(side_effect=lambda credential: dict(claims))
    delivery = Mock(return_value=("sent", None))
    monkeypatch.setattr(google_login, "send_transactional_email", delivery)
    monkeypatch.setattr(google_login, "verify_credential", verifier)
    app = FastAPI()
    app.include_router(auth.router)

    def database():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = database

    @app.get("/protected")
    def protected(user: User = Depends(get_current_user)):
        return {"id": user.id}

    @app.get("/admin")
    def admin(user: User = Depends(require_platform_admin)):
        return {"id": user.id}

    password_hash = get_hashed_password(PASSWORD)

    def make_user(role="student", email=None, **fields):
        fields.setdefault("email_verified", True)
        with sessions() as db:
            user = User(email=email or claims["email"], username=f"user_{db.query(User).count()}",
                        hashed_password=password_hash, role=UserRole(role), **fields)
            db.add(user)
            db.commit()
            return user.id

    with TestClient(app) as client:
        def challenge():
            result = client.get("/auth/google-config")
            if result.json().get("nonce"):
                claims["nonce"] = result.json()["nonce"]
            return result

        def sign_in(role="student", password=None, *, fresh_challenge=True, **proof):
            if fresh_challenge:
                challenge()
            payload = {"credential": CREDENTIAL, "role": role, **proof}
            if password is not None:
                payload["password"] = password
            return client.post("/auth/google", json=payload)

        yield SimpleNamespace(client=client, sessions=sessions, claims=claims, verifier=verifier,
                              make_user=make_user, challenge=challenge, sign_in=sign_in, delivery=delivery)
    engine.dispose()


def test_challenge_is_private_short_lived_and_bound_to_auth_path(google_auth):
    result = google_auth.challenge()
    cookie = result.headers["set-cookie"]
    assert result.json()["enabled"] is True
    assert result.headers["cache-control"] == "no-store"
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert "Max-Age=600" in cookie and "Path=/auth" in cookie
    first_nonce = result.json()["nonce"]
    assert google_auth.challenge().json()["nonce"] == first_nonce


def test_reopening_google_config_does_not_invalidate_inflight_signup(google_auth):
    nonce = google_auth.challenge().json()["nonce"]
    assert google_auth.challenge().json()["nonce"] == nonce
    assert google_auth.sign_in(fresh_challenge=False).status_code == 200
    # The used cookie was deleted; the next sign-in gets a fresh challenge.
    assert google_auth.challenge().json()["nonce"] != nonce


def test_nearly_expired_google_config_gets_a_fresh_challenge(google_auth, monkeypatch):
    nonce = google_auth.challenge().json()["nonce"]
    timestamp = int(nonce.split(".", 1)[0])
    monkeypatch.setattr(google_login.time, "time", lambda: timestamp + 481)
    assert google_auth.challenge().json()["nonce"] != nonce


def test_production_challenge_cookie_is_secure(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "environment", "production")
    result = google_auth.challenge()
    assert "Secure" in result.headers["set-cookie"]


def test_unconfigured_google_sign_in_is_disabled(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "google_client_id", "")
    config = google_auth.challenge()
    assert config.json() == {"enabled": False, "client_id": None}
    assert "set-cookie" not in config.headers
    response = google_auth.sign_in()
    assert response.status_code == 503
    google_auth.verifier.assert_not_called()


@pytest.mark.parametrize("failure", ["missing", "tampered", "expired", "future", "token-mismatch"])
def test_invalid_nonce_never_creates_an_account(google_auth, monkeypatch, failure):
    google_auth.challenge()
    if failure == "missing":
        google_auth.client.cookies.clear()
    elif failure == "tampered":
        value = google_auth.client.cookies.get(google_login.COOKIE)
        google_auth.client.cookies.clear()
        google_auth.client.cookies.set(google_login.COOKIE, value + "bad", path="/auth")
    elif failure in {"expired", "future"}:
        timestamp = int(google_auth.claims["nonce"].split(".", 1)[0])
        monkeypatch.setattr(google_login.time, "time", lambda: timestamp + (601 if failure == "expired" else -1))
    else:
        google_auth.claims["nonce"] = "nonce-from-another-browser"
    result = google_auth.sign_in(fresh_challenge=False)
    assert result.status_code == 401
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(GoogleIdentity).count() == 0
        assert db.query(RefreshSession).count() == 0
    if failure != "token-mismatch":
        google_auth.verifier.assert_not_called()


def test_provider_rejection_is_safe_and_does_not_issue_a_session(google_auth):
    google_auth.verifier.side_effect = ValueError("private upstream token diagnostics")
    response = google_auth.sign_in()
    assert response.status_code == 401
    assert "private upstream" not in response.text
    assert "placeai_refresh" not in response.cookies


@pytest.mark.parametrize("claim,value", [
    ("email_verified", False), ("email_verified", "true"), ("email", None),
    ("sub", None), ("sub", ""), ("sub", "s" * 256),
])
def test_required_verified_identity_claims(google_auth, claim, value):
    google_auth.claims[claim] = value
    assert google_auth.sign_in().status_code == 403
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0


@pytest.mark.parametrize("role", ["student", "recruiter", "institution_admin", "platform_admin"])
def test_provisioned_roles_can_sign_in_without_changing_role_or_tenant(google_auth, role):
    with google_auth.sessions() as db:
        org = Organization(name="Existing Institution", slug="existing-institution")
        db.add(org)
        db.commit()
        organization_id = org.id
    user_id = google_auth.make_user(role, organization_id=organization_id, auth_version=3)
    result = google_auth.sign_in(role)
    assert result.status_code == 200, result.text
    assert result.cookies.get("placeai_refresh")
    assert "Max-Age=0" in result.headers.get_list("set-cookie")[0]
    me = google_auth.client.get("/auth/me", headers={"Authorization": f"Bearer {result.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()["id"] == user_id
    assert me.json()["role"] == role
    assert me.json()["organization_id"] == organization_id
    with google_auth.sessions() as db:
        user = db.get(User, user_id)
        assert user.auth_version == 3
        assert user.last_login_at is not None
        assert verify_password(PASSWORD, user.hashed_password)
        assert db.query(User).count() == 1
        assert db.get(GoogleIdentity, google_auth.claims["sub"]).user_id == user_id
        assert db.query(RefreshSession).one().user_id == user_id


def test_google_sign_in_preserves_required_password_rotation(google_auth):
    google_auth.make_user("institution_admin", must_change_password=True)
    result = google_auth.sign_in("institution_admin")
    assert result.status_code == 200
    token = result.json()["access_token"]
    protected = google_auth.client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert protected.status_code == 428


def test_requested_role_cannot_upgrade_google_account(google_auth):
    user_id = google_auth.make_user()
    response = google_auth.sign_in("platform_admin")
    assert response.status_code == 200
    me = google_auth.client.get('/auth/me', headers={"Authorization":"Bearer "+response.json()['access_token']})
    assert me.json()['role'] == 'student'
    assert google_auth.client.get('/admin', headers={"Authorization":"Bearer "+response.json()['access_token']}).status_code == 403
    with google_auth.sessions() as db:
        assert db.get(User, user_id).role == UserRole.student
        assert db.query(GoogleIdentity).one().user_id == user_id
        assert db.query(RefreshSession).count() == 1


@pytest.mark.parametrize('role', ['recruiter','institution_admin','platform_admin'])
def test_google_discovers_existing_workspace_from_server(google_auth, role):
    google_auth.make_user(role)
    response = google_auth.sign_in('student')
    assert response.status_code == 200
    me = google_auth.client.get('/auth/me', headers={"Authorization":"Bearer "+response.json()['access_token']})
    assert me.json()['role'] == role


@pytest.mark.parametrize("bound", [False, True])
def test_inactive_account_cannot_sign_in(google_auth, bound):
    user_id = google_auth.make_user(is_active=False)
    if bound:
        with google_auth.sessions() as db:
            db.add(GoogleIdentity(subject=google_auth.claims["sub"], user_id=user_id))
            db.commit()
    assert google_auth.sign_in().status_code == 403
    with google_auth.sessions() as db:
        assert db.query(RefreshSession).count() == 0


@pytest.mark.parametrize("role", ["recruiter", "institution_admin", "platform_admin"])
def test_unprovisioned_restricted_roles_cannot_register(google_auth, role):
    assert google_auth.sign_in(role).status_code == 403
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(GoogleIdentity).count() == 0


def test_new_student_receives_only_student_profile_and_identity(google_auth):
    result = google_auth.sign_in()
    assert result.status_code == 200, result.text
    with google_auth.sessions() as db:
        user = db.query(User).one()
        profile = db.query(StudentProfile).one()
        assert user.role == UserRole.student
        assert user.organization_id is None and profile.organization_id is None
        assert user.email_verified is True
        assert profile.user_id == user.id and profile.full_name == "Test Student"
        assert db.query(RecruiterProfile).count() == 0
        assert db.query(GoogleIdentity).one().user_id == user.id


def test_enabled_public_recruiter_signup_remains_unverified(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    result = google_auth.sign_in(
        "recruiter",
        full_name="Recruiter Person",
        company_name="Northstar Labs",
        company_website="https://northstar.example",
        industry="Software",
        designation="Talent Lead",
        phone="+91 90000 00000",
    )
    assert result.status_code == 200
    with google_auth.sessions() as db:
        user = db.query(User).one()
        profile = db.query(RecruiterProfile).one()
        assert user.role == UserRole.recruiter
        assert profile.is_verified is False
        assert profile.provisioned_by_organization_id is None
        assert profile.full_name == "Recruiter Person"
        assert profile.company_name == "Northstar Labs"
        assert profile.company_website == "https://northstar.example"
        assert profile.industry == "Software"
        assert profile.designation == "Talent Lead"
        assert profile.phone == "+91 90000 00000"
        assert db.query(StudentProfile).count() == 0


def test_password_signup_creates_an_unverified_standalone_recruiter_profile(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    response = google_auth.client.post("/auth/signup", json={
        "username": "northstar.talent",
        "email": "talent@northstar.example",
        "password": PASSWORD,
        "role": "recruiter",
        "full_name": "Taylor Recruiter",
        "company_name": "Northstar Labs",
        "company_website": "https://northstar.example",
        "industry": "Software",
        "designation": "Talent Acquisition Lead",
        "phone": "+91 90000 00001",
    })
    assert response.status_code == 201, response.text
    assert response.json()["role"] == "recruiter"
    assert response.json()["organization_id"] is None
    with google_auth.sessions() as db:
        user = db.query(User).one()
        profile = db.query(RecruiterProfile).one()
        assert user.role == UserRole.recruiter
        assert profile.user_id == user.id
        assert profile.provisioned_by_organization_id is None
        assert profile.is_verified is False
        assert profile.full_name == "Taylor Recruiter"
        assert profile.company_name == "Northstar Labs"
        assert profile.company_website == "https://northstar.example"
        assert profile.industry == "Software"
        assert profile.designation == "Talent Acquisition Lead"
        assert profile.phone == "+91 90000 00001"
        assert db.query(StudentProfile).count() == 0


def test_password_recruiter_signup_requires_full_name(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    response = google_auth.client.post("/auth/signup", json={
        "username": "missing.name",
        "email": "missing-name@company.example",
        "password": PASSWORD,
        "role": "recruiter",
        "company_name": "Northstar Labs",
    })
    assert response.status_code == 422
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(RecruiterProfile).count() == 0


def test_password_signup_cannot_attach_independent_recruiter_to_institution(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    with google_auth.sessions() as db:
        db.add(Organization(name="Northstar Institute", slug="northstar-institute"))
        db.commit()
    response = google_auth.client.post("/auth/signup", json={
        "username": "northstar.independent",
        "email": "independent@northstar.example",
        "password": PASSWORD,
        "role": "recruiter",
        "company_name": "Northstar Labs",
        "organization_slug": "northstar-institute",
    })
    assert response.status_code == 422
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(RecruiterProfile).count() == 0


@pytest.mark.parametrize("role", ["institution_admin", "platform_admin"])
def test_password_signup_never_creates_privileged_accounts(google_auth, role):
    response = google_auth.client.post("/auth/signup", json={
        "username": f"blocked.{role}",
        "email": f"{role}@example.test",
        "password": PASSWORD,
        "role": role,
    })
    assert response.status_code == 403
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(RecruiterProfile).count() == 0


def test_google_recruiter_signup_requires_company_name(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    response = google_auth.sign_in("recruiter", full_name="Recruiter Person")
    assert response.status_code == 422
    assert "Company name is required" in response.text
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(RecruiterProfile).count() == 0
        assert db.query(GoogleIdentity).count() == 0


def test_google_recruiter_signup_requires_full_name(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    response = google_auth.sign_in("recruiter", company_name="Northstar Labs")
    assert response.status_code == 422
    assert "Recruiter full name is required" in response.text
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(RecruiterProfile).count() == 0
        assert db.query(GoogleIdentity).count() == 0


def test_password_recruiter_signup_requires_company_name(google_auth, monkeypatch):
    monkeypatch.setattr(auth.settings, "public_recruiter_signup", True)
    response = google_auth.client.post("/auth/signup", json={
        "username": "missing.company",
        "email": "missing@company.example",
        "password": PASSWORD,
        "role": "recruiter",
        "full_name": "Recruiter Person",
    })
    assert response.status_code == 422
    with google_auth.sessions() as db:
        assert db.query(User).count() == 0
        assert db.query(RecruiterProfile).count() == 0


def test_third_party_email_links_with_mailbox_code_without_local_password(google_auth):
    google_auth.claims["email"] = "student@example.com"
    user_id = google_auth.make_user()
    challenge = google_auth.sign_in()
    assert challenge.status_code == 202
    assert challenge.json()["email_link_required"] is True
    assert 'placeai_refresh' not in challenge.cookies
    code = re.search(r"code is (\d{6})", google_auth.delivery.call_args.kwargs['body'])[1]
    proof = {"link_challenge":challenge.json()['link_challenge'], "link_code":code}
    rejected = google_auth.sign_in(link_challenge=proof['link_challenge'], link_code='999999' if code != '999999' else '000000', fresh_challenge=False)
    assert rejected.status_code == 401
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).count() == 0
        assert db.query(RefreshSession).count() == 0
        row = db.query(RateLimitBucket).filter_by(scope='google-link-code').one()
        assert code not in row.key_hash and row.request_count == 0
    linked = google_auth.sign_in(**proof, fresh_challenge=False)
    assert linked.status_code == 200, linked.text
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).one().user_id == user_id
    assert google_auth.sign_in().status_code == 200
    google_auth.delivery.assert_called_once()


@pytest.mark.parametrize('failure', ['expired', 'used', 'wrong-subject', 'version-changed', 'inactive'])
def test_email_link_proof_cannot_be_replayed_or_transferred(google_auth, failure):
    from app.models import utcnow
    google_auth.claims['email'] = 'student@example.com'
    user_id = google_auth.make_user()
    sent = google_auth.sign_in()
    code = re.search(r"code is (\d{6})", google_auth.delivery.call_args.kwargs['body'])[1]
    proof = {'link_challenge':sent.json()['link_challenge'], 'link_code':code}
    with google_auth.sessions() as db:
        row = db.query(RateLimitBucket).filter_by(scope='google-link-code').one()
        if failure == 'expired': row.window_started_at = utcnow() - timedelta(minutes=6)
        if failure == 'used': row.request_count = 1
        if failure == 'version-changed': db.get(User,user_id).auth_version += 1
        if failure == 'inactive': db.get(User,user_id).is_active = False
        db.commit()
    if failure == 'wrong-subject': google_auth.claims['sub'] = 'other-google-subject'
    rejected = google_auth.sign_in(**proof, fresh_challenge=False)
    assert rejected.status_code in {401,403}
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).count() == 0
        assert db.query(RefreshSession).count() == 0


def test_email_code_delivery_failure_does_not_link_or_issue_session(google_auth):
    google_auth.claims['email'] = 'student@example.com'
    google_auth.make_user()
    google_auth.delivery.return_value = ('failed', 'synthetic_provider_failure')
    assert google_auth.sign_in().status_code == 503
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).count() == db.query(RefreshSession).count() == 0


def test_email_link_send_and_confirmation_are_rate_limited(google_auth):
    google_auth.claims['email'] = 'student@example.com'
    google_auth.make_user()
    sent = google_auth.sign_in()
    for _ in range(2): assert google_auth.sign_in().status_code == 202
    assert google_auth.sign_in().status_code == 429
    code = re.search(r"code is (\d{6})", google_auth.delivery.call_args.kwargs['body'])[1]
    wrong = '999999' if code != '999999' else '000000'
    for _ in range(6):
        assert google_auth.sign_in(link_challenge=sent.json()['link_challenge'], link_code=wrong).status_code == 401
    assert google_auth.sign_in(link_challenge=sent.json()['link_challenge'], link_code=code).status_code == 429


def test_workspace_email_can_link_without_password(google_auth):
    google_auth.claims.update(email="student@institution.example", hd="institution.example")
    google_auth.make_user()
    assert google_auth.sign_in().status_code == 200


def test_changed_google_email_uses_bound_subject_not_another_users_email(google_auth):
    original_id = google_auth.make_user()
    other_email = "another@gmail.com"
    other_id = google_auth.make_user(email=other_email)
    assert google_auth.sign_in().status_code == 200
    google_auth.claims["email"] = other_email
    result = google_auth.sign_in()
    assert result.status_code == 200
    me = google_auth.client.get("/auth/me", headers={"Authorization": f"Bearer {result.json()['access_token']}"})
    assert me.json()["id"] == original_id
    with google_auth.sessions() as db:
        assert db.get(User, original_id).email == "student@gmail.com"
        assert db.query(GoogleIdentity).one().user_id != other_id
        assert db.query(User).count() == 2


def test_different_google_subject_cannot_replace_existing_binding(google_auth):
    google_auth.make_user()
    assert google_auth.sign_in().status_code == 200
    google_auth.claims["sub"] = "different-google-subject"
    assert google_auth.sign_in().status_code == 403
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).one().subject == "google-subject-1"
        assert db.query(RefreshSession).count() == 1


def test_concurrent_link_conflict_rolls_back_without_session(google_auth, monkeypatch):
    google_auth.make_user()
    def conflict(*args, **kwargs):
        raise IntegrityError("synthetic binding conflict", {}, Exception("private database details"))
    monkeypatch.setattr(auth, "_token_response", conflict)
    result = google_auth.sign_in()
    assert result.status_code == 409
    assert "private database" not in result.text
    assert "placeai_refresh" not in result.cookies
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).count() == 0
        assert db.query(RefreshSession).count() == 0


def test_restoring_a_used_google_nonce_cookie_cannot_replay_signin(google_auth):
    google_auth.make_user()
    challenge = google_auth.challenge()
    cookie = challenge.cookies.get(google_login.COOKIE)
    assert google_auth.sign_in(fresh_challenge=False).status_code == 200
    google_auth.client.cookies.set(google_login.COOKIE, cookie, path='/auth')
    replay = google_auth.sign_in(fresh_challenge=False)
    assert replay.status_code == 401
    with google_auth.sessions() as db:
        assert db.query(RefreshSession).count() == 1


def test_google_login_cannot_skip_an_enrolled_authenticator(google_auth):
    from app.auth_protection import encrypt_secret
    user_id = google_auth.make_user()
    with google_auth.sessions() as db:
        db.add(AccountProtection(user_id=user_id,mfa_secret=encrypt_secret(user_id,'JBSWY3DPEHPK3PXP')))
        db.commit()
    response = google_auth.sign_in()
    assert response.status_code == 200
    assert response.json()['mfa_required'] is True
    assert response.json()['access_token'] is None
    assert 'placeai_refresh' not in response.cookies
    with google_auth.sessions() as db:
        assert db.query(RefreshSession).count() == 0


@pytest.mark.parametrize('workspace', [False, True])
def test_verified_google_owner_reclaims_unverified_student_without_password(google_auth, workspace):
    from app.models import utcnow
    from app.utils import create_access_token
    if workspace: google_auth.claims.update(email='student@institution.example', hd='institution.example')
    user_id=google_auth.make_user(email_verified=False, must_change_password=True,
                                  reset_token_hash='old-reset', reset_token_expires=utcnow()+timedelta(minutes=10))
    old_access = create_access_token(google_auth.claims['email'], 1)
    with google_auth.sessions() as db:
        db.add(RefreshSession(jti='old-session', user_id=user_id, auth_version=1, expires_at=utcnow()+timedelta(days=1)))
        db.add(AccountProtection(user_id=user_id, email_token_hash='old-verification', email_token_expires=utcnow()+timedelta(minutes=10),
                                 mfa_pending='unconfirmed-factor', verification_required=True))
        db.commit()
    response=google_auth.sign_in()
    assert response.status_code==200, response.text
    with google_auth.sessions() as db:
        user=db.get(User,user_id)
        assert user.email_verified is True
        assert user.auth_version==2
        assert not verify_password(PASSWORD,user.hashed_password)
        assert user.reset_token_hash is user.reset_token_expires is None
        assert user.must_change_password is False
        assert db.get(RefreshSession,'old-session').revoked_at is not None
        row=db.get(AccountProtection,user_id)
        assert row.email_token_hash is row.email_token_expires is row.mfa_pending is None
        assert row.verification_required is False
        assert db.query(GoogleIdentity).one().user_id==user_id
        assert db.query(User).count()==1
    google_auth.delivery.assert_not_called()
    assert google_auth.client.get('/protected',headers={'Authorization':'Bearer '+old_access}).status_code==401
    assert google_auth.sign_in().status_code==200


def test_local_password_cannot_replace_required_fresh_mailbox_proof(google_auth):
    google_auth.claims['email']='student@example.com'
    google_auth.make_user()
    result=google_auth.sign_in(password=PASSWORD)
    assert result.status_code==202
    assert result.json()['email_link_required'] is True
    with google_auth.sessions() as db:
        assert db.query(GoogleIdentity).count()==db.query(RefreshSession).count()==0


def test_email_link_confirmation_is_single_use_on_postgresql():
    """Exercise concurrent code consumption on the production database dialect."""
    from concurrent.futures import ThreadPoolExecutor
    import os
    from uuid import uuid4
    from fastapi import HTTPException, Request
    from sqlalchemy import text
    from sqlalchemy.orm import Session
    from app.models import utcnow
    from app.schemas import GoogleAuthRequest

    url=os.getenv('TEST_POSTGRES_URL')
    if not url:
        pytest.skip('Dedicated PostgreSQL service is required')
    engine=create_engine(url,pool_size=4,max_overflow=0)
    schema='google_link_'+uuid4().hex
    scoped=engine.execution_options(schema_translate_map={None:schema})
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        with scoped.begin() as connection:
            for model in (Organization,User,RateLimitBucket):
                model.__table__.create(connection)
        proof=GoogleAuthRequest(credential=CREDENTIAL,link_challenge='x'*43,link_code='123456')
        with Session(scoped) as db:
            user=User(id='code-user',email='code@example.com',username='code-user',
                      hashed_password='unused-test-only',role=UserRole.student,auth_version=1)
            db.add(user);db.flush()
            key=google_login._link_key(user,'subject',proof.link_challenge,proof.link_code)
            db.add(RateLimitBucket(key_hash=key,scope='google-link-code',request_count=0,window_started_at=utcnow()))
            db.commit()
        def confirm(_):
            request=Request({'type':'http','headers':[],'client':('192.0.2.5',1234)})
            with Session(scoped) as db:
                try:
                    user=db.get(User,'code-user')
                    assert google_login._confirm_email_link(proof,request,db,user,'subject') is None
                    db.commit()
                    return 200
                except HTTPException as exc:
                    db.rollback()
                    return exc.status_code
        with ThreadPoolExecutor(max_workers=3) as pool:
            assert sorted(pool.map(confirm,range(3)))==[200,401,401]
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()


def test_unverified_student_reclaim_preserves_enrolled_mfa(google_auth):
    from app.auth_protection import encrypt_secret
    user_id=google_auth.make_user(email_verified=False)
    with google_auth.sessions() as db:
        db.add(AccountProtection(user_id=user_id,mfa_secret=encrypt_secret(user_id,'JBSWY3DPEHPK3PXP')))
        db.commit()
    response=google_auth.sign_in()
    assert response.status_code==200
    assert response.json()['mfa_required'] is True
    assert 'placeai_refresh' not in response.cookies


def test_unverified_privileged_account_needs_email_proof_and_keeps_role(google_auth):
    user_id=google_auth.make_user(role='platform_admin',email_verified=False)
    sent=google_auth.sign_in()
    assert sent.status_code==202
    code=re.search(r"code is (\d{6})",google_auth.delivery.call_args.kwargs['body'])[1]
    result=google_auth.sign_in(link_challenge=sent.json()['link_challenge'],link_code=code)
    assert result.status_code==200
    with google_auth.sessions() as db:
        assert db.get(User,user_id).role==UserRole.platform_admin


def test_google_token_verifier_supplies_configured_audience(monkeypatch):
    from google.oauth2 import id_token
    verifier = Mock(return_value={"sub": "verified-subject"})
    monkeypatch.setattr(id_token, "verify_oauth2_token", verifier)
    monkeypatch.setattr(google_login, "get_settings", lambda: SimpleNamespace(google_client_id="expected-client"))
    assert google_login.verify_credential(CREDENTIAL) == {"sub": "verified-subject"}
    assert verifier.call_args.args[0] == CREDENTIAL
    assert verifier.call_args.args[2] == "expected-client"


def test_google_failures_record_only_safe_categories(google_auth):
    google_auth.verifier.side_effect = ValueError("private provider diagnostics")
    assert google_auth.sign_in().status_code == 401
    with google_auth.sessions() as db:
        event = db.query(AuditEvent).filter_by(action="auth.google.failure").one()
        assert event.actor_user_id is None and event.organization_id is None
        assert event.details == {"provider":"google", "stage":"provider_identity", "status_code":401}
        assert CREDENTIAL not in event.metadata_json
        assert google_auth.claims["email"] not in event.metadata_json
