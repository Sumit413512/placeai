#!/usr/bin/env python3
"""Run the held-out synthetic RoleFit quality benchmark without network or candidate data."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import rolefit_engine  # noqa: E402


FIXTURE = ROOT / "tests/fixtures/rolefit_benchmark_v1.json"


def run() -> dict:
    benchmark = json.loads(FIXTURE.read_text(encoding="utf-8"))
    verdict_total = verdict_correct = pair_total = pair_correct = 0
    attribution_total = attribution_invalid = deterministic_failures = 0
    role_results = []
    for role in benchmark["roles"]:
        scored = []
        for candidate in role["candidates"]:
            score = rolefit_engine.score_candidate(role["criteria"], candidate["evidence"])
            score["student_id"] = candidate["id"]
            actual_matches = [row["matched"] for row in score["criteria"]]
            verdict_total += len(actual_matches)
            verdict_correct += sum(
                actual == expected
                for actual, expected in zip(actual_matches, candidate["expected_matches"], strict=True)
            )
            source_titles = {item["title"] for item in candidate["evidence"]}
            for row in score["criteria"]:
                for title in row["evidence_titles"]:
                    attribution_total += 1
                    attribution_invalid += title not in source_titles
            reversed_score = rolefit_engine.score_candidate(role["criteria"], list(reversed(candidate["evidence"])))
            deterministic_failures += reversed_score != {key: value for key, value in score.items() if key != "student_id"}
            scored.append(score)

        actual_order = [item["student_id"] for item in sorted(scored, key=rolefit_engine.ranking_key)]
        expected_order = role["expected_order"]
        actual_position = {candidate_id: index for index, candidate_id in enumerate(actual_order)}
        for left_index, left in enumerate(expected_order):
            for right in expected_order[left_index + 1:]:
                pair_total += 1
                pair_correct += actual_position[left] < actual_position[right]
        role_results.append({"role_id": role["id"], "expected_order": expected_order, "actual_order": actual_order})

    return {
        "benchmark_version": benchmark["benchmark_version"],
        "policy_version": rolefit_engine.SCORING_POLICY_VERSION,
        "synthetic_only": True,
        "roles": len(benchmark["roles"]),
        "candidates": sum(len(role["candidates"]) for role in benchmark["roles"]),
        "criterion_verdict_accuracy": round(verdict_correct / verdict_total, 4),
        "pairwise_ranking_agreement": round(pair_correct / pair_total, 4),
        "evidence_attribution_invalid_rate": round(attribution_invalid / max(attribution_total, 1), 4),
        "deterministic_reversal_failures": deterministic_failures,
        "role_results": role_results,
        "limitations": [
            "Fictional, manually labelled fixtures cannot establish real-world hiring accuracy.",
            "The benchmark tests policy behavior and evidence traceability, not job performance prediction.",
            "A consented held-out pilot with independent human labels is required before accuracy claims.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
