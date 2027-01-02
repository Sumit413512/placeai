"""Compare partnership screening versions against blinded, job-specific judgments."""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from app.partnership_screening import (
    CONTEXT_EVIDENCE_VERSION,
    EVIDENCE_VERSION,
    ScreeningRubric,
    score_resume,
)


def load_roles(path: Path) -> list[dict]:
    roles = json.loads(path.read_text(encoding="utf-8"))
    if not roles:
        raise ValueError("Include at least one internship role.")
    seen = set()
    for role in roles:
        rubric = ScreeningRubric.model_validate(role["rubric"])
        candidates = role["candidates"]
        if role["role_id"] in seen:
            raise ValueError("Role IDs must be unique.")
        seen.add(role["role_id"])
        if not 1 <= rubric.target_count <= len(candidates):
            raise ValueError("Target shortlist size must fit the candidate pool.")
        if len({candidate["candidate_id"] for candidate in candidates}) != len(candidates):
            raise ValueError("Candidate IDs must be unique within each role.")
    return roles


def candidate_keys(roles: list[dict]) -> set[tuple[str, str]]:
    return {(role["role_id"], candidate["candidate_id"]) for role in roles for candidate in role["candidates"]}


def prepare(roles: list[dict], destination: Path, seed: int) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    packet = []
    for role in roles:
        candidates = list(role["candidates"])
        rng.shuffle(candidates)
        packet.append({
            "role_id": role["role_id"],
            "description": role["description"],
            "rubric": role["rubric"],
            "candidates": [
                {"candidate_id": candidate["candidate_id"], "lines": candidate["lines"]}
                for candidate in candidates
            ],
        })
    (destination / "blind-review.json").write_text(json.dumps(packet, indent=2) + "\n", encoding="utf-8")
    with (destination / "judgments-template.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["role_id", "candidate_id", "reviewer_id", "grade"])
        for role in packet:
            writer.writerows((role["role_id"], candidate["candidate_id"], "", "") for candidate in role["candidates"])


def load_judgments(path: Path, expected: set[tuple[str, str]]) -> dict:
    judgments = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            key = (row["role_id"], row["candidate_id"])
            reviewer = row["reviewer_id"].strip()
            grade = int(row["grade"])
            if key not in expected or not reviewer or not 0 <= grade <= 3 or reviewer in judgments[key]:
                raise ValueError("Each known candidate needs unique reviewer IDs and grades from 0 through 3.")
            judgments[key][reviewer] = grade
    reviewers_by_role = {}
    for key in expected:
        reviewers = set(judgments[key])
        if len(reviewers) < 2 or reviewers != reviewers_by_role.setdefault(key[0], reviewers):
            raise ValueError("Every candidate must be graded by the same panel of at least two reviewers within its role.")
    return judgments


def load_comparator(path: Path, expected: set[tuple[str, str]]) -> dict:
    scores = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            key = (row["role_id"], row["candidate_id"])
            raw = row["score"].strip()
            score = float(raw) if raw else None
            if key not in expected or key in scores or (score is not None and not math.isfinite(score)):
                raise ValueError("Comparator scores must be finite or blank, with exactly one row per candidate.")
            scores[key] = score
    if scores.keys() != expected:
        raise ValueError("Comparator must cover the same role and candidate pairs.")
    return scores


def ranking_metrics(scores: list[float | None], grades: list[float], target: int) -> dict:
    ranked = sorted((i for i, score in enumerate(scores) if score is not None), key=lambda i: -scores[i])
    top = ranked[:target]
    hits = sum(grades[i] >= 2 for i in top)
    relevant = sum(grade >= 2 for grade in grades)

    def discounted_gain(values):
        return sum((2**grade - 1) / math.log2(rank + 2) for rank, grade in enumerate(values))

    ideal = discounted_gain(sorted(grades, reverse=True)[:target])
    # A tied boundary can move a candidate into or out of the reported top K.
    boundary_tie_size = 0
    if len(ranked) > target and scores[ranked[target]] == scores[top[-1]]:
        boundary_tie_size = sum(score == scores[top[-1]] for score in scores)
    return {
        "ranked": len(ranked),
        "top_k_returned": len(top),
        "precision_at_k": hits / target,
        "recall_at_k": hits / relevant if relevant else None,
        "ndcg_at_k": discounted_gain(grades[i] for i in top) / ideal if ideal else None,
        "boundary_tie_size": boundary_tie_size,
    }


def evaluate(roles: list[dict], judgments: dict, comparator: dict | None = None) -> dict:
    reports = []
    for role in roles:
        role_id = role["role_id"]
        rubric = ScreeningRubric.model_validate(role["rubric"])
        candidates = role["candidates"]
        keys = [(role_id, candidate["candidate_id"]) for candidate in candidates]
        grades = [sum(judgments[key].values()) / len(judgments[key]) for key in keys]
        pairs = [pair for key in keys for pair in combinations(judgments[key].values(), 2)]
        runs = {}
        for version in (EVIDENCE_VERSION, CONTEXT_EVIDENCE_VERSION):
            scores = [score_resume(rubric, candidate["lines"], availability=candidate.get("availability", "readable"),
                                   evidence_version=version)["score"] for candidate in candidates]
            # The platform cutoff excludes zero scores from its recommendation.
            runs[version] = ranking_metrics([score if score else None for score in scores], grades, rubric.target_count)
        if comparator is not None:
            runs["comparator"] = ranking_metrics([comparator[key] for key in keys], grades, rubric.target_count)
        reports.append({
            "role_id": role_id,
            "candidates": len(candidates),
            "reviewers": len(judgments[keys[0]]),
            "target_count": rubric.target_count,
            "relevant": sum(grade >= 2 for grade in grades),
            "exact_grade_agreement": sum(a == b for a, b in pairs) / len(pairs),
            "selection_agreement": sum((a >= 2) == (b >= 2) for a, b in pairs) / len(pairs),
            "runs": runs,
        })
    averages = {}
    for strategy in reports[0]["runs"]:
        averages[strategy] = {}
        for metric in ("precision_at_k", "recall_at_k", "ndcg_at_k"):
            values = [
                report["runs"][strategy][metric] for report in reports
                if report["runs"][strategy][metric] is not None
            ]
            averages[strategy][metric] = sum(values) / len(values) if values else None
    return {"roles": reports, "macro_average": averages}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_args = commands.add_parser("prepare")
    prepare_args.add_argument("roles", type=Path)
    prepare_args.add_argument("destination", type=Path)
    prepare_args.add_argument("--seed", type=int, default=42)
    evaluate_args = commands.add_parser("evaluate")
    evaluate_args.add_argument("roles", type=Path)
    evaluate_args.add_argument("judgments", type=Path)
    evaluate_args.add_argument("--comparator", type=Path)
    args = parser.parse_args()
    try:
        roles = load_roles(args.roles)
        if args.command == "prepare":
            prepare(roles, args.destination, args.seed)
        else:
            keys = candidate_keys(roles)
            judgments = load_judgments(args.judgments, keys)
            comparator = load_comparator(args.comparator, keys) if args.comparator else None
            print(json.dumps(evaluate(roles, judgments, comparator), indent=2, allow_nan=False))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
