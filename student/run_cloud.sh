#!/bin/sh
# Run on a free cloud GPU (Kaggle "GPU T4", or Colab T4) from the unzipped bundle folder:
#   sh student/run_cloud.sh
# Trains the LoRA student, predicts dev and test, picks the empty-answer threshold on dev, scores against silver
# labels, and writes results.zip to download. About 30 to 45 minutes on a T4.
set -e
pip -q uninstall -y torchao 2>/dev/null || true  # old preinstalled torchao makes new peft refuse to load; not used here
pip -q install "peft>=0.12" "transformers>=4.45,<5" accelerate scikit-learn 2>/dev/null
mkdir -p eval/predictions eval/runs
python3 -m student.train --labels eval/goldset/teacher_train.jsonl --out student/lora --epochs 2 --max-len 1024
python3 -m student.predict --split dev --adapter student/lora --name student_dev
python3 -m student.predict --split test --adapter student/lora --name student
python3 -m student.predict --split dev --adapter none --name base_zeroshot_dev
python3 -m student.predict --split test --adapter none --name base_zeroshot
python3 -m student.threshold --prefix student
python3 -m student.threshold --prefix base_zeroshot
python3 -m eval.calibrate student eval/goldset/silver_labels.jsonl || true
python3 -m eval.harness --gold eval/goldset/silver_labels.jsonl | tee eval/runs/summary.txt
python3 - <<'PY'
import zipfile, glob
with zipfile.ZipFile("results.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in glob.glob("eval/predictions/*") + glob.glob("eval/runs/*") + glob.glob("student/lora/*"):
        if not f.endswith("train_state.pt"):
            z.write(f)
print("wrote results.zip")
PY
