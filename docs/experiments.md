# Experiment log

Log every run here: who, when, what changed, where the outputs are, the key numbers.
Add one row per run, newest at the bottom. Report WER as a percentage with one decimal place (e.g. 34.2).

| Date | Who | Run | Data | Settings | GPU / time | WER (KasaSpeech) | WER (Ewe) | WER (Ga) | Notes |
|---|---|---|---|---|---|---|---|---|---|
| | | baseline whisper-small | test sets | zero-shot, beams 5 | | | | | |
| | | lora | Kasa 20k + Ewe 6k + Ga 6k | r=32, lr 1e-3, 1 epoch | | | | | |
| | | full | same | lr 1e-5, 1 epoch | | | | | |
