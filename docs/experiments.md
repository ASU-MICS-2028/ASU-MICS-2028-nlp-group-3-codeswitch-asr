# Experiment log

Log every run here: who, when, what changed, where the outputs are, the key numbers.
Add one row per run, newest at the bottom. Report WER as a percentage with one decimal place (e.g. 34.2).

| Date | Who | Run | Data | Settings | GPU / time | WER KasaSpeech | WER Ewe | WER Ga only | WER ours en–ga | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 17 Dec | Eugene | smoke test | Kasa 200 + Ewe 200 + Ga 200 | LoRA, 20 steps | L4 / ~2 min | – | – | – | – | Pipeline runs end to end |
| 17–18 Dec | Eugene | zero-shot whisper-small | test sets below | beam 5, 5-best, no_repeat 4, "english" token | L4 / ~30 min | 62.7 | 115.5 | 127.7 | 70.4 | + n-gram LM: 61.7 / 109.9 / 119.8 / 67.9 |
| 18 Dec | Eugene (for Henry O) | lora | Kasa 20k + Ewe 6k + Ga 6k (31,746 kept) | r=32, alpha 64, q_proj+v_proj (1.44%), lr 1e-3, warmup 50, batch 32, 1 epoch (993 steps), bf16 | L4 / ~40 min | 13.3 | 44.6 | 9.6 | 58.6 | + LM: **12.3** / 44.0 / 9.6 / 58.6; dev loss 0.435 |
| 18 Dec | Eugene (for Henry O) | full | same | lr 1e-5, warmup 500, batch 32, 1 epoch, bf16 | L4 / ~40 min | 15.4 | 45.9 | 10.0 | 58.0 | + LM: 13.4 / 46.0 / 8.7 / 61.1 |
| 18 Dec | Eugene | lora_gamore | Kasa 16k + Ewe 4k + Ga 4k + Ga Bible 10k | as lora, 1029 steps | L4 / ~45 min | 16.7 | 46.4 | 12.4 | 54.9 | + LM: 15.6 / 46.1 / 10.4 / **51.2** |
| 18 Dec | Eugene | lora_all | Kasa 20k + Ewe 6k + Ga 6k + Ga Bible 10k | as lora, 2 epochs | L4 / stopped | – | – | – | – | Stopped: the Colab runtime was reclaimed three times before step 200 |

Test sets: KasaSpeech test 500 clips, WAXAL Ewe test 300, FISD Ga test 300 (shares prompts with training: optimistic), our English–Ga recordings 25 (1 speaker). Confidence intervals, paired tests and translation scores: [worklog.md](worklog.md).
