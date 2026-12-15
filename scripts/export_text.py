"""Write one-sentence-per-line text files from the training data, for the tagger and the LM.

    python scripts/export_text.py --ga_folder data/fisd_ga --out data/text

Writes:
    data/text/mixed_en_tw.txt  KasaSpeech transcripts (for the language model)
    data/text/tw.txt           WAXAL Akan transcripts
    data/text/ee.txt           WAXAL Ewe transcripts
    data/text/gaa.txt          Financial Inclusion Ga transcripts
English text for the tagger (en.txt) must be added separately: any plain English sentences
(e.g. English Wikipedia lines or our own sentence list). Keep it out of mixed_en_tw.txt.
"""
import argparse
import os

from datasets import load_dataset

from csasr.data.sources import KASA, WAXAL, folder_csv


def write(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        for line in lines:
            line = " ".join(str(line).split())
            if line:
                f.write(line + "\n")
    print("wrote", path, len(lines))


def main(a):
    os.makedirs(a.out, exist_ok=True)
    kasa = load_dataset(KASA, split="train", columns=["transcript"])  # text only, no audio download
    write(os.path.join(a.out, "mixed_en_tw.txt"), kasa["transcript"])
    for cfg, lang in (("aka", "tw"), ("ewe", "ee")):
        try:  # read only the text column, so the audio is not downloaded
            ds = load_dataset(WAXAL, f"{cfg}_asr", split="train", columns=["transcription"])
            col = "transcription"
        except Exception:
            ds = load_dataset(WAXAL, f"{cfg}_asr", split="train")
            col = next(c for c in ("transcription", "text", "transcript", "sentence") if c in ds.column_names)
        write(os.path.join(a.out, f"{lang}.txt"), ds[col])
    if a.ga_folder:
        write(os.path.join(a.out, "gaa.txt"), folder_csv(a.ga_folder, "gaa", "fisd-ga")["text"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ga_folder")
    p.add_argument("--out", default="data/text")
    main(p.parse_args())
