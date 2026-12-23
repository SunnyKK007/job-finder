"""Run the student on a split and write eval/predictions/student.jsonl.

    python3 -m student.predict --split test --adapter student/lora [--name student]
"""
import argparse
import json
import time
from pathlib import Path

import torch

import snapshot
from student.common import BASE_MODEL, prompt_messages, parse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--adapter", default="student/lora")
    ap.add_argument("--name", default="student")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.float32)
    if args.adapter and Path(args.adapter).exists():
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.to(dev).eval()
    manifest = json.loads(Path("eval/goldset/manifest.json").read_text())
    rows = manifest[args.split][: args.limit or None]
    out_path = Path("eval/predictions") / f"{args.name}.jsonl"
    out_path.parent.mkdir(exist_ok=True)
    t0, n_ok = time.time(), 0
    with out_path.open("w") as fh:
        for k, r in enumerate(rows):
            ids = tok.apply_chat_template(prompt_messages(r["title"], snapshot.text_of(r["text_hash"]) or "", tok),
                                          add_generation_prompt=True, return_tensors="pt").to(dev)
            with torch.no_grad():
                gen = model.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=400, do_sample=False, temperature=None, top_p=None, top_k=None, pad_token_id=tok.eos_token_id)
            lab = parse(tok.decode(gen[0, ids.shape[1]:], skip_special_tokens=True))
            n_ok += lab.pop("parsed")
            lab["id"] = r["id"]
            lab["annotator"] = args.name
            fh.write(json.dumps(lab) + "\n")
            if (k + 1) % 25 == 0:
                print(f"{k + 1}/{len(rows)} ({(time.time() - t0) / (k + 1):.1f}s each)", flush=True)
    sec = (time.time() - t0) / max(1, len(rows))
    print(f"wrote {out_path}: {len(rows)} postings, valid JSON {n_ok}/{len(rows)}, {sec:.1f}s per posting")
    (Path("eval/predictions") / f"{args.name}.timing.json").write_text(json.dumps({"sec_per_posting": sec, "device": dev}))


if __name__ == "__main__":
    main()
