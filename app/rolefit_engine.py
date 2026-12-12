"""Deterministic, explainable RoleFit scoring.

The coefficients in this module are versioned evidence-policy priors. They are
not claims about predictive hiring accuracy. Real-world calibration must publish
a new policy version rather than silently changing historical scores.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Iterable


SCORING_POLICY_VERSION = "rolefit-v3-required-first"

# Reviewed job-related technical skills only. Unknown criteria require taxonomy review.
APPROVED_SKILLS = frozenset({
    "python", "python variables", "python loops", "python conditions", "python functions",
    "javascript", "typescript", "java", "c", "c++", "c#", "go", "rust", "sql",
    "postgresql", "mysql", "mongodb", "redis", "html", "css", "react", "angular",
    "vue", "nodejs", "fastapi", "django", "flask", "rest", "git", "docker",
    "kubernetes", "aws", "azure", "gcp", "linux", "testing", "debugging",
    "data structures", "algorithms", "data analysis", "excel", "machine learning",
    "ci cd", "api testing", "system design", "networking", "database design",
})

EVIDENCE_STRENGTH = {
    "independently_assessed": 1.00,
    "simulated_workplace": 0.90,
    "practice_observed": 0.65,
    "project_contribution": 0.55,
    "self_reported": 0.30,
}

ALIASES = {
    "py": "python",
    "python3": "python",
    "js": "javascript",
    "java script": "javascript",
    "node": "nodejs",
    "node js": "nodejs",
    "node.js": "nodejs",
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "reactjs": "react",
    "react js": "react",
    "react.js": "react",
    "rest api": "rest",
    "rest apis": "rest",
    "restful api": "rest",
    "restful apis": "rest",
    "amazon web services": "aws",
    "google cloud platform": "gcp",
    "microsoft azure": "azure",
    "structured query language": "sql",
    "cpp": "c++",
    "c sharp": "c#",
    "csharp": "c#",
}


class RoleFitError(ValueError):
    pass


def _clean_text(value: object) -> str:
    return " ".join(str(value or "").strip().split())


def canonical_skill(value: object) -> str:
    """Return a conservative canonical skill key.

    This intentionally avoids semantic or adjacent-skill inference. It only
    normalizes punctuation/spacing plus an explicit alias table.
    """
    text = _clean_text(value).casefold()
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9+#.]+", " ", text)
    text = " ".join(text.split())
    if text.endswith(".") and text not in {"node.js", "react.js"}:
        text = text[:-1]
    return ALIASES.get(text, text)


def normalize_criteria(criteria: Iterable[dict]) -> list[dict]:
    rows = list(criteria or [])
    if not 1 <= len(rows) <= 20:
        raise RoleFitError("A RoleFit blueprint must contain between 1 and 20 criteria.")

    normalized: list[dict] = []
    seen: set[str] = set()
    for raw in rows:
        label = _clean_text((raw or {}).get("label"))
        if len(label) < 2 or len(label) > 120:
            raise RoleFitError("Each RoleFit criterion label must be between 2 and 120 characters.")
        key = canonical_skill(label)
        if key not in APPROVED_SKILLS:
            raise RoleFitError("Criterion is not in the reviewed RoleFit technical skill taxonomy.")
        if key in seen:
            raise RoleFitError(f"Duplicate RoleFit criterion after normalization: {label}")
        seen.add(key)

        importance = str((raw or {}).get("importance") or "required").strip().lower()
        if importance not in {"required", "preferred"}:
            raise RoleFitError("RoleFit criterion importance must be required or preferred.")
        weight = (raw or {}).get("weight")
        if type(weight) is not int:
            raise RoleFitError("RoleFit criterion weight must be an integer.")
        if not 1 <= weight <= 20:
            raise RoleFitError("RoleFit criterion weight must be between 1 and 20.")

        normalized.append({
            "criterion_key": key,
            "label": label,
            "importance": importance,
            "weight": weight,
        })
    return normalized


def criteria_digest(criteria: list[dict]) -> str:
    payload = json.dumps(criteria, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def evidence_snapshot_digest(records: list[dict]) -> str:
    safe = [
        {
            "evidence_class": str(item.get("evidence_class") or ""),
            "title": _clean_text(item.get("title")),
            "skill_tags": sorted(
                {canonical_skill(tag) for tag in item.get("skill_tags", []) if canonical_skill(tag)}
            ),
            "verification": str(item.get("verification") or ""),
            "limitation": _clean_text(item.get("limitation")),
        }
        for item in records or []
    ]
    safe.sort(key=lambda item: (
        item["evidence_class"],
        item["title"].casefold(),
        tuple(item["skill_tags"]),
        item["title"],
        item["verification"],
        item["limitation"],
    ))
    payload = json.dumps(safe, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def score_candidate(criteria: list[dict], evidence_records: list[dict]) -> dict:
    normalized = normalize_criteria(criteria)
    support: dict[str, list[dict]] = {}
    for raw in evidence_records or []:
        evidence_class = str(raw.get("evidence_class") or "")
        strength = EVIDENCE_STRENGTH.get(evidence_class)
        if strength is None:
            continue
        title = _clean_text(raw.get("title"))[:200]
        limitation = _clean_text(raw.get("limitation"))[:500]
        verification = _clean_text(raw.get("verification"))[:120]
        for tag in raw.get("skill_tags", []) or []:
            key = canonical_skill(tag)
            if not key:
                continue
            support.setdefault(key, []).append({
                "evidence_class": evidence_class,
                "strength": strength,
                "title": title,
                "verification": verification,
                "limitation": limitation,
            })

    rows: list[dict] = []
    total_weight = sum(item["weight"] for item in normalized)
    required_weight = sum(
        item["weight"] for item in normalized if item["importance"] == "required"
    )
    matched_weight = 0
    weighted_strength = 0.0
    required_matched_weight = 0
    required_weighted_strength = 0.0

    for criterion in normalized:
        matches = support.get(criterion["criterion_key"], [])
        matches.sort(key=lambda item: (
            -item["strength"],
            item["title"].casefold(),
            item["title"],
            item["evidence_class"],
            item["verification"],
            item["limitation"],
        ))
        strongest = matches[0] if matches else None
        matched = strongest is not None
        strength = strongest["strength"] if strongest else 0.0
        weight = criterion["weight"]
        if matched:
            matched_weight += weight
            weighted_strength += weight * strength
            if criterion["importance"] == "required":
                required_matched_weight += weight
                required_weighted_strength += weight * strength
        evidence_titles = []
        evidence_proofs = []
        seen_titles = set()
        for item in matches:
            folded = item["title"].casefold()
            if not item["title"] or folded in seen_titles:
                continue
            seen_titles.add(folded)
            evidence_titles.append(item["title"])
            # Keep the proof bound to the exact criterion it matched. Titles are
            # presentation text and are not identity: two records may legitimately
            # share a title while supporting different skills.
            evidence_proofs.append({
                "criterion_key": criterion["criterion_key"],
                "title": item["title"],
                "evidence_class": item["evidence_class"],
                "verification": item["verification"],
                "limitation": item["limitation"],
            })
            if len(evidence_titles) >= 3:
                break

        rows.append({
            **criterion,
            "matched": matched,
            "evidence_status": "supported" if matched else "unknown",
            "evidence_strength": round(strength * 100, 2),
            "evidence_class": strongest["evidence_class"] if strongest else None,
            "verification": strongest["verification"] if strongest else None,
            "evidence_titles": evidence_titles,
            "evidence_proofs": evidence_proofs,
            "limitation": (
                strongest["limitation"]
                if strongest
                else (
                    "No supportable PlaceAI evidence matched this criterion. "
                    "This does not prove the candidate lacks the skill."
                )
            ),
        })

    coverage = 100.0 * matched_weight / total_weight
    evidence_adjusted = 100.0 * weighted_strength / total_weight
    confidence = 100.0 * weighted_strength / matched_weight if matched_weight else 0.0
    required_coverage = (
        100.0 * required_matched_weight / required_weight if required_weight else 100.0
    )
    required_evidence = (
        100.0 * required_weighted_strength / required_weight if required_weight else 100.0
    )
    # Weighted evidence support, not a probability of job performance.
    rolefit = evidence_adjusted
    all_required_met = all(
        row["matched"] and row["evidence_class"] == "independently_assessed"
        for row in rows if row["importance"] == "required"
    )

    return {
        "policy_version": SCORING_POLICY_VERSION,
        "all_required_met": all_required_met,
        "coverage_score": round(coverage, 2),
        "evidence_adjusted_score": round(evidence_adjusted, 2),
        "evidence_confidence_score": round(confidence, 2),
        "required_coverage_score": round(required_coverage, 2),
        "required_evidence_score": round(required_evidence, 2),
        "rolefit_score": round(rolefit, 2),
        "criteria": rows,
        "note": (
            "RoleFit measures weighted evidence support, not proficiency or probability of hiring success. "
            "Ranking reviews independently supported required evidence first, but required evidence is not an automatic hiring gate."
        ),
    }


def ranking_key(item: dict) -> tuple:
    """Stable deterministic sort key for an eligible candidate score."""
    return (
        -int(bool(item.get("all_required_met"))),
        -float(item.get("required_evidence_score") or 0),
        -float(item.get("rolefit_score") or 0),
        -float(item.get("evidence_adjusted_score") or 0),
        str(item.get("student_id") or ""),
    )
