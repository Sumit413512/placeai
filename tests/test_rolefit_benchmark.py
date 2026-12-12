from scripts.benchmark_rolefit import run


def test_heldout_synthetic_rolefit_quality_contract():
    result = run()
    assert result["synthetic_only"] is True
    assert result["roles"] == 3
    assert result["candidates"] == 12
    assert result["criterion_verdict_accuracy"] == 1.0
    assert result["pairwise_ranking_agreement"] == 1.0
    assert result["evidence_attribution_invalid_rate"] == 0.0
    assert result["deterministic_reversal_failures"] == 0
