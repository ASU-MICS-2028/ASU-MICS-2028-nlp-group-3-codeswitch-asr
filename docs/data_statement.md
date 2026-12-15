# Data statement

Following Bender and Friedman (2018), "Data Statements for Natural Language Processing". Fill in the
numbers marked TBD once the data is downloaded.

## Curation rationale
We need speech that mixes English with Twi, Ewe and Ga. Only English–Twi has public mixed speech
(KasaSpeech); for Ewe and Ga we use single-language speech for training and record our own small
mixed test sets.

## Datasets

| Dataset | Creators | Language variety | Speech type | Hours used | Licence |
|---|---|---|---|---|---|
| KasaSpeech | KNUST Responsible AI Lab (2026) | English–Twi code-switching (mostly Asante Twi, TBD) | Prompted, natural mixing | TBD | Apache 2.0 |
| WAXAL Ewe | Google and African partners (2026) | Ewe | Image-prompted natural speech | TBD | CC BY 4.0 |
| Financial Inclusion Speech Dataset, Ga | Ashesi University and Nokwary Technologies (2022) | Ga | Financial-domain conversation | TBD | CC BY 4.0 |
| Our recordings | Group 3 | English–Ewe, English–Ga | Role-played doctor–patient sentences | TBD (target 10+ min each) | Private, consent-based |

## Speaker demographics
KasaSpeech and WAXAL report speaker age range and gender (TBD: summarise from metadata).
Our recordings: 2–3 speakers per pair, Ashesi students and contacts; age range and gender reported only with consent.

## Known limits
- Our mixed test sets are small and come from students, not from clinics.
- Financial Inclusion Ga is from the finance domain, not health.
- Spelling of Twi, Ewe and Ga varies (ɛ/e, ɔ/o); we report strict and loose WER.

## Handling
Audio is never committed to GitHub. Our recordings are deleted after grading.
