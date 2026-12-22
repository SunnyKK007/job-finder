from survival import synthetic, evaluate


def test_survival_pipeline_beats_chance_on_synthetic_history():
    df, last = synthetic()
    out = evaluate(df, last)
    assert out["status"] == "ok"
    assert out["c_index_cox"] > 0.6
    assert out["c_index_cox"] >= out["c_index_rule_age45"] - 0.02
