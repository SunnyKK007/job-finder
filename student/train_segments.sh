#!/bin/sh
# Train in fresh processes of 80 examples each until the schedule is done (MPS memory grows within one long process).
set -e
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd "$(dirname "$0")/.."
OUT=${1:-student/lora}
mkdir -p "$OUT"
while true; do
  python3 -m student.train --labels eval/goldset/teacher_train.jsonl --out "$OUT" --segment 40 2>&1 | grep -v -i warn | tee "$OUT/segment.log" | grep -E "step|saved|examples|Error" || true
  grep -q "DONE" "$OUT/segment.log" && break
  grep -q "saved" "$OUT/segment.log" || { echo "segment failed"; exit 1; }
done
