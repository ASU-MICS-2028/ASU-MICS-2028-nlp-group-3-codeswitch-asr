<div align="center">

<img src="docs/assets/banner.gif" alt="Animated process: 1 a patient speaks mixed Twi and English; 2 each spoken word goes into Whisper and drops onto a draft clinical note as text; 3 n-grams tag each word with its language and mark the switch point; 4 an English draft appears for clinician review" width="100%">

# Ghanaian Code-Switched Speech Recognition

**Speech recognition for the way Ghanaian patients and clinicians actually talk: English mixed with Twi, Ewe and Ga in the same sentence.**

ICS554 Natural Language Processing · Final Project · Group 3 · Ashesi University · Fall 2026

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Whisper](https://img.shields.io/badge/model-Whisper--small-412991)
![LoRA](https://img.shields.io/badge/fine--tuning-LoRA%20%7C%20full-0ea5e9)
![n-grams](https://img.shields.io/badge/NLP-character%20%26%20word%20n--grams-22c55e)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![Status](https://img.shields.io/badge/status-in%20progress-f59e0b)

[The problem](#the-problem) ·
[Research questions](#research-questions) ·
[How it works](#how-it-works) ·
[Data](#data) ·
[Evaluation](#evaluation) ·
[Quick start](#quick-start) ·
[Team](#team) ·
[Ethics](#ethics)

</div>

---

## The problem

In clinics, markets and homes across Ghana, people rarely speak one language at a time:

> *"Me tirim yɛ me ya **since yesterday**, and **I have fever**."*
> (My head has been hurting since yesterday, and I have fever.)

This is **code-switching**. Most speech recognition systems are trained on one language at a time, so they mishear or drop the local-language words. A doctor's note built from such a transcript loses exactly the words the patient chose to say in their own language.

Public data exists for **English–Twi** mixing ([KasaSpeech](https://huggingface.co/datasets/ghanaopenai/Ghana_English-Twi_Code-switching_Speech)), but, as far as we found, **none exists for English–Ewe or English–Ga**. This project builds a recogniser for all three pairs and tests whether mixing learned on one pair carries over to the others.

## Research questions

| # | Question |
|---|---|
| **RQ1** (main) | Can a model trained on English–Twi mixing, plus Ewe and Ga on their own, handle **English–Ga mixing it was never trained on**? (Planned English–Ewe recordings were dropped for time.) |
| **RQ2** | How much does fine-tuning improve on Whisper with no extra training, and does **LoRA** come close to **full fine-tuning**? |
| **RQ3** | Where do errors concentrate: in the local-language words, in the English words, or **at the points where speakers switch language**? |

## How it works

```mermaid
flowchart LR
    A["🎙️ Mixed speech<br/>English + Twi / Ewe / Ga"] --> B["Log-mel features<br/>16 kHz, 80 bands"]
    B --> C["Whisper-small<br/>fine-tuned (LoRA / full)"]
    C --> D["Top-5 guesses<br/>(n-best list)"]
    D --> E["Word n-gram LM<br/>rescoring"]
    E --> F["📝 Transcript<br/>exactly as spoken"]
    F --> G["Character n-gram<br/>language tagger"]
    G --> H["🏷️ Language of<br/>each word"]
    F --> I["NLLB-200 / OPUS-MT<br/>translation"]
    I --> J["🇬🇧 English draft<br/>for the clinician"]

    classDef asr fill:#dbeafe,stroke:#3b82f6,color:#1e3a8a
    classDef ngram fill:#dcfce7,stroke:#22c55e,color:#14532d
    classDef out fill:#fef3c7,stroke:#f59e0b,color:#78350f
    class B,C,D asr
    class E,G ngram
    class F,H,J out
```

| Stage | What it does | Code | Course topic |
|---|---|---|---|
| 1. Baseline | Whisper-small with no extra training, to measure how badly current systems fail | `scripts/transcribe.py` | Pretrained Transformers |
| 2. Fine-tuning | Train on KasaSpeech + Ewe + Ga; **LoRA** (1.4% of weights) vs **full** fine-tuning | `scripts/finetune.py` | Transfer learning, PEFT |
| 3. Word n-gram LM | Trigram model re-ranks Whisper's top-5 guesses, preferring real words in likely order | `src/csasr/lm/ngram.py` | **N-gram language models** |
| 4. Language tagging | Character n-grams per language + Viterbi with a switch penalty label each word | `src/csasr/lid/char_ngram.py` | **Character n-grams**, HMM-style decoding |
| 5. Translation | Meta's NLLB-200 (Twi, Ewe) or OPUS-MT (Ga, which NLLB lacks) turns the mixed transcript into English | `scripts/translate.py`, `src/csasr/mt.py` | Machine translation |

<details>
<summary><b>Example: what the output looks like</b></summary>

```text
Audio      : "Me tirim yɛ me ya since yesterday"
Transcript :  me   tirim  yɛ   me   ya │ since  yesterday
Language   :  tw   tw     tw   tw   tw │ en     en
                                       └─ switch point
English    : "My head has been hurting since yesterday"
```

</details>

<details>
<summary><b>How the character n-gram tagger decides</b></summary>

1. Each word is padded (`<yɛ>`) and cut into chunks of 1 to 3 letters: `<`, `y`, `ɛ`, `<y`, `yɛ`, `ɛ>`, `<yɛ`, `yɛ>`.
2. For each language we know how often every chunk appeared in that language's text. Unseen chunks get a small probability (add-k smoothing).
3. The word's score for a language is the sum of the log-probabilities of its chunks. Letters like **ɛ, ɔ** (Twi, Ga) and **ɖ, ƒ, ʋ** (Ewe) are strong clues; **th** and **ing** point to English.
4. Short words are ambiguous (`me` is Twi and English), so a Viterbi search picks the best tag *sequence*, charging a penalty every time the language changes.

</details>

<details>
<summary><b>How n-best rescoring works</b></summary>

Whisper returns its top 5 guesses with a score each. The word trigram model scores how natural each guess is, and we pick

```text
best = argmax  whisper_score + α · lm_logprob + β · number_of_words
```

`α` (how much the language model counts) and `β` (a bonus that stops it preferring short outputs) are tuned on the dev set. Following the Whisper-LM study (de Zuazo et al., 2025), the LM is trained on mixed English–Twi text as well as Twi, Ewe, Ga and English text.

</details>

## Data

| Dataset | Language(s) | Content | Licence | Use |
|---|---|---|---|---|
| [KasaSpeech](https://huggingface.co/datasets/ghanaopenai/Ghana_English-Twi_Code-switching_Speech) (KNUST Responsible AI Lab, 2026) | English–Twi | ~95 h of human-transcribed code-switched speech | Apache 2.0 | Train + test |
| [WAXAL](https://huggingface.co/datasets/google/WaxalNLP) (Google and African partners, 2026) | Ewe, Akan | Image-prompted natural speech | CC BY 4.0 | Train + test |
| [Financial Inclusion Speech Dataset](https://github.com/Ashesi-Org/Financial-Inclusion-Speech-Dataset) (Ashesi & Nokwary, 2022), via its Hugging Face repackage [ga-multispeaker-speech-text-20k](https://huggingface.co/datasets/ghanaopenai/ga-multispeaker-speech-text-20k) | Ga | Read financial-domain prompts (~130 distinct sentences, ~200 speakers) | CC BY-NC 4.0 | Train + test (train and test share sentences, so Ga-only WER is optimistic) |
| **Our recordings** | English–Ga | 25 role-played doctor–patient sentences, one speaker, with consent | Private | **Test only** |

The original Ga audio on Ashesi's repository needs a login, so we load the Hugging Face repackage. We dropped the planned English–Ewe recordings for time; Ewe is still trained on and tested on its own. Text for the tagger and LM: WikiText-2 (English), WAXAL transcripts (Twi, Ewe), FISD transcripts plus 15,000 sentences from [english-ga-sentence-pairs-400k](https://huggingface.co/datasets/ghananlpcommunity/english-ga-sentence-pairs-400k) (Ga). Details: [data statement](docs/data_statement.md).

> **No audio is ever committed to this repository.** Our recordings stay private and are deleted after grading. See the [data statement](docs/data_statement.md) and the [recording guide](docs/recording/README.md).

## Evaluation

| Metric | What it tells us |
|---|---|
| **WER / CER** | Overall word and character error rates: baseline vs LoRA vs full |
| **WER per language** | Errors on English vs Twi vs Ewe vs Ga words (from the tagger) |
| **WER at switch points** | Errors on the words right before and after a language change |
| **Strict vs loose WER** | Loose folds ɛ→e, ɔ→o, so spelling variants are not counted as errors |
| **With vs without the n-gram LM** | How much word context helps |
| **Tagger accuracy** | Word-level language-tagging accuracy on held-out sentences |
| **chrF** | Translation quality against English written by native speakers |
| **User test** | 5–10 people speak naturally into the demo and rate it |

### Results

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

chrF on our English–Ga recordings (Ga→English):

| Transcript translated | Whole sentence | Ga spans only (tagger-guided) |
|---|---|---|
| Reference transcript (perfect ASR) | 21.0 | **50.1** |
| Zero-shot output | 14.1 | 37.2 |
| LoRA output | 17.3 | 38.4 |
| Full fine-tuning output | 17.0 | 39.6 |
| LoRA + Ga Bible output | 18.1 | **40.3** |

Copying the input untranslated scores 45.7, so whole-sentence translation is worse than none: OPUS-MT garbles the English half of a mixed sentence. Translating only the Ga stretches found by our tagger fixes this.

Full breakdown, decisions and references: [docs/worklog.md](docs/worklog.md) and the [model card](docs/model_card.md).

## Quick start

### Run the tests (no GPU, no downloads)

```bash
git clone https://github.com/ASU-MICS-2028/ASU-MICS-2028-nlp-group-3-codeswitch-asr.git
cd ASU-MICS-2028-nlp-group-3-codeswitch-asr
pip install -e ".[dev]"
pytest            # 7 tests: text clean-up, metrics, tagger, n-gram LM, clip mixing
```

### Full pipeline (Colab, GPU)

Group workspace: [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ASU-MICS-2028/ASU-MICS-2028-nlp-group-3-codeswitch-asr/blob/main/notebooks/colab.ipynb) [`notebooks/colab.ipynb`](notebooks/colab.ipynb): setup + one section per role; outputs saved to the shared `CSASR` Drive folder. We ran everything on one NVIDIA L4 (24 GB, bf16) on Colab Pro.

```python
!git clone https://github.com/ASU-MICS-2028/ASU-MICS-2028-nlp-group-3-codeswitch-asr.git
%cd ASU-MICS-2028-nlp-group-3-codeswitch-asr
!pip install -q -e ".[gpu,text]"
import os; os.environ["HF_HOME"] = "/content/hf_cache"     # Kaggle: /kaggle/working/hf_cache
```

All data, Ga included, loads from Hugging Face; no `--ga_folder` is needed. Once `results/lid.json`, `results/lm.json` (steps 6–7) and our English–Ga clips in `data/recordings/en-ga` exist, **`bash scripts/run_all.sh`** runs steps 3–5 and 8 in order (LoRA, baseline, full; predictions and scores on every test set). It checkpoints every 200 steps and skips finished work, so re-running it resumes after a Colab disconnect.

| Step | Command |
|---|---|
| 1. Smoke test (≈5 min) | `python scripts/finetune.py --mode lora --out runs/smoke --max_steps 20 --kasa_limit 200` |
| 2. Baseline | `python scripts/transcribe.py --model openai/whisper-small --test kasa --limit 500 --out results/base_kasa.jsonl` |
| 3. Train LoRA | `python scripts/finetune.py --mode lora --out runs/lora --bf16 --batch 32 --accum 1` |
| 4. Train full | `python scripts/finetune.py --mode full --out runs/full --bf16 --batch 32 --accum 1` |
| 5. Predict | `python scripts/transcribe.py --model runs/lora/final --test kasa --out results/lora_kasa.jsonl` (also `--test ewe`, `--test ga`, `--test ours --ours_folder data/recordings/en-ga --ours_lang en-ga`) |
| 6. Text files | `python scripts/export_text.py` then add `data/text/en.txt` (WikiText-2) |
| 7. Tagger + LM | `python scripts/build_lid.py` and `python scripts/build_lm.py` |
| 8. Score | `python scripts/evaluate.py --pred results/lora_kasa.jsonl --lid results/lid.json --lm results/lm.json --out results/lora_kasa_scores.json` |
| 9. Translate | `python scripts/translate.py --pred results/lora_ours_ga.jsonl --lang gaa --out results/tr_ga.jsonl --gpu` |
| 10. Demo | `MODEL=runs/lora/final python app/app.py` (prints a public Gradio link) |
| 11. Error analysis (no GPU) | `python scripts/error_analysis.py --pred results/lora_kasa.jsonl --lid results/lid.json --compare results/base_kasa.jsonl --out results/lora_kasa_errors.md` |
| 12. Report tables (no GPU) | `python scripts/make_tables.py --results results --out results/tables.md` |

> Use `--bf16` on A100/L4 GPUs; leave it off on a T4. Add `--no_repeat 4` to `transcribe.py` to curb Whisper's repetition loops (seen in Prosit 3).

## Repository layout

```text
ASU-MICS-2028-nlp-group-3-codeswitch-asr/
├── src/csasr/
│   ├── text.py              normalize(): one clean-up for every reference and output (shared contract)
│   ├── data/sources.py      loaders: KasaSpeech, WAXAL, Financial Inclusion Ga (Hugging Face), our recordings
│   ├── data/mix.py          artificial mixed clips (backup test set)
│   ├── lid/char_ngram.py    word-level language tagger (character n-grams + Viterbi)
│   ├── lm/ngram.py          word trigram LM + n-best rescoring
│   ├── eval/metrics.py      WER, CER, WER per language, WER at switch points
│   └── eval/errors.py       error analysis: confusions, spelling variants, medical words, bootstrap intervals
├── scripts/                 finetune · transcribe · export_text · build_lid · build_lm · evaluate · error_analysis · make_tables · translate
├── app/app.py               Gradio demo: microphone → transcript, language tags, translation
├── docs/
│   ├── roles.md             tasks, owners, deadlines
│   ├── recording/           recording guide, consent form, 40 role-played sentences
│   ├── data_statement.md    where the data comes from (Bender & Friedman, 2018)
│   ├── model_card.md        what the model is for and not for (Mitchell et al., 2019)
│   ├── experiments.md       log of every run
│   └── report/evaluation.md draft of the report's evaluation section
└── tests/test_core.py       pytest, no GPU needed
```

## Team

| Member | Role | Owns |
|---|---|---|
| **Henry Kofi Brandoh** | Data & Features Lead | Datasets, recordings and consent, character n-gram tagger, data statement |
| **Henry Olletey** | Modeling Lead | Whisper fine-tuning (LoRA and full), transcription, n-gram LM rescoring |
| **Liza Aikins** | Baseline & Evaluation Lead | Zero-shot baseline, scoring, per-language and switch-point analysis, error analysis |
| **Eugene Sewor** | Interface & Deployment Lead | Demo app, translation, user test, model card |

```mermaid
gantt
    title Plan to Friday 18 December, 11:50 pm
    dateFormat YYYY-MM-DD
    axisFormat %a %d
    section Data
    Downloads + Ga check + recording plan   :a1, 2026-12-15, 1d
    Recordings + transcripts                :a2, 2026-12-15, 2d
    section Model
    Smoke test + baseline                   :b1, 2026-12-15, 1d
    LoRA fine-tune                          :b2, 2026-12-16, 1d
    Full fine-tune + n-gram rescoring       :b3, 2026-12-17, 1d
    section Analysis
    Tagger + scoring                        :c1, 2026-12-16, 1d
    Error + switch-point analysis           :c2, 2026-12-17, 1d
    section Delivery
    Demo + translation + user test          :d1, 2026-12-17, 1d
    Report + repo cleanup                   :d2, 2026-12-18, 1d
```

Full task list: [docs/roles.md](docs/roles.md). Run `pytest` before every push.

## Ethics

This is a research prototype, **not a clinical tool**. Every transcript must be reviewed by a clinician. The report's ethical analysis covers six risks, each with what we do and what remains unsolved:

| Risk | Our response |
|---|---|
| Consent and privacy | Signed consent; role-played sentences only; recordings private and deleted after grading (Ghana Data Protection Act, 2012) |
| Unequal performance across languages | WER reported per language, never only one average (Koenecke et al., 2020; Joshi et al., 2020) |
| Clinical harm and over-trust | Clinician review; error analysis of drug names and numbers |
| Whose spelling and dialect count | Spelling rules stated; strict and loose WER (Blodgett et al., 2020; Bird, 2020) |
| Data ownership and credit | Licences followed; data statement and model card (Bender & Friedman, 2018; Mitchell et al., 2019) |
| Misuse (monitoring conversations) | Research-use release; risk named in the model card (Hovy & Spruit, 2016) |

## Acknowledgements

We build on datasets created by the **KNUST Responsible AI Lab** (KasaSpeech), **Google and its African partners** (WAXAL), and **Ashesi University and Nokwary Technologies** (Financial Inclusion Speech Dataset), and on our own Prosit 3 work on clinical dictation. We thank everyone who recorded speech for our test sets.

<div align="center">
<sub>ICS554 Natural Language Processing · Ashesi University · Group 3 · 2026</sub>
</div>
