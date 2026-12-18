# Evaluation and error analysis (Liza, for the report)

Ready to paste into the report's "Solution and evaluation" section; cut or rephrase freely.
Every number comes from `docs/worklog.md` and the README results, which come from the shared `CSASR/results` files.

## Evaluation method

**Test sets.** We score four test sets: 500 random KasaSpeech English–Twi test clips (the code-switching
seen in training), 300 WAXAL Ewe and 300 Financial Inclusion Ga test clips (each language on its own), and
our own role-played clinic recordings: 23 English–Twi clips (one speaker) and 25 English–Ga clips (one
speaker, 91.6 s). Both clinic sets use the same sentences, so the trained pair (English–Twi) and the
never-seen pair (English–Ga) can be compared on identical clinical content.

**Metrics.** Our main metric is word error rate (WER): substitutions, deletions and insertions divided by
the number of reference words, over the whole test set. We also report character error rate (CER), because
Twi and Ga words are long and one wrong letter costs a whole word in WER. References and outputs go through
the same clean-up before scoring: lower case, punctuation and tone marks removed, and the letters ɛ, ɔ and
the other Ghanaian letters kept.

**Where the errors are.** Our character n-gram tagger labels each reference word with its language. We
align reference and output words ourselves and charge every error to a reference word, which gives a WER
for English words and for local-language words separately, and a WER for the words just before and after
a language switch compared with all other words. The tagger labels mixed sentences correctly 90.3% of the
time for English–Twi and 91.4% for English–Ga, against gold tags we made ourselves (switch-point F1 0.70
and 0.72), so these breakdowns rest on reasonably reliable labels.

**Uncertainty.** Our test sets are small, so we give 95% bootstrap confidence intervals (1,000 resamples
of whole clips). When we compare two systems on the same clips, we use a paired bootstrap test (Koehn, 2004).

## Results by research question

**RQ1: does mixing learned on English–Twi carry over to English–Ga?** Partly. On the same clinic
sentences, LoRA fine-tuning cuts WER on the trained pair from 76.4% to 35.4%, but on the unseen pair only
from 70.4% to 58.6% (51.2% for the variant trained with extra Ga Bible speech and n-gram rescoring). The
improvement on English–Ga is real (−11.7 points, P = 0.995), but the unseen pair stays about 23 points
behind. Each pair was recorded by a different single speaker, so part of the gap may come from the
speaker rather than the language.

**RQ2: how much does fine-tuning help, and does LoRA match full fine-tuning?** On KasaSpeech, LoRA cuts
WER from 62.7% [60.4, 65.0] to 13.3% [11.7, 15.0], and to 12.3% with n-gram rescoring. Full
fine-tuning reaches 15.4% [13.1, 18.3]. LoRA is significantly better on KasaSpeech (paired test, P =
0.999) and ties on English–Ga (−0.6 points, P = 0.548), while training only 1.44% of the weights. Full
fine-tuning spent half of its single epoch warming up its learning rate, so it is probably under-trained.
n-gram rescoring helps most where the acoustic model is weakest (zero-shot, every test set) and in-domain,
but on English–Ga it is neutral for LoRA and makes full fine-tuning worse (58.0 → 61.1).

**RQ3: where do errors concentrate?** At language switches, and in the local language. Zero-shot Whisper
gets 40.4% of English words wrong on KasaSpeech but 97.0% of Twi words, and 75.1% of the words next to a
switch against 49.8% elsewhere. Fine-tuning almost removes the switch-point gap for Twi (14.8% near a
switch against 11.6% elsewhere) but not for Ga: on English–Ga, LoRA still gets 89.8% of Ga words and 76.7%
of near-switch words wrong, against 43.8% elsewhere.

## Error analysis

**Spelling and word boundaries, not mishearing.** On the clinical English–Twi set, LoRA's CER is 14.4%
while its WER is 35.4%, so most of the remaining word errors are a few wrong letters or a different split
into words. The model adds KasaSpeech's Twi "-i" ending to English verbs ("check-i", "rest-i"), splits
words differently ("dabiara" against "da biara", "Yɛbɛ" against "Yɛ bɛ") and uses other spellings
("koko" for "kɔkɔ"). There is no single agreed way to write many of these words, so WER overstates how
badly the model hears Twi. Writing plain e and o for ɛ and ɔ is a small part of this: only about 3% of
LoRA's substitutions on KasaSpeech differ just by these letters, and the loose WER is only 0.3 points
lower (13.0% against 13.3%). The bigger effects are word splits and the "-i" ending.

**Medical words.** We checked how often 45 clinical words (symptoms, medicines, tests) come out exactly
right. On KasaSpeech, fine-tuning raises this from 59.5% to 97.6% (41 of 42). On our English–Ga clinic
recordings it barely moves: 57.1% zero-shot, 61.9% with LoRA and 52.4% with LoRA plus Ga Bible speech
(21 words, so these figures are rough). What changes is the kind of error. Zero-shot Whisper replaces the
medical word with unrelated English ("paracetamol" → "more", "throat" → "food's"). The fine-tuned models
write what they hear in local-language spelling: "fever" → "fiva" and "feefa", "paracetamol" →
"paracetamɔ", "blood" → "blad" in Ga, and "fever" → "fie va", "malaria" → "Malawia", "swallow" → "suɔ lower"
in Twi. A clinician reading the transcript can often still recognise these words, but our complaint
extractor, which looks for exact words, cannot. Such errors also look like plausible text rather than
obvious mistakes, which is why every transcript must be reviewed and the demo keeps the verbatim
transcript next to the English draft.

**Numbers.** On KasaSpeech, LoRA gets 81.0% of numbers exactly right (68 of 84), up from 69.0% zero-shot.
Of the 16 misses, 13 are the same number in a different form: the reference writes digits and the model
writes words ("30" → "thirty", "50" → "fifty"), or the other way round ("twenty four" → "24", "9:00" →
"9 o'clock"). Three are real errors, and one of them changes a time ("9 pm" → "5 pm"). A time or dose
error is exactly the kind a note cannot afford, so numbers need the clinician's check most. Our clinic
recordings contain only four numbers, too few to measure.

**Whisper's own failure modes.** Zero-shot Whisper writes none of the Ghanaian letters (ɛ, ɔ, ŋ...): in
257 of the 500 KasaSpeech clips and all 300 Ewe clips, the reference contains these letters but the output
has none. It also gets stuck repeating a phrase in 2 KasaSpeech, 8 Ewe and 4 Ga clips. After
fine-tuning, both problems almost disappear: no clip loses all its Ghanaian letters except one to two Ga
clips, and only two Ewe clips still loop. In about 10
KasaSpeech clips, every system stops before the end of the reference, which matches the clips longer than
Whisper's 30-second window.

**Ga words stay hard.** After fine-tuning, English words in the English–Ga clips are still wrong about 40%
of the time, and Ga words about 90%. Part of the English error comes from the references themselves:
misspellings ("heahache") and transcribed hesitations ("err"). Removing hesitations from both sides barely
changes WER (LoRA 58.6 → 60.4), because the model writes a word where the hesitation was. The Ga words are
the real gap: the Ga speech available for training is either about 130 repeated financial prompts or Bible
readings, neither of which sounds like a clinic.

## Limits of the evaluation

- **Small, single-speaker clinic sets** (23 and 25 clips). The intervals are wide (English–Ga zero-shot
  70.4% [60.5, 81.2]), and we do not claim the results hold for all Twi or Ga speakers.
- **The Ga-only score is optimistic** (9.6% WER): the Financial Inclusion Ga training and test splits share
  the same prompts, so part of it is memorisation. Our English–Ga recordings are the fair test.
- **Hyphenated words.** KasaSpeech writes Twi-inflected English with hyphens ("check-i", "a-lend-i"), and our
  clean-up splits them into separate words. 39% of KasaSpeech test references contain such words; splitting
  adds 6.4% to the word count and creates 5.1% of the switch points (inside a single word). This affects all
  systems equally, so comparisons between systems still hold.
- **Long clips.** Whisper hears only the first 30 seconds of a clip, and 4.5% of KasaSpeech test clips are
  longer, so the end of those clips counts as deleted for every system.
- **Gold language tags** for English–Twi were not checked by a native Twi speaker (Henry K, a Ga speaker,
  checked the English–Ga tags).
- **One epoch, one random seed, no hyperparameter search**, so the LoRA–full gap may change with longer
  training.
