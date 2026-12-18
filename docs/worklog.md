# Work log

What we did, why, what informed it, and what came out. Newest results are in the tables; decisions are in time order.
Use this when the report or a reviewer asks "why did you choose X?" or "what is this based on?".
Times are GMT. WER is a percentage. Every number here comes from files in the shared `CSASR/results` folder.

## 1. Decisions and why

| When | Decision | Why / evidence | Informed by |
|---|---|---|---|
| 17 Dec 22:00 | Compute: Colab Pro driven by the Colab CLI, one L4 (24 GB), bf16 | A100/H100/G4 refused for capacity; one GPU per account | — |
| 17 Dec 22:15 | Fix loading of the Financial Inclusion Ga `data.csv` | It is tab-separated and its paths start with two folders that do not exist (FISD README) | FISD README |
| 17 Dec 22:40 | Ga training audio from `ghanaopenai/ga-multispeaker-speech-text-20k` instead of the Ashesi data repository | The original archive needs a login; the HF copy is the same data (its card says so), with train/test splits | Dataset card |
| 17 Dec 22:45 | Load only the needed WAXAL split files | `load_dataset("google/WaxalNLP", "ewe_asr")` also downloads ~100 unlabeled shards (25 min) | Observed |
| 17 Dec 23:05 | Add 15,000 varied Ga sentences to the tagger and LM text | FISD Ga has ~130 distinct prompts (116 after de-duplication), so the tagger had almost no Ga; held-out Ga accuracy rose 61.5% → 91.2% | Cavnar & Trenkle (1994): character n-gram identification needs varied text per language |
| 17 Dec 23:20 | Drop clips that cannot be decoded before training | One corrupt clip crashed training | Observed |
| 17 Dec 23:30 | Decode 8 clips × 5 beams; split the batch and retry on out-of-memory | 16 × 5 beams ran out of memory: zero-shot Whisper often runs to the 225-token limit | Observed; repetition loops also seen in Prosit 3 |
| 17 Dec 23:40 | Test-set sizes: KasaSpeech 500 (+200 dev for LM tuning), Ewe 300, Ga 300, ours 25 | 0.5–0.7 clips/s; the full test sets would not fit before the deadline | — |
| 18 Dec 00:45 | Save models/results straight to Google Drive; checkpoint every 200 steps; resume | The first Colab runtime was reclaimed mid-run and its local disk was lost | Observed |
| 18 Dec 01:10 | LoRA r=32, alpha=64 on q_proj/v_proj, lr 1e-3; full fine-tuning lr 1e-5 | Kept from Prosit 3 / the original plan; LoRA trains 1.44% of weights | Hu et al. (2022) |
| 18 Dec 01:20 | Ga translation with OPUS-MT `Helsinki-NLP/opus-mt-gaa-en` | NLLB-200 has Twi and Ewe but no Ga | NLLB Team (2022); Tiedemann & Thottingal (2020) |
| 18 Dec 02:05 | Bootstrap 95% CIs on every WER; paired bootstrap when comparing systems | The English–Ga test is 25 clips from one speaker | Bisani & Ney (2004); Koehn (2004) |
| 18 Dec 02:10 | Gold language tags for mixed sentences (60 KasaSpeech, 25 English–Ga) | The tagger had only been scored on single-language text | — |
| 18 Dec 03:00 | Decode the n-best with plain beam search (`GenerationMixin.generate`), not Whisper's `generate` | Whisper's `generate` in transformers 5 returned the top beam 5 times (1.0 distinct guesses per clip, identical scores), so LM rescoring had nothing to choose from. Top-1 is unchanged (checked on the same audio), so earlier WERs stand. LM weight grid widened to 0.002–1.0: Whisper's score is per-token (~−0.1…−0.9), the LM's per-sentence (~−50…−150) | Observed; de Zuazo et al. (2025) |
| 18 Dec 03:10 | Translate only the local-language spans found by the tagger, keep English words | Whole-sentence OPUS-MT garbles the English half; on our 25 en–ga references chrF was 21.0 whole-sentence, 45.7 copying the input untranslated, **50.1 span by span** | Observed; Popović (2015) for chrF |
| 18 Dec 03:15 / 07:30 | Second Colab runtime lost (~2.5 h after creation, like the first). Resumed on a new VM from Drive: full fine-tuning had finished (`runs/full/final`) and its KasaSpeech predictions were saved; only the remaining test sets re-ran | Both runtimes lasted ~2.5 h: plan long jobs in resumable chunks | Observed |
| 18 Dec 02:30 | Extra run: LoRA + 10k Ga Bible clips (`ghanaopenai/ga-speech-text-parallel-90k`) | LoRA gets 9.6% on Ga-only (sentences repeated in training) but 90% on Ga words in our new sentences: the model memorised prompts. The Bible set is 94% distinct sentences with zero overlap with our test (exact, 4-gram, char similarity ≤0.61). Still no English–Ga mixed audio in training, so RQ1 stays clean | Agent data review (sec. 3) |

## 2. Literature: what informed which part

| Part of the project | Reference |
|---|---|
| Base model (Whisper-small, weakly supervised multilingual ASR) | Radford et al. (2023), *Robust Speech Recognition via Large-Scale Weak Supervision*, ICML |
| LoRA vs full fine-tuning (RQ2) | Hu et al. (2022), *LoRA: Low-Rank Adaptation of Large Language Models*, ICLR |
| N-gram LM rescoring of Whisper's n-best; train the LM on mixed + monolingual text | de Zuazo et al. (2025), Whisper-LM study (see README); the Tunisian Arabic code-switching study cited in the proposal (full citation: Henry K) |
| Code-switching background | Sitaram et al. (2019), *A Survey of Code-switched Speech and Language Processing*; Winata et al. (2023), *The Decades Progress on Code-Switching Research in NLP*, Findings of ACL |
| Character n-gram language tagger | Cavnar & Trenkle (1994), *N-Gram-Based Text Categorization* |
| Translation | NLLB Team (2022), *No Language Left Behind*; Tiedemann & Thottingal (2020), *OPUS-MT*, EAMT |
| Translation metric chrF | Popović (2015), *chrF: character n-gram F-score for automatic MT evaluation*, WMT |
| Confidence intervals for WER | Bisani & Ney (2004), *Bootstrap estimates for confidence intervals in ASR performance evaluation*, ICASSP |
| Paired significance test between systems | Koehn (2004), *Statistical significance tests for machine translation evaluation*, EMNLP |
| English text for the tagger | Merity et al. (2016), WikiText |
| Per-language reporting, low-resource gap | Koenecke et al. (2020); Joshi et al. (2020) |
| Spelling/dialect choices, loose WER | Blodgett et al. (2020); Bird (2020) |
| Data statement / model card | Bender & Friedman (2018); Mitchell et al. (2019) |
| Misuse | Hovy & Spruit (2016) |

## 3. Datasets considered

| Dataset | Licence | Used? | Notes |
|---|---|---|---|
| KasaSpeech `ghanaopenai/Ghana_English-Twi_Code-switching_Speech` | Apache 2.0 | Train (20k) + test/dev | 50,965 train clips; ~95 h English–Twi mixed |
| WAXAL `google/WaxalNLP` (ewe, aka) | CC BY 4.0 | Ewe train (6k) + test; Akan text for tagger | |
| Financial Inclusion Ga, HF copy `ghanaopenai/ga-multispeaker-speech-text-20k` | CC BY-NC 4.0 | Train (6k) + Ga-only test | ~130 prompts × ~200 speakers; every sampled test sentence is also in train → Ga-only WER is optimistic |
| Ga Bible `ghanaopenai/ga-speech-text-parallel-90k` | CC BY-NC 4.0 | Extra run (10k) | 98k phrase clips (~6.6 s, ~180 h), MMS-aligned Bible readings, few narrators; 94% distinct sentences; no overlap with our test |
| `ghananlpcommunity/english-ga-sentence-pairs-400k` | CC BY-NC 4.0 | 15k Ga sentences for tagger/LM | Parallel text, not code-switched |
| WikiText-2 | CC BY-SA | en.txt for tagger | |
| `cdli/ghanian_ga_standard_speech_v1.0` | CC BY-SA 4.0 | No (gated, manual approval) | 89 h, 81 speakers, speaker/phrase-disjoint splits: request access for future work |
| AfriSpeech-200 `intronhealth/afrispeech-200` | CC BY-NC-SA 4.0 | No (gated; no Ga accent) | Clinical English with Twi/Akan accents: future work |
| `labari-voice/ga-speech-ghana` | Proprietary | No | |
| English–Ga code-switched **speech** | — | None found | Our 25 recordings are, as far as we found, the only English–Ga mixed speech |
| Possible starting models | | Not used (would change the baseline) | `teckedd/gha-whisper-small-twi-en-balanced-v7-lite` (Apache 2.0), `AnanseLabs-Org/whisper-small-ghana-en-v1` (CC BY-NC-SA) |

## 4. Results so far

Test sets: KasaSpeech test 500 clips; our English–Ga recordings 25 clips (1 speaker, 91.6 s); FISD Ga test 300; WAXAL Ewe test 300.

| System | KasaSpeech en–tw | Ours en–ga | Ga only | Ewe only |
|---|---|---|---|---|
| Whisper-small zero-shot | 62.7 [60.4, 65.0] | 70.4 [60.5, 81.2] | 127.7 | 115.5 |
| zero-shot + n-gram LM | 61.7 | 67.9 | 119.8 | 109.9 |
| + LoRA | 13.3 [11.7, 15.0] | **58.6** [49.1, 69.5] | 9.6 | 44.6 |
| **+ LoRA + n-gram LM** | **12.3** | 58.6 | 9.6 | **44.0** |
| + full fine-tuning | 15.4 [13.1, 18.3] | 58.0 [48.2, 69.2] | 10.0 | 45.9 |
| + full + n-gram LM | 13.4 | 61.1 | 8.7 | 46.0 |
| + LoRA + 10k Ga Bible | 16.7 [14.5, 19.2] | **54.9** [44.5, 66.7] | 12.4 | 46.4 |
| + LoRA + 10k Ga Bible + n-gram LM | 15.6 | **51.2** | 10.4 | 46.1 |

[95% bootstrap CI]. Ga-only is optimistic (train/test share sentences). LM weights tuned on KasaSpeech dev: α = 0.02 / 0.01 / 0.005 (zero-shot / LoRA / full), β = 0 / 0.05 / 0.05. Zero-shot and LoRA KasaSpeech WER moved by 0.1 (62.8→62.7, 13.2→13.3) when re-decoded with plain beam search; the re-decoded numbers are used everywhere.

Paired bootstrap (1000 resamples, same clips; `scripts/compare.py`):
- RQ1, ours en–ga: zero-shot → LoRA −11.7 points, P(LoRA better) = 0.995; zero-shot → full −12.3, P = 0.973.
- Extra Ga (Bible) on ours en–ga: LoRA → LoRA + Ga Bible −3.7 points, P = 0.76 (right direction, not significant on 25 clips); zero-shot → LoRA + Ga Bible −15.4, P = 0.996. Ga words 89.8 → 83.1, near switch 76.7 → 69.9. Cost: KasaSpeech 13.3 → 16.7 (it used 16k instead of 20k KasaSpeech clips to keep training time equal) and FISD Ga-only 9.6 → 12.4 (fewer repeated FISD prompts, i.e. less memorisation).
- RQ2, KasaSpeech: P(full better than LoRA) = 0.001, i.e. LoRA is significantly better; ours en–ga: −0.6 points, P = 0.548 (tie).
- LM rescoring (now that the 5-best lists are real) helps in every in-domain case: KasaSpeech zero-shot 62.7 → 61.7, LoRA 13.3 → 12.3, full 15.4 → 13.4; Ewe/Ga zero-shot by 6–8 points. On the unseen pair it helps zero-shot (70.4 → 67.9), is neutral for LoRA, and hurts full (58.0 → 61.1). This matches de Zuazo et al. (2025): n-gram LMs help most where the acoustic model is weakest.

Breakdown (WER on English words / local-language words; near a switch / away from a switch):

| | KasaSpeech | | Ours en–ga | |
|---|---|---|---|---|
| | en / tw | near / away | en / gaa | near / away |
| Zero-shot | 40.4 / 97.0 | 75.1 / 49.8 | 41.7 / 120.3 | 82.2 / 60.7 |
| LoRA | 8.6 / 20.4 | 14.8 / 11.6 | 40.8 / 89.8 | 76.7 / 43.8 |
| Full | 10.0 / 23.5 | 17.3 / 13.4 | 39.8 / 89.8 | 76.7 / 42.7 |
| LoRA + Ga Bible | 10.5 / 26.2 | 18.8 / 14.5 | 38.8 / 83.1 | 69.9 / 42.7 |

95% bootstrap CIs, KasaSpeech (500 clips): zero-shot 62.8 [60.5, 65.1], LoRA 13.2 [11.6, 15.0], full 15.4 [13.1, 18.3].
**RQ2: LoRA (1.44% of weights) is at least as good as full fine-tuning** (CIs overlap; paired test P(full better) = 0.001 on KasaSpeech, tie on ours en–ga). Likely factor: full fine-tuning
spent 500 of its 993 steps warming up to lr 1e-5 in a single epoch, so it is probably under-trained; more epochs could change this.

Other numbers:
- CER: KasaSpeech 38.2 → 6.5; ours en–ga 43.1 → 25.0.
- LoRA training: 993 steps, ~2.4 s/step on the L4, ~40 min; train loss 0.607, dev loss 0.435.
- Tagger, single-language held-out accuracy: en 96.2, tw 94.7, ee 94.3, gaa 91.2.
- Tagger on **mixed** sentences: en–tw 90.3% word accuracy, switch F1 0.70 (60 KasaSpeech sentences); en–ga 91.4%, switch F1 0.72 (25 sentences; gold checked by Henry K, a Ga speaker: 158/162 of the first-pass tags kept, the 4 changes being hesitations inside Ga speech). `switch_penalty` 4.0 helps en–tw (92.3%, F1 0.75) but not en–ga (held out), so we kept 2.0. Gold tags: `docs/gold/`; en–ga gold is private (`data/gold/`). The en–tw gold is not yet checked by a Twi speaker.
- Translation, Ga→English (OPUS-MT) on our recordings, chrF:

  | Input | Whole sentence | Ga spans only (tagger) | No translation (copy) |
  |---|---|---|---|
  | Reference transcript (perfect ASR) | 21.0 | **50.1** | 45.7 |
  | LoRA transcript | 17.3 | **38.4** | – |
  | Zero-shot transcript | 14.1 | 37.2 | – |
  | Full fine-tuning transcript | 17.0 | 39.6 | – |
  | LoRA + Ga Bible transcript | 18.1 | **40.3** | – |

## 4a. Second test set: English–Twi clinical recordings (Liza)

Liza recorded the same role-played clinic sentences in English–Twi (23 clips: patient sentences 1–10 and 12, sentence 3 twice; doctor sentences 15–25; one speaker; private, `data/recordings/en-tw/`). Same sentences as Henry K's English–Ga set, so the two pairs can be compared on identical clinical content.

| Our clinical recordings | Zero-shot WER | LoRA WER | Paired test |
|---|---|---|---|
| English–Twi (trained pair, 23 clips) | 76.4 [62.7, 90.1] | **35.4** [27.7, 43.2] | −41.0 points, P = 1.00 |
| English–Ga (unseen pair, 25 clips) | 70.4 [60.5, 81.2] | 58.6 [49.1, 69.5] | −11.7 points, P = 0.995 |

- English–Twi LoRA breakdown: English words 27.2, Twi words 43.8; near a switch 45.8 vs away 20.0 (zero-shot: Twi words 101.2, near 89.6 vs away 56.9).
- RQ1, sharper: on identical clinical sentences the unseen pair stays ~23 points behind the trained pair after fine-tuning (one speaker per pair, so speaker differences are confounded).
- Domain/speaker shift: LoRA is 13.3 on KasaSpeech but 35.4 on clinical English–Twi from a new speaker.
- n-gram rescoring: no change on this set (35.4).
- Error analysis: CER is 14.4 vs WER 35.4 (space-insensitive CER 15.7), so most remaining errors are spelling and word boundaries: the model writes KasaSpeech's Twi "-i" on English verbs (check-i, rest-i), different splits (dabiara / da biara, Yɛbɛ / Yɛ bɛ), variants (kɔkɔ / koko), plus one reference typo (medecine). Real errors cluster on short English and medical words inside Twi: since -> "I was sent", fever -> "fie va", malaria -> "Malawia", suddenly -> "schedule-i", swallow -> "suɔ lower".
- LoRA + Ga Bible on this set: 46.6 [36.3, 59.5], significantly worse than LoRA (+11.2 points, P(better) = 0.004): the extra Ga data cost Twi accuracy, as on KasaSpeech. So the app's default speech model is **Auto**: LoRA for English–Twi, LoRA + Ga Bible for English–Ga.
- Translation (Twi→English, NLLB-200, chrF): reference transcripts 63.4 whole-sentence vs 50.1 span-wise; LoRA output 55.9 vs 44.9. **The opposite of Ga** (OPUS-MT 21.0 whole vs 50.1 span-wise): NLLB copes with mixed Twi–English input. The app now translates Twi whole and Ga span by span (`csasr/mt.py` WHOLE_SENTENCE).
- Complaint extraction on the 12 patient takes (17 gold complaints): reference transcripts precision 0.89, recall 0.47; LoRA output 1.00 / 0.35; zero-shot 1.00 / 0.29. Liza says more of the complaint in Twi than Henry K did in Ga ("me bɔ wa" cough, "mentumi nna" cannot sleep, "mefeeɛ" vomited), and uses spelling variants of lexicon words (koko for nkoko, yafu for yafunu, wa for ɛwa). We did not tune the lexicon on this set.

## 4b. Key complaint extraction (web app)

Patient sentences of our English–Ga recordings (rows 0–11; 17 gold complaints: symptoms, red flags, medications; gold from the speaker's English meanings, `data/gold/en-ga_complaints.json`, private). Clinical-lexicon engine, `scripts/eval_complaints.py`:

| Transcript used | Precision | Recall | F1 |
|---|---|---|---|
| Reference (perfect recognition) | 1.00 | 0.82 | 0.90 |
| LoRA + Ga Bible output | 1.00 | 0.53 | 0.69 |
| LoRA output | 1.00 | 0.47 | 0.64 |
| Full fine-tuning output | 1.00 | 0.41 | 0.58 |
| Zero-shot output | 1.00 | 0.41 | 0.58 |

The lexicon never invents a complaint; what it misses are complaints said only in Ga (dizzy, vomited, "my child"), and recall follows recognition quality. Two Ga words in the lexicon (musu = stomach, tsofa = medicine) also appear glossed in the test sentences, so Ga recall is optimistic; no further words were taken from the test set. A Claude engine is available behind a settings switch (off unless an API key is set, since it sends transcript text to an external service); it was not evaluated.

## 5. Negative results and caveats (report these honestly)

- **N-gram LM rescoring did not help at first, because of a bug.** The 5-best lists held the same transcript 5 times (see 03:00), so the n-best oracle WER equalled the 1-best WER and tuning picked α = 0. Fixed; full fine-tuning and the extra-Ga run produce real 5-best lists, and base/LoRA n-best are re-generated after them. Result after the fix: rescoring helps in-domain (LoRA KasaSpeech 13.3 → 12.3) and for every zero-shot set, and gives the best English–Ga result (LoRA + Ga Bible 54.9 → 51.2); it hurts full fine-tuning on English–Ga (58.0 → 61.1).
- **Whole-sentence machine translation is worse than no translation** on code-switched input (chrF 21.0 vs 45.7). Translating only the Ga spans fixes this (50.1).
- **Ga-only WER is misleading** (9.6%) because FISD train and test share sentences; our English–Ga sentences show the real Ga gap (90% WER on Ga words).
- **Hesitations are not the problem.** Our English–Ga references transcribe 8 hesitations ("err" ×7, "erhh"); removing them from both sides leaves WER almost unchanged (LoRA 58.6 → 60.4, LoRA + Ga Bible 54.9 → 55.2) because the models write a word where the hesitation was. Strict WER stays the headline; `wer_no_fillers` is reported as a check.
- English words in our English–Ga clips stay at ~41% WER even after fine-tuning. Part of this is the references themselves: misspellings ("heahache") and fillers ("err") that the model writes differently. Error analysis should separate these.
- Small test (25 clips, 1 speaker): every en–ga number needs its CI (`scripts/compare.py`, `scripts/summarize.py`).
- The English–Twi gold tags were made without a native Twi annotator (the English–Ga gold was checked by Henry K).
- One epoch, one seed, no hyperparameter search.

## 6. How to reproduce a number

```bash
bash scripts/run_all.sh                       # everything; skips finished steps
python scripts/summarize.py --out results/summary.md
python scripts/compare.py results/base_ours_ga.jsonl results/lora_ours_ga.jsonl
python scripts/eval_lid_mixed.py --pair en-tw --gold docs/gold/kasa_test60_tags.tsv
python scripts/translate.py --pred results/lora_ours_ga.jsonl --lang gaa --refs data/recordings/en-ga/transcripts.csv --out results/translate_lora_ours_ga.jsonl --gpu
```
