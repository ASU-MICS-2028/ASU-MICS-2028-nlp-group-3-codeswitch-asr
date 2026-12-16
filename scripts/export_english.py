"""Write data/text/en.txt: 15,000 English sentences from WikiText-2 (CC BY-SA), text only.

    python scripts/export_english.py
"""
import os
import random
import re

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

path = "datasets/Salesforce/wikitext/wikitext-2-raw-v1/train-00000-of-00001.parquet"
with HfFileSystem().open(path, "rb") as fh:
    rows = pq.ParquetFile(fh).read(columns=["text"]).column("text").to_pylist()

sentences = set()
for row in rows:
    row = row.strip()
    if not row or row.startswith("="):          # skip blanks and headings
        continue
    row = re.sub(r" ?@([-.,])@ ?", r"\1", row)  # WikiText escapes for - . ,
    for s in re.split(r"(?<=[.!?]) +(?=[A-Z])", row):
        if 4 <= len(s.split()) <= 40 and s.isascii():
            sentences.add(s.strip())
os.makedirs("data/text", exist_ok=True)
out = sorted(sentences)
random.Random(0).shuffle(out)
out = out[:15000]
open("data/text/en.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(sentences), "candidates, wrote", len(out))
