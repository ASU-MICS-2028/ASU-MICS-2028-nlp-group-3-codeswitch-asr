# Speech recognition for Ghanaian code-switched speech

**ICS554 Natural Language Processing, Final Project, Group 3 (Ashesi University, Fall 2026)**

Ghanaians often mix English with Twi, Ewe or Ga in one sentence ("Me tirim yɛ me ya since yesterday").
This project fine-tunes Whisper to transcribe such speech exactly as spoken, tags each word with its
language using character n-grams, improves decoding with a word n-gram language model, translates
the transcript into English, and tests it on doctor–patient style sentences.

**Main research question:** can a model trained on English–Twi mixing, plus Ewe and Ga on their own,
handle English–Ewe and English–Ga mixing it was never trained on?

## Team

| Member | Role | Owns |
|---|---|---|
| Henry Kofi Brandoh | Data & Features Lead | Datasets, recordings + consent, character n-gram tagger, data statement |
| Henry Olletey | Modeling Lead | Whisper fine-tuning (LoRA and full), transcription, n-gram LM rescoring |
| Liza Aikins | Baseline & Evaluation Lead | Zero-shot baseline, scoring, per-language and switch-point analysis, error analysis |
| Eugene Sewor | Interface & Deployment Lead | Demo app, translation, user test, model card |

Details and deadlines: [docs/roles.md](docs/roles.md).

## Repository layout

```
src/csasr/
  text.py              normalize() for every reference and output (SHARED CONTRACT)
  data/sources.py      load KasaSpeech, WAXAL Ewe/Akan, Financial Inclusion Ga, our recordings
  data/mix.py          artificial mixed clips (backup test set)
  lid/char_ngram.py    word-level language tagger (character n-grams + Viterbi)
  lm/ngram.py          word trigram language model + n-best rescoring
  eval/metrics.py      WER, CER, WER per language, WER at switch points
scripts/
  finetune.py          Whisper-small, --mode lora | full
  transcribe.py        test-set predictions with top-5 guesses
  export_text.py       text files for the tagger and the LM
  build_lid.py         train + check the tagger
  build_lm.py          train the n-gram LM
  evaluate.py          all scores, with and without the LM
  translate.py         NLLB-200 translation to English + chrF
app/app.py             Gradio demo (microphone -> transcript, tags, translation)
docs/                  roles, recording guide, consent form, data statement, model card, experiment log
tests/                 pytest (no GPU needed)
```

## Run order (Colab or Kaggle, GPU)

```python
!git clone https://github.com/ASU-MICS-2028/nlp-group-3-codeswitch-asr.git
%cd nlp-group-3-codeswitch-asr
!pip install -q -e ".[gpu]"
import os; os.environ["HF_HOME"] = "/content/hf_cache"   # Kaggle: /kaggle/working/hf_cache
!git clone --depth 1 https://github.com/Ashesi-Org/Financial-Inclusion-Speech-Dataset data/fisd   # then point --ga_folder at its Ga folder
```

1. **Smoke test (5 min):** `python scripts/finetune.py --mode lora --out runs/smoke --max_steps 20 --kasa_limit 200`
2. **Baseline:** `python scripts/transcribe.py --model openai/whisper-small --test kasa --limit 500 --out results/base_kasa.jsonl` (repeat with `--test ewe`, and `--test ours`)
3. **Train:** `python scripts/finetune.py --mode lora --out runs/lora --ga_folder data/fisd/<Ga folder> --bf16` (drop `--bf16` on a T4); then `--mode full --out runs/full`
4. **Predict:** `scripts/transcribe.py` with `--model runs/lora/final` on each test set
5. **Text, tagger, LM:** `export_text.py` → add `data/text/en.txt` → `build_lid.py` → `build_lm.py`
6. **Score:** `python scripts/evaluate.py --pred results/lora_kasa.jsonl --lid results/lid.json --lm results/lm.json --out results/lora_kasa_scores.json`
7. **Translate:** `python scripts/translate.py --pred results/lora_ours_ee.jsonl --src ewe_Latn --out results/tr_ee.jsonl --gpu`
8. **Demo:** `MODEL=runs/lora/final python app/app.py`

Log every run in [docs/experiments.md](docs/experiments.md). Run `pytest` before pushing.

## Data and licences

| Data | Licence | Use |
|---|---|---|
| KasaSpeech (KNUST Responsible AI Lab) | Apache 2.0 | Train + test (English–Twi) |
| WAXAL Ewe / Akan (Google and partners) | CC BY 4.0 | Train + test |
| Financial Inclusion Speech Dataset, Ga (Ashesi & Nokwary) | CC BY 4.0 | Train |
| Our recordings (English–Ewe, English–Ga) | Consent forms; not shared | Test only |

Audio is never committed to this repository. See [docs/data_statement.md](docs/data_statement.md).

Research use only. A clinician must review every transcript; see [docs/model_card.md](docs/model_card.md).
