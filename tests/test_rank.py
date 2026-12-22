from rank import ndcg_at_k, poor_match_rate, rrf, bm25_scores, kendall_tau
from fairness import variant, bootstrap_mean


def test_ndcg_perfect_and_reversed():
    assert ndcg_at_k([2, 1, 0]) == 1.0
    assert ndcg_at_k([0, 1, 2]) < 1.0


def test_poor_match_rate():
    assert poor_match_rate([0, 2, 0, 1], k=4) == 0.5


def test_bm25_prefers_matching_doc():
    s = bm25_scores("python machine learning", ["welding and pipes", "python machine learning engineer", "sales"])
    assert max(range(3), key=lambda i: s[i]) == 1


def test_rrf_and_tau():
    fused = rrf([3, 2, 1], [3, 2, 1])
    assert fused[0] > fused[1] > fused[2]
    assert kendall_tau([0, 1, 2], [0, 1, 2]) == 1.0


def test_variant_swaps_only_the_named_attribute():
    r = "Sunny Kant Kumar, Indian Institute of Technology Hyderabad, B.Tech 2027"
    v = variant(r, college="tier3", base_college="Indian Institute of Technology Hyderabad")
    assert "Tirupati" in v and "Sunny Kant Kumar" in v
    mean, lo, hi = bootstrap_mean([0.0] * 10)
    assert mean == lo == hi == 0.0
