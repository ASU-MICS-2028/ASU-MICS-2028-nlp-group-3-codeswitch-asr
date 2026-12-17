"""Write one-sentence-per-line text files from the training data, for the tagger and the LM.

    python scripts/export_text.py --out data/text
    python scripts/export_text.py --out data/text --ga_folder data/fisd_ga   # once the Ga data is cloned

Writes:
    data/text/mixed_en_tw.txt  KasaSpeech transcripts (for the language model)
    data/text/tw.txt           WAXAL Akan transcripts
    data/text/ee.txt           WAXAL Ewe transcripts
    data/text/gaa.txt          Financial Inclusion Ga transcripts (only with --ga_folder)

If you only have the Ga data.csv (no audio), this writes gaa.txt alone and skips the downloads:

    python scripts/export_text.py --ga_csv path/to/10p/data.csv path/to/90p/data.csv

Laptop-safe: it reads ONLY the text column of each Parquet file straight from Hugging Face,
so the audio is never downloaded (a few MB instead of many GB).
English text for the tagger (en.txt) is added separately; keep it out of mixed_en_tw.txt.
"""
import argparse
import csv
import os
import random

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

# Same dataset names as csasr/data/sources.py (not imported here, so the laptop does not need `datasets`)
KASA = "ghanaopenai/Ghana_English-Twi_Code-switching_Speech"
WAXAL = "google/WaxalNLP"
GA = "ghanaopenai/ga-multispeaker-speech-text-20k"
GA_TEXT = "ghananlpcommunity/english-ga-sentence-pairs-400k"  # varied Ga sentences (CC BY-NC 4.0)

TEXT_COLUMNS = ("transcript", "transcription", "text", "sentence", "Transcription")


def read_text_column(repo, must_contain=(), split="train"):
    """Read the text column of every Parquet file of one split, without the audio."""
    fs = HfFileSystem()
    files = [f for f in fs.glob(f"datasets/{repo}/**/*.parquet")
             if split in f.split("/")[-1] or f"/{split}/" in f]
    files = [f for f in files if all(m in f for m in must_contain)]
    if not files:
        raise FileNotFoundError(f"No {split} Parquet files for {repo} {must_contain}")
    lines = []
    for path in sorted(files):
        with fs.open(path, "rb") as fh:
            pf = pq.ParquetFile(fh)
            col = next(c for c in TEXT_COLUMNS if c in pf.schema_arrow.names)
            lines += pf.read(columns=[col]).column(col).to_pylist()  # text only
    print(f"{repo} {must_contain or ''}: {len(files)} files, {len(lines)} lines")
    return lines


def write(path, lines):
    kept = 0
    with open(path, "w", encoding="utf-8") as f:
        for line in lines:
            line = " ".join(str(line or "").split())
            if line:
                f.write(line + "\n")
                kept += 1
    print("wrote", path, kept)


def read_csv_transcripts(path):
    """Transcripts from a data.csv, without needing the audio files it points to.
    The Financial Inclusion files are tab-separated despite their name."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        tabs = "\t" in f.readline()
        f.seek(0)
        reader = csv.DictReader(f, delimiter="\t" if tabs else ",")
        col = next((c for c in reader.fieldnames or [] if "transcri" in c.lower()), None)
        if col is None:
            raise ValueError(f"No transcription column in {path}: {reader.fieldnames}")
        return [row[col] for row in reader]


def more_ga(n=15000):
    """The Financial Inclusion Ga data has only ~130 distinct sentences: too few for the tagger.
    Add n varied Ga sentences (same size as en.txt)."""
    with HfFileSystem().open(f"datasets/{GA_TEXT}/data/train-00000-of-00001.parquet", "rb") as fh:
        lines = pq.ParquetFile(fh).read(columns=["gaa"]).column("gaa").to_pylist()
    return random.Random(0).sample(lines, n)


def main(a):
    os.makedirs(a.out, exist_ok=True)
    if a.ga_csv:
        lines = [line for path in a.ga_csv for line in read_csv_transcripts(path)]
        write(os.path.join(a.out, "gaa.txt"), lines + more_ga())
        return
    write(os.path.join(a.out, "mixed_en_tw.txt"), read_text_column(KASA))
    for cfg, lang in (("aka", "tw"), ("ewe", "ee")):
        write(os.path.join(a.out, f"{lang}.txt"), read_text_column(WAXAL, (f"ASR/{cfg}/",)))
    if not a.ga_folder:  # Financial Inclusion Ga transcripts from Hugging Face
        write(os.path.join(a.out, "gaa.txt"), read_text_column(GA) + more_ga())
    else:
        from csasr.data.sources import folder_csv  # needs `datasets` (pip install -e ".[gpu]")
        write(os.path.join(a.out, "gaa.txt"), folder_csv(a.ga_folder, "gaa", "fisd-ga")["text"] + more_ga())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ga_folder")
    p.add_argument("--ga_csv", nargs="+", help="Ga data.csv file(s) only, no audio needed")
    p.add_argument("--out", default="data/text")
    main(p.parse_args())
