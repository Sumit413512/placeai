import csv
from pathlib import Path

import pytest

from scripts.benchmark_partnership_screening import load_judgments, ranking_metrics


def test_ranking_metrics_expose_cutoff_ties_and_penalize_unfilled_shortlist():
    grades = [3, 0, 2, 0]
    tied = ranking_metrics([90, 80, 80, None], grades, 2)
    assert tied["precision_at_k"] == tied["recall_at_k"] == 0.5
    assert 0 < tied["ndcg_at_k"] < 1
    assert tied["boundary_tie_size"] == 2

    abstained = ranking_metrics([None, None, 85, None], grades, 2)
    assert abstained["ranked"] == abstained["top_k_returned"] == 1
    assert abstained["precision_at_k"] == abstained["recall_at_k"] == 0.5
    assert abstained["boundary_tie_size"] == 0


def test_judgments_require_independent_coverage_for_every_candidate(tmp_path: Path):
    path = tmp_path / "judgments.csv"
    expected = {("job", "A"), ("job", "B")}
    base = [("job", "A", "X", 3), ("job", "A", "Y", 2), ("job", "B", "X", 1)]

    def write(rows):
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(("role_id", "candidate_id", "reviewer_id", "grade"))
            writer.writerows(rows)

    write(base)
    with pytest.raises(ValueError, match="same panel"):
        load_judgments(path, expected)
    write([*base, ("job", "B", "Y", 0)])
    assert load_judgments(path, expected)[("job", "A")] == {"X": 3, "Y": 2}
    write([*base, ("job", "B", "X", 0)])
    with pytest.raises(ValueError, match="unique reviewer IDs"):
        load_judgments(path, expected)
