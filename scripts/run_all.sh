#!/bin/bash
# Every experiment on one GPU, in order: zero-shot baseline, LoRA, full fine-tuning,
# predictions on every test set, and scores. Needs results/lid.json and results/lm.json
# (build_lid.py, build_lm.py) and our English-Ga clips in data/recordings/en-ga.
#     bash scripts/run_all.sh            # one step failing does not stop the rest
# Re-running skips finished models and predictions (resumes after a Colab disconnect) but re-scores everything.
set -x
B=$(python -c "import torch; print('--bf16' if torch.cuda.is_bf16_supported() else '')")
T="--no_repeat 4 --batch 8"  # 8 clips x 5 beams fits in 24 GB (16 does not)

predict() {  # $1 = model, $2 = name used in results/
  if [ ! -s results/$2_ours_ga.jsonl ]; then
  python scripts/transcribe.py --model "$1" --test kasa --limit 500 $T --out results/$2_kasa.jsonl
  python scripts/transcribe.py --model "$1" --test kasa_dev --limit 200 $T --out results/$2_kasa_dev.jsonl
  python scripts/transcribe.py --model "$1" --test ewe --limit 300 $T --out results/$2_ewe.jsonl
  python scripts/transcribe.py --model "$1" --test ga --limit 300 $T --out results/$2_ga.jsonl
  python scripts/transcribe.py --model "$1" --test ours --ours_folder data/recordings/en-ga --ours_lang en-ga $T \
    --out results/$2_ours_ga.jsonl
  fi
  for t in kasa ewe ga ours_ga; do
    python scripts/evaluate.py --pred results/$2_$t.jsonl --lid results/lid.json --lm results/lm.json \
      --tune_on results/$2_kasa_dev.jsonl --out results/$2_${t}_scores.json > /dev/null
  done
}

# LoRA first: the most important model is saved earliest if the runtime disconnects.
[ -f runs/lora/final/config.json ] || python scripts/finetune.py --mode lora --out runs/lora $B --batch 32 --accum 1 --workers 8
predict runs/lora/final lora
predict openai/whisper-small base
[ -f runs/full/final/config.json ] || python scripts/finetune.py --mode full --out runs/full $B --batch 32 --accum 1 --workers 8
predict runs/full/final full
