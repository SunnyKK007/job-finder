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
from student.common import BASE_MODEL, prompt_messages, target_json


def examples(labels_path, manifest):
    meta = {r["id"]: r for k in ("train", "dev", "test") for r in manifest.get(k, [])}
    for line in Path(labels_path).read_text().splitlines():
        if not line.strip():
            continue
        lab = json.loads(line)
        r = meta.get(lab["id"])
        if not r:
            continue
        yield prompt_messages(r["title"], snapshot.text_of(r["text_hash"]) or ""), target_json(lab)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", default="student/lora")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--max-len", type=int, default=1536)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--accum", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.float32)
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj"]))
    model.to(dev)
    model.print_trainable_parameters()
    manifest = json.loads(Path("eval/goldset/manifest.json").read_text())
    data = []
    for msgs, target in examples(args.labels, manifest):
        p_ids = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)
        t_ids = tok(target + tok.eos_token, add_special_tokens=False)["input_ids"]
        p_ids = p_ids[: max(64, args.max_len - len(t_ids))]
        ids = (p_ids + t_ids)[: args.max_len]
        labels = ([-100] * len(p_ids) + t_ids)[: args.max_len]
        data.append((ids, labels))
    if args.limit:
        data = data[: args.limit]
    print(f"{len(data)} training examples on {dev}")
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr)
    total = args.epochs * len(data) // args.accum
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 10) * max(0.05, 1 - s / max(1, total)))
    model.train()
    step = 0
    for ep in range(args.epochs):
        random.Random(ep).shuffle(data)
        run = 0.0
        for k, (ids, labels) in enumerate(data):
            x = torch.tensor([ids], device=dev)
            y = torch.tensor([labels], device=dev)
            # Project only the answer positions through the 151k-token output layer: on an 8 GB Mac the full
            # logits tensor for a 1.5k-token prompt does not fit.
            inner = model.base_model.model
            hidden = inner.model(input_ids=x).last_hidden_state[0]
            ans = (y[0] != -100).nonzero().squeeze(-1)
            pos = ans[ans > 0] - 1
            logits = inner.lm_head(hidden[pos]).float()
            loss = torch.nn.functional.cross_entropy(logits, y[0][pos + 1]) / args.accum
            loss.backward()
            run += loss.item() * args.accum
            if (k + 1) % args.accum == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step(); sched.step(); opt.zero_grad(); step += 1
                if step % 5 == 0:
                    print(f"epoch {ep + 1} step {step}/{total} loss {run / args.accum:.4f}", flush=True)
                run = 0.0
        model.save_pretrained(args.out)
    print("saved", args.out)


if __name__ == "__main__":
    main()
