# Experiment log

Log every run here: who, when, what changed, where the outputs are, the key numbers.
Add one row per run, newest at the bottom. Report WER as a percentage with one decimal place (e.g. 34.2).

| Date | Who | Run | Data | Settings | GPU / time | WER (KasaSpeech) | WER (Ewe) | WER (Ga) | Notes |
|---|---|---|---|---|---|---|---|---|---|
| **TBD** | **TBD** | smoke test | Kasa 200 | LoRA, 20 steps | L4 / **TBD** | – | – | – | Pipeline runs end to end |
| **TBD** | **TBD** | baseline whisper-small | Kasa test 500, Ewe 300, Ga 300, ours en–ga 25 | zero-shot, beam 5, n-best 5, no_repeat 4, "english" token | L4 / **TBD** | 62.8 | 116.2 | 127.2 | Ewe on 184/300 clips, rerun pending. Ours en–ga 70.4. n-gram rescoring: no gain |
| **TBD** | **TBD** | lora | Kasa 20k + Ewe 6k + Ga 6k (31,746 kept) | r=32, alpha 64, q_proj+v_proj (3.54M, 1.44%), lr 1e-3, warmup 50, batch 32, 1 epoch, 993 steps, bf16 | L4 / ≈40 min (2.4 s/step) | **TBD** (12.3 on first 298 clips) | **TBD** | **TBD** | Train loss 0.607, dev loss 0.435. Checkpoints to Drive every 200 steps after a lost runtime |
| **TBD** | **TBD** | full | same | lr 1e-5, warmup 500, batch 32, 1 epoch, 993 steps, bf16 | L4 / **TBD** | **TBD** | **TBD** | **TBD** | |
