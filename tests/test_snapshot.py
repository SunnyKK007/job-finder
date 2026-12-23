import snapshot


def test_same_day_rerun_merges(tmp_path, monkeypatch):
    monkeypatch.setattr(snapshot, "HIST", tmp_path)
    monkeypatch.setattr(snapshot, "TEXTS", tmp_path / "texts")
    big = [{"url": f"https://x.test/{i}", "title": "Engineer", "text": f"posting {i}"} for i in range(50)]
    snapshot.save(big, day="2026-01-01")
    snapshot.save(big[:3], day="2026-01-01")  # a partial rerun on the same day
    assert len(snapshot.load("2026-01-01")) == 50
