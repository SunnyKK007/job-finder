"""Run the student on a split and write raw predictions plus P(nothing stated) for each posting.

    python3 -m student.predict --split dev --adapter student/lora --name student_dev [--chunk 60]
    python3 -m student.threshold          # choose the empty-answer threshold on dev, write final predictions

The answer's first token decides almost everything: "{}" (nothing stated) or '{"' (fields follow). The two are close
to a coin flip for this small model, so the script records P("{}") and always generates the fields with '{"' forced;
student.threshold then picks the cut-off on dev. --chunk stops after N new postings so a shell loop can restart the
process (MPS memory grows within one process); finished postings are skipped on restart.
"""
import argparse
import json
import time
from pathlib import Path

import torch

import snapshot
from student.common import chat_ids, base_path, prompt_messages, parse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--adapter", default="student/lora")
    ap.add_argument("--name", default="student")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--chunk", type=int, default=0)
    args = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(base_path())
    model = AutoModelForCausalLM.from_pretrained(base_path(), dtype=torch.float32)
    if args.adapter and args.adapter != "none" and Path(args.adapter).exists():
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.to(dev).eval()
    manifest = json.loads(Path("eval/goldset/manifest.json").read_text())
    rows = manifest[args.split][: args.limit or None]
    out_path = Path("eval/predictions") / f"{args.name}.raw.jsonl"
    out_path.parent.mkdir(exist_ok=True)
    done = {json.loads(l)["id"] for l in out_path.read_text().splitlines()} if out_path.exists() else set()
    todo = [r for r in rows if r["id"] not in done][: args.chunk or None]
    snapshot.require_texts(r["text_hash"] for r in rows)
    empty_id = tok.convert_tokens_to_ids(tok.tokenize("{}"))[0]
    start = tok('{"', add_special_tokens=False, return_tensors="pt")["input_ids"].to(dev)
    t0 = time.time()
    with out_path.open("a") as fh:
        for r in todo:
            ids = torch.tensor([chat_ids(tok, prompt_messages(r["title"], snapshot.text_of(r["text_hash"]) or "", tok))],
                               device=dev)
            with torch.no_grad():
                p_empty = float(torch.softmax(model(ids).logits[0, -1].float(), -1)[empty_id])
                full = torch.cat([ids, start], 1)
                gen = model.generate(full, attention_mask=torch.ones_like(full), max_new_tokens=400, do_sample=False,
                                     temperature=None, top_p=None, top_k=None, pad_token_id=tok.eos_token_id)
            raw = '{"' + tok.decode(gen[0, full.shape[1]:], skip_special_tokens=True)
            lab = parse(raw)
            lab.update(id=r["id"], annotator=args.name, p_empty=round(p_empty, 4), raw=raw)
            fh.write(json.dumps(lab) + "\n")
            fh.flush()
            if dev == "mps":
                torch.mps.empty_cache()
    total = len(done) + len(todo)
    sec = (time.time() - t0) / max(1, len(todo))
    print(f"{out_path}: {total}/{len(rows)} postings, {sec:.1f}s each{' DONE' if total >= len(rows) else ''}", flush=True)
    timing = Path("eval/predictions") / f"{args.name}.timing.json"
    if todo:
        timing.write_text(json.dumps({"sec_per_posting": sec, "device": dev}))


if __name__ == "__main__":
    main()
