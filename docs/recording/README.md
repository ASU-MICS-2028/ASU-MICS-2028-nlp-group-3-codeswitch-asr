# Recording our English–Ewe and English–Ga test sets

Goal: at least **10 minutes per language pair**: the 40 sentences in sentences.csv, read by 2–3 speakers each (about 100 recordings).

1. Each speaker reads and signs the [consent form](consent_form.md) first.
2. Give them the sentences in [sentences.csv](sentences.csv). Ask them to say each sentence the way
   they would naturally say it to a doctor or a patient; small changes are fine, but write down
   exactly what they said.
3. Record on a phone in a quiet room, one file per sentence, WAV or M4A.
   Name files `<pair>_<speaker>_<number>.wav`, e.g. `en-ee_s1_001.wav`.
4. Fill in `transcripts.csv` in the same folder as the audio:

   ```
   file_name,transcript,english,speaker,pair
   en-ee_s1_001.wav,<exactly what was said>,<English meaning>,s1,en-ee
   ```

   `english` (the meaning in English) is the reference for the translation score.
5. Store the folder in the group Google Drive (private). **Never push audio to GitHub.**
6. Load for testing: `python scripts/transcribe.py --test ours --ours_folder data/recordings/en-ee --ours_lang en-ee ...`

No real patients: all sentences are role-played. Delete the recordings after grading (see ethics).
