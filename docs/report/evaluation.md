# Evaluation (draft for the report)

Draft of the evaluation half of "Solution and evaluation". Numbers marked [X] are filled in from
`results/tables.md` (`scripts/make_tables.py`) and the error reports (`scripts/error_analysis.py`).

## Test sets

| Test set | Pair | Clips scored | Role |
|---|---|---|---|
| KasaSpeech test | English–Twi | 500 (random sample, seed 42) | Code-switching seen in training (in-domain) |
| WAXAL Ewe test | Ewe | 300 | Ewe on its own |
| Financial Inclusion Ga test | Ga | 300 | Ga on its own |
| Our recordings | English–Ga | [X] clips, [X] min | Code-switching never seen in training (RQ1) |

KasaSpeech clips flagged as faulty by its creators are removed before sampling. Our recordings are
role-played doctor–patient sentences, used only for testing.

## Metrics

**Word error rate (WER)** is our main metric: (substitutions + deletions + insertions) / reference words,
computed over the whole test set rather than averaged per clip. **Character error rate (CER)** is
reported alongside it, because Twi, Ewe and Ga words are often long and one wrong letter costs a whole
word in WER.

Before scoring, references and outputs go through the same clean-up (`csasr.text.normalize`):
lower case, punctuation and tone marks removed, and the Ghanaian letters ɛ ɔ ɖ ƒ ŋ ʋ ɣ kept. We report two
versions:

- **Strict WER** keeps these letters, so "yɛ" written as "ye" is an error.
- **Loose WER** maps ɛ→e, ɔ→o and so on first. Many Ghanaians type the plain letters, so a loose error is
  a spelling choice rather than a mishearing. The gap between the two shows how much of the error is
  spelling.

**WER per language (RQ3).** The character n-gram tagger labels every reference word as English, Twi,
Ewe or Ga. We align the reference and output words ourselves (Levenshtein alignment) and charge each
substitution or deletion to the reference word it affects, and each insertion to the reference word
before it. Dividing by the number of reference words in each language gives a WER per language.
The tagger labels held-out sentences correctly 94–96% of the time for English, Twi and Ewe, and 91% for
Ga (after we added 15,000 varied Ga sentences to its training text; it was about 50% before), so the
per-language figures rest on reliable labels. Each clip is tagged only with the languages it can
contain (English plus Twi for KasaSpeech, English plus Ga for our recordings).
Reporting only one average would hide a system that does well on English and badly on the local
language (Koenecke et al., 2020).

**WER at switch points (RQ3).** A switch point lies between two neighbouring words with different
language tags. We compare the WER on the word just before and just after each switch with the WER on
all other words.

**Medical words and numbers.** In a clinic, a missed drug name or dose matters more than a missed
filler word. We report recall for a fixed list of [X] medical words and for numbers (digits and number
words): the share that come out exactly right.

**Uncertainty.** Test sets are small, so every WER comes with a 95% bootstrap confidence interval:
we resample whole clips with replacement 1,000 times. To decide whether one system beats another on the
same clips, we use a paired bootstrap test (Koehn, 2004) and call a difference significant when
p < 0.05.

## Results

[Main table from `results/tables.md`: strict WER for each system on each test set.]

[Paragraph per research question, each with the number that answers it:]

- **RQ1 (transfer to unseen pairs):** zero-shot WER [X] on English–Ga vs [X] after fine-tuning
  (p = [X]). Compare with the gain on English–Twi, which was in training: [X] → [X].
- **RQ2 (fine-tuning, LoRA vs full):** LoRA trains 1.4% of the weights and reaches [X] WER against [X]
  for full fine-tuning on KasaSpeech (p = [X]). n-gram rescoring changes WER by [X] points.
- **RQ3 (where errors are):** WER on [local-language] words is [X] against [X] on English words.
  Near switch points WER is [X] against [X] elsewhere.

## Error analysis

[From `results/<system>_<test>_errors.md`. One short paragraph each, with one aligned example:]

1. **Spelling, not hearing:** [X]% of substitutions differ only by ɛ/e or ɔ/o (zero-shot Whisper
   never writes these letters: [X] clips lose all of them).
2. **Local words dropped or anglicised:** most frequent substitutions, e.g. [ref → hyp].
3. **Switch points:** [example with language tags].
4. **Medical words and numbers:** recall [X]% and [X]%; most missed: [X].
5. **Whisper failure modes:** [X] repetition loops (reduced with `--no_repeat 4`), [X] outputs that
   stop early.

## Limits of the measurement

These choices affect the numbers, so we state them:

- **Clips over 30 seconds.** Whisper hears only the first 30 seconds of audio. 78 of the 1,731
  KasaSpeech test clips (4.5%) are longer, up to 41 s. The words after the 30 s mark (about 1.8% of all
  reference words) are counted as deletions for every system. This raises every system's WER by the
  same amount, so the comparisons between systems still hold. [Or: we removed these clips; state which.]
- **Hyphenated words.** KasaSpeech writes Twi-inflected English words with hyphens ("check-i",
  "a-lend-i", "m'a-book-i"). The shared clean-up turns a hyphen into a space, so "check-i" counts as two
  words. 671 of 1,731 test references (39%) contain such words, adding 6.4% to the word count. It also
  creates switch points inside a single word ("a lend i" is tagged Twi, English, English): 606 of the
  11,998 switch points in the KasaSpeech test set (5.1%) come from this. [Keep or change, after the group
  decides; see the pull request.]
- **Repetition loops at switches.** When Whisper repeats a phrase, the inserted words are charged to the
  reference word before them. A loop that starts next to a switch therefore raises the switch-point WER.
  The error analysis lists these clips separately.
- **Digits vs number words.** References write some numbers as digits ("200 cedis") and some as
  words ("three days"). An output that writes the other form counts as an error.
- **Domain.** KasaSpeech covers everyday topics (money, travel, phones), so it holds few medical words
  ([X] in the 500 clips). The medical-word results rest mainly on our own recordings.
- **Spelling of Ga and Ewe.** There is more than one accepted way to write many Ga and Ewe words. Our
  transcribers followed [rule]. The loose WER removes only the letter differences, not other spelling
  differences.
- **Small test set for RQ1.** Our English–Ga set has [X] clips from [X] speakers, so its intervals are
  wide. We report them rather than a single number.
