from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse


MAX_LISTING_AGE_DAYS = 30
APPROVED_ATS_HOSTS = {
    "apply.workable.com", "boards.greenhouse.io", "jobs.lever.co", "myworkdayjobs.com",
    "smartrecruiters.com", "jobs.ashbyhq.com", "careers-page.com",
}
SHORTENER_HOSTS = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "rb.gy", "shorturl.at"}
FEE_PATTERNS = (
    r"registration\s+fee", r"security\s+deposit", r"refundable\s+deposit", r"training\s+fee",
    r"application\s+fee", r"pay\s+(?:rs\.?|inr|?)", r"wallet\s+top.?up", r"processing\s+fee",
    r"upi\s+(?:id|payment)", r"send\s+money", r"payment\s+before\s+(?:joining|interview)",
)
SCAM_CONTACT_PATTERNS = (r"contact\s+only\s+on\s+telegram", r"whatsapp\s+only", r"dm\s+for\s+payment")


@dataclass(frozen=True)
class Assessment:
    review_status: str
    risk_score: int
    verification_score: int
    risk_flags: list[str]
    fingerprint: str


def _host(value: str | None) -> str:
    try:
        host = (urlparse(value or "").hostname or "").lower().removeprefix("www.")
        return host
    except ValueError:
        return ""


def _safe_https(value: str | None) -> bool:
    try:
        parsed = urlparse(value or "")
        return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password
    except ValueError:
        return False


def _domain_matches(host: str, company_domain: str) -> bool:
    company = company_domain.lower().strip().removeprefix("www.")
    return bool(company) and (host == company or host.endswith("." + company))


def assess_opportunity(payload: dict, *, source_permission: str, source_type: str, trust_tier: int = 1,
                       now: datetime | None = None) -> Assessment:
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    text = " ".join(str(payload.get(key) or "") for key in ("title", "description", "requirements", "apply_instructions"))
    lowered = text.casefold()
    flags: list[str] = []
    hard_reject = False

    if source_permission != "approved":
        flags.append("SOURCE_PERMISSION_NOT_APPROVED")
        hard_reject = True
    if source_type == "social" and payload.get("collection_method") not in {"partner_api", "human_submitted"}:
        flags.append("UNAUTHORISED_SOCIAL_AUTOMATION")
        hard_reject = True
    if any(re.search(pattern, lowered) for pattern in FEE_PATTERNS):
        flags.append("UPFRONT_PAYMENT_REQUEST")
        hard_reject = True
    if any(re.search(pattern, lowered) for pattern in SCAM_CONTACT_PATTERNS):
        flags.append("SUSPICIOUS_CONTACT_CHANNEL")

    posted_at = payload.get("posted_at")
    if not isinstance(posted_at, datetime):
        flags.append("POSTED_DATE_MISSING")
        hard_reject = True
    elif posted_at < now - timedelta(days=MAX_LISTING_AGE_DAYS):
        flags.append("LISTING_OLDER_THAN_30_DAYS")
        hard_reject = True
    expires_at = payload.get("expires_at")
    if isinstance(expires_at, datetime) and expires_at <= now:
        flags.append("LISTING_EXPIRED")
        hard_reject = True
    if str(payload.get("source_status", "open")).lower() not in {"open", "published", "active"}:
        flags.append("SOURCE_MARKED_CLOSED")
        hard_reject = True

    apply_url = str(payload.get("apply_url") or "")
    apply_host = _host(apply_url)
    company_domain = str(payload.get("company_domain") or "")
    if not _safe_https(apply_url):
        flags.append("UNSAFE_APPLICATION_URL")
        hard_reject = True
    if apply_host in SHORTENER_HOSTS:
        flags.append("SHORTENED_APPLICATION_URL")
        hard_reject = True
    ats_match = any(apply_host == host or apply_host.endswith("." + host) for host in APPROVED_ATS_HOSTS)
    if company_domain and not _domain_matches(apply_host, company_domain) and not ats_match:
        flags.append("APPLICATION_DOMAIN_MISMATCH")

    if not payload.get("official_company_url"):
        flags.append("OFFICIAL_COMPANY_SOURCE_MISSING")
    if payload.get("official_careers_match") is not True:
        flags.append("OFFICIAL_CAREERS_MATCH_UNCONFIRMED")

    penalty = {
        "UPFRONT_PAYMENT_REQUEST": 100, "UNSAFE_APPLICATION_URL": 80, "SHORTENED_APPLICATION_URL": 65,
        "SOURCE_PERMISSION_NOT_APPROVED": 100, "UNAUTHORISED_SOCIAL_AUTOMATION": 100,
        "LISTING_OLDER_THAN_30_DAYS": 100, "LISTING_EXPIRED": 100, "SOURCE_MARKED_CLOSED": 100,
        "APPLICATION_DOMAIN_MISMATCH": 30, "SUSPICIOUS_CONTACT_CHANNEL": 50,
        "OFFICIAL_COMPANY_SOURCE_MISSING": 15, "OFFICIAL_CAREERS_MATCH_UNCONFIRMED": 20,
        "POSTED_DATE_MISSING": 100,
    }
    risk = min(100, sum(penalty.get(flag, 10) for flag in flags))
    verification = max(0, min(100, trust_tier * 15 + (20 if payload.get("official_company_url") else 0)
                                + (30 if payload.get("official_careers_match") is True else 0)
                                + (15 if company_domain and (_domain_matches(apply_host, company_domain) or ats_match) else 0)
                                - risk // 2))
    fingerprint_input = "|".join([
        str(payload.get("company_name", "")).strip().casefold(),
        str(payload.get("title", "")).strip().casefold(), apply_url.casefold(),
    ])
    return Assessment("auto_rejected" if hard_reject else "needs_review", risk, verification, flags,
                      hashlib.sha256(fingerprint_input.encode()).hexdigest())


def student_match(opportunity, profile, *, targeting: dict | None = None, current_year: int | None = None) -> dict:
    current_year = current_year or datetime.now(timezone.utc).year
    skills = {str(x).strip().casefold() for x in profile.skills if str(x).strip()}
    required = {str(x).strip().casefold() for x in _json_list(opportunity.required_skills_json)}
    roles = {str(x).strip().casefold() for x in profile.desired_roles if str(x).strip()}
    targeting = targeting or {}
    years_raw = targeting.get("eligible_years") or _json_list(opportunity.eligible_years_json)
    degrees_raw = targeting.get("eligible_degrees") or _json_list(opportunity.eligible_degrees_json)
    branches_raw = targeting.get("eligible_branches") or _json_list(opportunity.eligible_branches_json)
    years = {int(x) for x in years_raw if str(x).isdigit()}
    degrees = {str(x).strip().casefold() for x in degrees_raw}
    branches = {str(x).strip().casefold() for x in branches_raw}
    reasons: list[str] = []
    eligible = True
    study_year = ((int(profile.current_semester or 1) - 1) // 2) + 1
    if years and study_year not in years:
        eligible = False; reasons.append(f"Open to study year(s): {', '.join(map(str, sorted(years)))}")
    if degrees and str(profile.degree or "").casefold() not in degrees:
        eligible = False; reasons.append("Degree is outside the published eligibility")
    if branches and str(profile.branch or "").casefold() not in branches:
        eligible = False; reasons.append("Branch is outside the published eligibility")
    overlap = skills & required
    role_hit = any(role in opportunity.title.casefold() or opportunity.title.casefold() in role for role in roles)
    score = round((70 * len(overlap) / max(1, len(required))) + (20 if role_hit else 0) + (10 if eligible else 0))
    missing = sorted(required - skills)
    return {"eligible": eligible, "match_score": min(100, score), "matched_skills": sorted(overlap),
            "missing_skills": missing[:12], "reasons": reasons,
            "explanation": "Score compares published skills and role preference; it is not a hiring decision."}


def _json_list(value: str | None) -> list:
    import json
    try:
        parsed = json.loads(value or "[]")
        return parsed if isinstance(parsed, list) else []
    except (TypeError, ValueError):
        return []

