# Model card: Whisper-small fine-tuned for Ghanaian code-switched speech

Following Mitchell et al. (2019), "Model Cards for Model Reporting". Numbers not yet known are marked **TBD**. Every number is explained in docs/worklog.md.

## Model details

- **Developers:** ICS554 Group 3, Ashesi University (Henry Kofi Brandoh, Henry Olletey, Liza Aikins, Eugene Sewor), December 2026.
- **Base model:** `openai/whisper-small` (244M parameters), encoder–decoder Transformer.
- **Variants:**
  - **LoRA:** rank 32, alpha 64, dropout 0.05, on the attention `q_proj` and `v_proj` layers. 3.54M trainable weights (1.44% of the model). Learning rate 1e-3, 50 warmup steps. Merged into the base weights after training.
  - **Full fine-tuning:** all weights, learning rate 1e-5, 500 warmup steps.
- **Training:** one epoch, batch 32, 993 steps, linear learning-rate decay, bf16, gradient checkpointing. One NVIDIA L4 (24 GB) on Google Colab Pro. Checkpoints to Google Drive every 200 steps so a lost runtime resumes instead of restarting (one runtime was lost during our runs).
- **Language token:** Whisper has no token for Twi, Ewe or Ga, so every clip uses the "english" token and fine-tuning teaches the model the local words.
- **Licence:** research and teaching use only, because the Ga training audio is CC BY-NC 4.0.
- **Code:** `scripts/finetune.py`, `scripts/run_all.sh`.

## Intended use

- Research on code-switched speech recognition for Ghanaian languages.
- Drafting a verbatim transcript of English mixed with Twi or Ga that a person then checks and corrects (see the demo, `app/app.py`).

## Out-of-scope use

- Unsupervised clinical documentation. Every clinical transcript must be reviewed and signed by a clinician.
- Legal records, or any setting where an uncorrected transcript is treated as fact.
- Monitoring or recording people's conversations without their knowledge.
- Ewe–English mixed speech: we did not test it.
- Commercial use (licence of the Ga data).

## Training data

KasaSpeech English–Twi (20,000 clips), WAXAL Ewe (6,000), and Financial Inclusion Ga from the
Hugging Face repackage `ghanaopenai/ga-multispeaker-speech-text-20k` (6,000): 31,949 clips, of which
31,746 were kept after dropping clips over 30 s or that could not be decoded. Dev set: 500 KasaSpeech
validation clips plus 300 WAXAL Ewe validation clips. Details and licences: [data_statement.md](data_statement.md).

## Evaluation setup

| Test set | Clips | What it measures |
|---|---|---|
| KasaSpeech test | 500 | English–Twi mixing (in-domain) |
| KasaSpeech dev | 200 | Only for tuning the LM weights α and β |
| WAXAL Ewe test | 300 | Ewe alone |
| FISD Ga test | 300 | Ga alone (optimistic: shares sentences with training) |
| Our English–Ga recordings | 25 (91.6 s, one speaker) | English–Ga mixing never seen in training |

Decoding: beam 5, top-5 n-best kept for rescoring, `no_repeat_ngram_size` 4, "english" language token.
Metrics: WER and CER; WER on English words vs local-language words (from the character n-gram tagger);
WER near switch points vs away from them; strict and loose (ɛ→e, ɔ→o) WER; with and without
word-trigram LM rescoring. Training metrics (LoRA): train loss 0.607, dev loss 0.435, about 40 min at 2.4 s/step.

## Results

WER in %, lower is better.

| System | KasaSpeech (en–tw) | Ewe | Ga only* | Ours: en–ga |
|---|---|---|---|---|
| Whisper-small, zero-shot | 62.7 [60.4, 65.0] | 115.5 | 127.7 | 70.4 [60.5, 81.2] |
| + n-gram LM rescoring | 61.7 | 109.9 | 119.8 | 67.9 |
| LoRA fine-tuning | 13.3 [11.7, 15.0] | 44.6 | 9.6 | 58.6 [49.1, 69.5] |
| + n-gram LM rescoring | **12.3** | **44.0** | 9.6 | 58.6 |
| Full fine-tuning | 15.4 [13.1, 18.3] | 45.9 | 10.0 | 58.0 [48.2, 69.2] |
| + n-gram LM rescoring | 13.4 | 46.0 | **8.7** | 61.1 |
| LoRA + 10k Ga Bible clips | 16.7 [14.5, 19.2] | 46.4 | 12.4 | 54.9 [44.5, 66.7] |
| + n-gram LM rescoring | 15.6 | 46.1 | 10.4 | **51.2** |

WER in %, lower is better, [95% bootstrap CI]. Test sets: KasaSpeech 500 clips, WAXAL Ewe 300, FISD Ga 300, our English–Ga recordings 25 (one speaker).
\* Optimistic: FISD Ga train and test share the same ~130 prompts. Our English–Ga recordings are the honest Ga test.

Breakdown:

| System, test set | CER | WER English words | WER local words | WER near switch | WER away from switch |
|---|---|---|---|---|---|
| Zero-shot, KasaSpeech | 38.3 | 40.3 | 97.0 (Twi) | 75.0 | 49.8 |
| LoRA, KasaSpeech | 6.5 | 8.6 | 20.4 (Twi) | 14.9 | 11.6 |
| Full, KasaSpeech | 9.1 | 10.0 | 23.5 (Twi) | 17.3 | 13.4 |
| Zero-shot, ours en–ga | 43.0 | 41.7 | 120.3 (Ga) | 82.2 | 60.7 |
| LoRA, ours en–ga | 25.0 | 40.8 | 89.8 (Ga) | 76.7 | 43.8 |
| Full, ours en–ga | 26.3 | 39.8 | 89.8 (Ga) | 76.7 | 42.7 |
| LoRA + Ga Bible, ours en–ga | 23.7 | 38.8 | 83.1 (Ga) | 69.9 | 42.7 |

Paired bootstrap on our English–Ga clips: zero-shot → LoRA −11.7 points (P = 0.995); zero-shot → LoRA + Ga Bible −15.4 (P = 0.996); LoRA → LoRA + Ga Bible −3.7 (P = 0.76, not significant on 25 clips). On KasaSpeech, LoRA beats full fine-tuning (P = 0.999).

n-gram LM rescoring (after fixing the n-best bug, see docs/worklog.md) helps in-domain (KasaSpeech 13.3 → 12.3 for LoRA) and for zero-shot everywhere, but not on the unseen English–Ga pair for fine-tuned models.

## Known weaknesses

- **Ga is the weakest language.** It has the least varied training data (about 130 distinct prompts) and the highest error before fine-tuning.
- **The Ga-only test score is optimistic.** FISD train and test share sentences, so a low Ga WER partly reflects memorised prompts. Our English–Ga recordings are the honest measure, but they are 25 clips from one speaker.
- **Drug names and numbers** are the highest-risk errors in a clinic; the training data contains few of either. Error analysis: **TBD**.
- **Repetition loops:** Whisper can repeat a phrase on hard audio (seen in Prosit 3). We set `no_repeat_ngram_size` 4, which reduces but may not remove this.
- **Errors cluster at switch points:** in the baseline, WER near a language switch is 25 (Twi) and 21 (Ga) points higher than away from it. Fine-tuning nearly closes the gap for Twi (14.9 vs 11.6) but not for Ga (69.9–76.7 vs 42.7).
- **Spelling:** Twi and Ga spelling varies (ɛ/e, ɔ/o); strict WER counts these as errors.

## Translation coverage

The demo and `scripts/translate.py` produce an English draft from the mixed transcript:

| Language | Model | Licence |
|---|---|---|
| Twi | `facebook/nllb-200-distilled-600M` (`twi_Latn`) | CC BY-NC 4.0 |
| Ewe | `facebook/nllb-200-distilled-600M` (`ewe_Latn`) | CC BY-NC 4.0 |
| Ga | `Helsinki-NLP/opus-mt-gaa-en` (NLLB-200 has no Ga) | Apache 2.0 |

chrF on our English–Ga recordings (Ga→English):

| Transcript translated | Whole sentence | Ga spans only (tagger-guided) |
|---|---|---|
| Reference transcript (perfect ASR) | 21.0 | **50.1** |
| Zero-shot output | 14.1 | 37.2 |
| LoRA output | 17.3 | 38.4 |
| Full fine-tuning output | 17.0 | 39.6 |
| LoRA + Ga Bible output | 18.1 | **40.3** |

Copying the input untranslated scores 45.7, so whole-sentence translation is worse than none: OPUS-MT garbles the English half of a mixed sentence. Translating only the Ga stretches found by our tagger fixes this.

Neither model was trained on code-switched input or on clinical text, so the English draft must be checked against the verbatim transcript.

## Ethical considerations

See the Ethical analysis section of the report:
consent and privacy, unequal performance, clinical harm, spelling and dialect choices, data credit, misuse.
