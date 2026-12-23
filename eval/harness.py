"""Run every model's predictions against the frozen gold labels and log one results row per model.

    python3 -m eval.harness                      # all models in eval/predictions/
    python3 -m eval.harness --gold eval/goldset/labels.jsonl --verified-only

Gold labels: JSON lines in the schema of eval/schema.py. Predictions: eval/predictions/<model>.jsonl, same schema, with an
optional "p_ineligible" per posting for calibration. Results go to eval/runs/ and, when mlflow is installed, to MLflow.
"""
import argparse, json, time
from pathlib import Path
import snapshot
from eval import metrics as M
from eval.rules import judge
from eval.schema import FIELDS, INDIA_FIELDS

ROOT = Path(__file__).parent


def read_jsonl(path):
    return {r["id"]: r for r in (json.loads(l) for l in Path(path).read_text().splitlines() if l.strip())}


def texts_for(ids, manifest):
    hashes = {r["id"]: r["text_hash"] for k in ("test", "dev", "train") for r in manifest.get(k, [])}
    return {i: snapshot.text_of(hashes[i]) or "" for i in ids if i in hashes}


def evaluate(gold, pred, profile, texts=None, min_support=40, boot=1000):
    ids = sorted(gold)
    row = {"n": len(ids), "fields": {}}
    for f in FIELDS:
        tp, fp, fn = M.field_counts(gold, pred, f)
        support = tp + fn
        entry = {"f1": round(M.f1(tp, fp, fn), 4), "tp": tp, "fp": fp, "fn": fn, "support": support,
                 "benchmarked": support >= min_support}
        if support >= min_support and boot:
            lo, hi = M.bootstrap(ids, lambda s: M.f1(*M.field_counts({i: gold[i] for i in s},
                                                                      {i: pred.get(i, {}) for i in s}, f)), n=boot)
            entry["ci95"] = [round(lo, 4), round(hi, 4)]
        row["fields"][f] = entry
    gv = {i: judge(gold[i], profile)["overall"] for i in ids}
    pv = {i: judge(pred.get(i, {"fields": {}}), profile)["overall"] for i in ids}
    fdr, miss, n_keep, n_bad = M.drop_rates(gv, pv)
    row.update(false_drop_rate=round(fdr, 4), miss_rate=round(miss, 4), n_truly_keep=n_keep, n_truly_ineligible=n_bad)
    if boot and n_keep:
        lo, hi = M.bootstrap(ids, lambda s: M.drop_rates({i: gv[i] for i in s}, {i: pv[i] for i in s})[0], n=boot)
        row["false_drop_ci95"] = [round(lo, 4), round(hi, 4)]
    probs = [pred[i]["p_ineligible"] for i in ids if i in pred and "p_ineligible" in pred[i]]
    if len(probs) == len(ids):
        y = [int(gv[i] == "ineligible") for i in ids]
        ece, brier = M.calibration(probs, y)
        cov, risk = M.risk_coverage(probs, y, 0.95)
        row.update(ece=round(ece, 4), brier=round(brier, 4), coverage_at_095=round(cov, 4), risk_at_095=round(risk, 4))
    if texts:
        g, n = M.grounding(pred, texts)
        row.update(grounding_precision=None if g is None else round(g, 4), spans=n)
    bench = [v["f1"] for f, v in row["fields"].items() if v["benchmarked"]]
    row["macro_f1_benchmarked"] = round(sum(bench) / len(bench), 4) if bench else None
    row["india_fields_support"] = {f: row["fields"][f]["support"] for f in INDIA_FIELDS}
    return row


def log(model, row, params=None):
    out = ROOT / "runs"
    out.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (out / f"{model}-{stamp}.json").write_text(json.dumps({"model": model, "params": params or {}, **row}, indent=1))
    try:
        import mlflow
        mlflow.set_tracking_uri(f"file:{ROOT / 'mlruns'}")
        mlflow.set_experiment("eligibility")
        with mlflow.start_run(run_name=model):
            mlflow.log_params(params or {})
            for k in ("false_drop_rate", "miss_rate", "macro_f1_benchmarked", "ece", "brier", "grounding_precision"):
                if row.get(k) is not None:
                    mlflow.log_metric(k, row[k])
            for f, v in row["fields"].items():
                mlflow.log_metric(f"f1_{f}", v["f1"])
    except ImportError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", default=str(ROOT / "goldset" / "labels.jsonl"))
    ap.add_argument("--profile", default=str(ROOT / "reference_profile.json"))
    ap.add_argument("--verified-only", action="store_true")
    ap.add_argument("--split", default="test")
    args = ap.parse_args()
    manifest = json.loads((ROOT / "goldset" / "manifest.json").read_text())
    split_ids = {r["id"] for r in manifest[args.split]}
    gold = {i: g for i, g in read_jsonl(args.gold).items() if i in split_ids and (g.get("verified") or not args.verified_only)}
    profile = json.loads(Path(args.profile).read_text())
    texts = texts_for(gold, manifest)
    print(f"Gold: {len(gold)} postings ({'verified only' if args.verified_only else 'all labels'}), split {args.split}")
    print(f"{'model':28} {'false-drop':>10} {'miss':>6} {'macro F1':>9} {'ground':>7}")
    for p in sorted((ROOT / "predictions").glob("*.jsonl")):
        if p.stem.endswith(("_dev", "_train", ".raw")):
            continue
        pred = read_jsonl(p)
        row = evaluate(gold, pred, profile, texts)
        log(p.stem, row, {"gold": Path(args.gold).name, "split": args.split, "verified_only": args.verified_only})
        print(f"{p.stem:28} {row['false_drop_rate']:>10.3f} {row['miss_rate']:>6.3f} "
              f"{(row['macro_f1_benchmarked'] or 0):>9.3f} {(row.get('grounding_precision') or 0):>7.3f}")


if __name__ == "__main__":
    main()
