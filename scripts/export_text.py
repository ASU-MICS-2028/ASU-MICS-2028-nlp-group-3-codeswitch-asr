"""Write one-sentence-per-line text files from the training data, for the tagger and the LM.

    python scripts/export_text.py --out data/text
    python scripts/export_text.py --out data/text --ga_folder data/fisd_ga   # once the Ga data is cloned

Writes:
    data/text/mixed_en_tw.txt  KasaSpeech transcripts (for the language model)
    data/text/tw.txt           WAXAL Akan transcripts
    data/text/ee.txt           WAXAL Ewe transcripts
    data/text/gaa.txt          Financial Inclusion Ga transcripts (only with --ga_folder)

Laptop-safe: it reads ONLY the text column of each Parquet file straight from Hugging Face,
so the audio is never downloaded (a few MB instead of many GB).
English text for the tagger (en.txt) is added separately; keep it out of mixed_en_tw.txt.
"""
import argparse
import os

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

# Same dataset names as csasr/data/sources.py (not imported here, so the laptop does not need `datasets`)
KASA = "ghanaopenai/Ghana_English-Twi_Code-switching_Speech"
WAXAL = "google/WaxalNLP"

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


def main(a):
    os.makedirs(a.out, exist_ok=True)
    write(os.path.join(a.out, "mixed_en_tw.txt"), read_text_column(KASA))
    for cfg, lang in (("aka", "tw"), ("ewe", "ee")):
        write(os.path.join(a.out, f"{lang}.txt"), read_text_column(WAXAL, (f"{cfg}_asr",)))
    if a.ga_folder:
        from csasr.data.sources import folder_csv  # needs `datasets` (pip install -e ".[gpu]")
        write(os.path.join(a.out, "gaa.txt"), folder_csv(a.ga_folder, "gaa", "fisd-ga")["text"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ga_folder")
    p.add_argument("--out", default="data/text")
    main(p.parse_args())
