"""LoRA-tune Qwen2.5-0.5B-Instruct to copy the teacher's labels on the train split (never test companies).

    python3 -m student.train --labels eval/goldset/teacher_train.jsonl --out student/lora
Runs on Apple Silicon (MPS) or CPU. Loss is computed on the answer tokens only.
"""
import argparse
import json
import random
from pathlib import Path

import torch

import snapshot
from student.common import chat_ids, BASE_MODEL, base_path, prompt_messages, target_json


def examples(labels_path, manifest, tok=None):
    meta = {r["id"]: r for k in ("train", "dev", "test") for r in manifest.get(k, [])}
    for line in Path(labels_path).read_text().splitlines():
        if not line.strip():
            continue
        lab = json.loads(line)
        r = meta.get(lab["id"])
        if not r:
            continue
        yield prompt_messages(r["title"], snapshot.text_of(r["text_hash"]) or "", tok), target_json(lab)


def build(tok, labels_path, max_len):
    manifest = json.loads(Path("eval/goldset/manifest.json").read_text())
    snapshot.require_texts(r["text_hash"] for k in ("train", "dev", "test") for r in manifest.get(k, []))
    data = []
    for msgs, target in examples(labels_path, manifest, tok):
        p_ids = chat_ids(tok, msgs)
        t_ids = tok(target + tok.eos_token, add_special_tokens=False)["input_ids"]
        if len(p_ids) + len(t_ids) > max_len:  # never cut the prompt (it ends with the answer marker) or the answer
            continue
        data.append((p_ids + t_ids, [-100] * len(p_ids) + t_ids))
    return data


def schedule(data, epochs):
    """The full, fixed order of examples across epochs, so a run can stop and resume at any position."""
    order = []
    for ep in range(epochs):
        idx = list(range(len(data)))
        random.Random(ep).shuffle(idx)
        order += [(ep, i) for i in idx]
    return order


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", default="student/lora")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--max-len", type=int, default=1024)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--accum", type=int, default=8)
    ap.add_argument("--segment", type=int, default=0,
                    help="train this many examples, save state and exit (MPS leaks memory over long runs)")
    ap.add_argument("--limit", type=int, default=0, help="smoke test on the N longest examples")
    args = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, PeftModel, get_peft_model
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    out = Path(args.out)
    state_path = out / "train_state.pt"
    tok = AutoTokenizer.from_pretrained(base_path())
    base = AutoModelForCausalLM.from_pretrained(base_path(), torch_dtype=torch.float32)  # bf16 on MPS gave NaN gradients
    base.gradient_checkpointing_enable()
    base.enable_input_require_grads()
    resume = state_path.exists() and not args.limit
    if resume:
        model = PeftModel.from_pretrained(base, str(out), is_trainable=True)
    else:
        model = get_peft_model(base, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                                target_modules=["q_proj", "k_proj", "v_proj", "o_proj"]))
    model.to(dev)
    data = build(tok, args.labels, args.max_len)
    if args.limit:
        data = sorted(data, key=lambda d: -len(d[0]))[: args.limit]
    order = schedule(data, args.epochs)
    total = len(order) // args.accum
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=args.lr)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 10) * max(0.05, 1 - s / max(1, total)))
    st = {"pos": 0, "step": 0, "skipped": 0, "bad_steps": 0, "losses": []}
    if resume:
        saved = torch.load(state_path, weights_only=False)
        opt.load_state_dict(saved["opt"]); sched.load_state_dict(saved["sched"]); st = saved["st"]
    end = len(order) if not args.segment else min(len(order), st["pos"] + args.segment)
    print(f"{len(data)} examples, positions {st['pos']}..{end} of {len(order)} on {dev}", flush=True)
    model.train()
    inner = model.base_model.model
    run, n = 0.0, 0
    while st["pos"] < end:
        _, i = order[st["pos"]]
        ids, labels = data[i]
        st["pos"] += 1
        x = y = None
        try:
            x = torch.tensor([ids], device=dev)
            y = torch.tensor([labels], device=dev)
            # Project only the answer positions through the 151k-token output layer: the full logits do not fit in 8 GB.
            hidden = inner.model(input_ids=x).last_hidden_state[0]
            ans = (y[0] != -100).nonzero().squeeze(-1)
            pos = ans[ans > 0] - 1
            loss = torch.nn.functional.cross_entropy(inner.lm_head(hidden[pos]).float(), y[0][pos + 1])
            if torch.isfinite(loss):
                (loss / args.accum).backward()
                run += loss.item(); n += 1
            else:
                st["skipped"] += 1
        except RuntimeError as e:
            if "out of memory" not in str(e):
                raise
            st["skipped"] += 1
        finally:
            del x, y
            if dev == "mps":
                torch.mps.empty_cache()
        if st["pos"] % args.accum == 0:
            gn = torch.nn.utils.clip_grad_norm_(params, 1.0)
            if torch.isfinite(gn) and n:
                opt.step(); sched.step(); st["step"] += 1
                st["losses"].append(round(run / n, 4))
                print(f"step {st['step']}/{total} loss {run / n:.4f}", flush=True)
            else:
                st["bad_steps"] += 1
            opt.zero_grad(); run, n = 0.0, 0
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out))
    if not args.limit:
        torch.save({"opt": opt.state_dict(), "sched": sched.state_dict(), "st": st}, state_path)
    done = st["pos"] >= len(order)
    print(f"saved {out} pos {st['pos']}/{len(order)} skipped {st['skipped']} rejected steps {st['bad_steps']}"
          f"{' DONE' if done else ''}", flush=True)


if __name__ == "__main__":
    main()
