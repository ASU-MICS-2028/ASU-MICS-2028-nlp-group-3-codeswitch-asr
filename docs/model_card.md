# Model card: Whisper-small fine-tuned for Ghanaian code-switched speech

Following Mitchell et al. (2019), "Model Cards for Model Reporting". Numbers not yet known are marked **TBD**.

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

| System | KasaSpeech (en–tw) | Ewe | Ga | Ours: en–ga |
|---|---|---|---|---|
| Whisper-small, zero-shot | 62.8 | 116.2* | 127.2 | 70.4 |
| + LoRA fine-tuning | **TBD** (12.3 on first 298 clips) | **TBD** | **TBD** | **TBD** |
| + full fine-tuning | **TBD** | **TBD** | **TBD** | **TBD** |
| + LoRA + n-gram rescoring | **TBD** | **TBD** | **TBD** | **TBD** |

\* Ewe baseline on 184 of 300 clips; rerun pending.

Breakdown (zero-shot baseline):

| Test set | CER | WER English words | WER local words | WER near switch | WER away from switch |
|---|---|---|---|---|---|
| KasaSpeech | 38.2 | 40.4 | 97.0 (Twi) | 75.1 | 49.8 |
| Ours: en–ga | 43.1 | 41.7 | 120.3 (Ga) | 82.2 | 60.7 |
| LoRA, KasaSpeech | **TBD** | **TBD** | **TBD** | **TBD** | **TBD** |
| LoRA, ours en–ga | **TBD** | **TBD** | **TBD** | **TBD** | **TBD** |

n-gram LM rescoring gave no gain on the zero-shot baseline. Its effect after fine-tuning: **TBD**.

## Known weaknesses

- **Ga is the weakest language.** It has the least varied training data (about 130 distinct prompts) and the highest error before fine-tuning.
- **The Ga-only test score is optimistic.** FISD train and test share sentences, so a low Ga WER partly reflects memorised prompts. Our English–Ga recordings are the honest measure, but they are 25 clips from one speaker.
- **Drug names and numbers** are the highest-risk errors in a clinic; the training data contains few of either. Error analysis: **TBD**.
- **Repetition loops:** Whisper can repeat a phrase on hard audio (seen in Prosit 3). We set `no_repeat_ngram_size` 4, which reduces but may not remove this.
- **Errors cluster at switch points:** in the baseline, WER near a language switch is 25 (Twi) and 21 (Ga) points higher than away from it.
- **Spelling:** Twi and Ga spelling varies (ɛ/e, ɔ/o); strict WER counts these as errors.

## Translation coverage

The demo and `scripts/translate.py` produce an English draft from the mixed transcript:

| Language | Model | Licence |
|---|---|---|
| Twi | `facebook/nllb-200-distilled-600M` (`twi_Latn`) | CC BY-NC 4.0 |
| Ewe | `facebook/nllb-200-distilled-600M` (`ewe_Latn`) | CC BY-NC 4.0 |
| Ga | `Helsinki-NLP/opus-mt-gaa-en` (NLLB-200 has no Ga) | Apache 2.0 |

chrF on our English–Ga recordings: **TBD**. Neither model was trained on code-switched input or on
clinical text, so the English draft must be checked against the verbatim transcript.

## Ethical considerations

See the Ethical analysis section of the report:
consent and privacy, unequal performance, clinical harm, spelling and dialect choices, data credit, misuse.
