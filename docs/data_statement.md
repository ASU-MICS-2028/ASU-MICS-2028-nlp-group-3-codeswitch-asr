# Data statement

Following Bender and Friedman (2018), "Data Statements for Natural Language Processing".
Numbers we do not have yet are marked **TBD**.

## A. Curation rationale

We need speech that mixes English with Twi and Ga as people speak it in Ghanaian clinics. Only
English–Twi has public mixed speech (KasaSpeech). For Ewe and Ga we train on single-language speech,
and we recorded our own small English–Ga mixed test set. We planned an English–Ewe test set as well
but dropped it for lack of time; the project now focuses on English–Twi and English–Ga. Ewe stays in
the training data and has its own single-language test set.

## B. Speech data

| Dataset | Creators | Language variety | Speech type | Used | Licence |
|---|---|---|---|---|---|
| [KasaSpeech](https://huggingface.co/datasets/ghanaopenai/Ghana_English-Twi_Code-switching_Speech) | KNUST Responsible AI Lab (2026) | English–Twi code-switching (mostly Asante Twi, **TBD** confirm) | Prompted, natural mixing | Train 20,000 clips; test 500; dev 200 (LM weight tuning) | Apache 2.0 |
| [WAXAL](https://huggingface.co/datasets/google/WaxalNLP), Ewe | Google and African partners (2026) | Ewe | Image-prompted natural speech | Train 6,000 clips; test 300 | CC BY 4.0 |
| Financial Inclusion Speech Dataset (FISD), Ga, via [ghanaopenai/ga-multispeaker-speech-text-20k](https://huggingface.co/datasets/ghanaopenai/ga-multispeaker-speech-text-20k) | Ashesi University and Nokwary Technologies (2022); repackaged on Hugging Face by the `ghanaopenai` account | Ga | Read financial-domain prompts | Train 6,000 clips; test 300 | CC BY-NC 4.0 (repackage) |
| Our recordings | Group 3 | English–Ga code-switching | Role-played doctor–patient sentences | Test only: 25 clips, 91.6 s, one speaker | Private, consent-based |

Training set: 31,949 clips; 31,746 kept after dropping clips longer than 30 s or that could not be
decoded. Total training hours: **TBD**.

**Why the Ga source changed.** The original FISD audio on Ashesi's data repository is behind a login,
so we used the Hugging Face repackage of the same recordings. It comes with train and test splits.

**Sentence overlap in Ga.** FISD has only about 130 distinct prompts, each read by many of its roughly
200 speakers, and the train and test splits share sentences (the FISD README says this). A model can
partly memorise these sentences, so our Ga-only test WER is optimistic. Our English–Ga recordings use
sentences the model never saw and are the honest Ga test.

## C. Text data (language tagger and word n-gram LM)

| File | Source | Licence | Notes |
|---|---|---|---|
| `en.txt` | WikiText-2 (Merity et al., 2016) | CC BY-SA | Written English |
| `tw.txt` | WAXAL Akan transcripts | CC BY 4.0 | |
| `ee.txt` | WAXAL Ewe transcripts | CC BY 4.0 | |
| `gaa.txt` | FISD Ga transcripts + 15,000 sentences sampled from [ghananlpcommunity/english-ga-sentence-pairs-400k](https://huggingface.co/datasets/ghananlpcommunity/english-ga-sentence-pairs-400k) (Ghana NLP) | CC BY-NC 4.0 | FISD alone has only ~116 distinct Ga sentences; with them the Ga tagger reached 61.5%, with the extra text 91.2% |
| `mixed_en_tw.txt` | KasaSpeech training transcripts | Apache 2.0 | For the word trigram LM only |

The word trigram LM has a vocabulary of 61,964 words.

## D. Speaker demographics

KasaSpeech, WAXAL and FISD report speaker age and gender in their own documentation: **TBD**
(summarise from metadata). FISD has about 200 speakers.
Our recordings: one volunteer speaker, a relative of a group member (not a group member), who gave verbal consent, confirmed by message. Age range and
gender are reported only with consent (**TBD**).

## E. Speech situation and text characteristics

KasaSpeech is prompted conversational speech. WAXAL Ewe is spontaneous description of images. FISD Ga
is read speech from the finance domain, not health. Our recordings are role-played clinic sentences
(no real patients), read in a quiet room on a phone.

## F. Known limits

- Our English–Ga test set is small (25 clips, one speaker) and comes from one volunteer reading role-played sentences, not a clinic.
- FISD Ga is finance-domain read speech with few distinct sentences, and its test split overlaps its train split.
- Spelling of Twi, Ewe and Ga varies (ɛ/e, ɔ/o); we report strict and loose WER.
- The CC BY-NC 4.0 licences on the Ga audio and Ga text mean our fine-tuned model and tagger can be
  shared for research and teaching only, not used commercially.

## G. Handling

Audio is never committed to GitHub. Our recordings stay in a private group Drive folder and are
deleted after grading.

## Acknowledgements

We thank the KNUST Responsible AI Lab (KasaSpeech), Google and its African partners (WAXAL),
Ashesi University and Nokwary Technologies (Financial Inclusion Speech Dataset), and the Ghana NLP
community (English–Ga sentence pairs), and the `ghanaopenai` Hugging Face account for hosting
KasaSpeech and the FISD Ga repackage.
