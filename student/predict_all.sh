#!/bin/sh
# Predict dev and test in restartable chunks (MPS memory grows within one process).
set -e
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd "$(dirname "$0")/.."
ADAPTER=${1:-student/lora}; PREFIX=${2:-student}
for split in dev test; do
  name=$PREFIX; [ "$split" = dev ] && name="${PREFIX}_dev"
  until python3 -m student.predict --split $split --adapter "$ADAPTER" --name "$name" --chunk 60 2>&1 | grep -E "postings|Error" | tee /dev/stderr | grep -q DONE; do
    sleep 2
  done
done
