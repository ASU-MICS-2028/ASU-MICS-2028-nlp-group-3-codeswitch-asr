# Model card: Whisper-small fine-tuned for Ghanaian code-switched speech

Following Mitchell et al. (2019), "Model Cards for Model Reporting". Fill in TBD after evaluation.

**Model:** openai/whisper-small fine-tuned with LoRA (and fully, for comparison) on KasaSpeech
(English–Twi), WAXAL Ewe and Financial Inclusion Ga.

**Intended use:** research on code-switched speech recognition; drafting transcripts that a person checks.

**Not intended for:** unsupervised clinical documentation, legal records, or monitoring people's
conversations. Every clinical transcript must be reviewed and signed by a clinician.

**Results (test sets):** TBD — WER overall, per language, at switch points; with and without the n-gram LM.

**Known weaknesses:**
- Expected to work better for Twi (most data) than for Ewe and Ga.
- Misheard drug names and numbers are the highest-risk errors.
- Whisper can repeat phrases in loops on hard audio (seen in Prosit 3).
- Ga translation may be unsupported by NLLB-200 (TBD).

**Ethical considerations:** see the Ethical analysis section of the report: consent and privacy,
unequal performance, clinical harm, spelling and dialect choices, data credit, misuse.
