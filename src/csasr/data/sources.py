"""Load every dataset into the same shape: columns audio, text, lang, source.

lang is the language label of the clip: "en-tw" (mixed), "ee" (Ewe), "gaa" (Ga), "en-ee", "en-gaa".

Run on Kaggle / Colab with HF_HOME pointing to a writable folder, e.g.
    import os; os.environ["HF_HOME"] = "/kaggle/working/hf_cache"
(Prosit 3 lesson: the default cache folder on Kaggle is read-only.)
"""
import csv
import glob
import os

from datasets import Audio, Dataset, concatenate_datasets, load_dataset

KASA = "ghanaopenai/Ghana_English-Twi_Code-switching_Speech"
WAXAL = "google/WaxalNLP"
GA = "ghanaopenai/ga-multispeaker-speech-text-20k"  # Financial Inclusion Ga, repackaged on Hugging Face (CC BY-NC 4.0)
GA_MORE = "ghanaopenai/ga-speech-text-parallel-90k"  # Ga Bible readings cut into phrases, ~98k clips, ~20 GB (CC BY-NC 4.0)
SR = 16_000
TEXT_CANDIDATES = ["transcript", "transcription", "text", "sentence", "Transcription"]


def _text_column(ds):
    for name in TEXT_CANDIDATES:
        if name in ds.column_names:
            return name
    raise ValueError(f"No text column found in {ds.column_names}")


def _standard(ds, lang, source):
    """Keep audio + text, add lang/source, resample to 16 kHz, drop empty transcripts."""
    text_col = _text_column(ds)
    ds = ds.rename_column(text_col, "text") if text_col != "text" else ds
    ds = ds.select_columns(["audio", "text"])
    ds = ds.filter(lambda t: bool(t and t.strip()), input_columns=["text"])
    ds = ds.add_column("lang", [lang] * len(ds)).add_column("source", [source] * len(ds))
    return ds.cast_column("audio", Audio(sampling_rate=SR))


def kasaspeech(split, limit=None):
    """English-Twi code-switched speech. split: train | validation | test."""
    ds = load_dataset(KASA, split=split)
    if "error" in ds.column_names:  # rows the creators flagged as problematic
        ds = ds.filter(lambda e: not e, input_columns=["error"])
    if limit:
        ds = ds.shuffle(seed=42).select(range(min(limit, len(ds))))
    return _standard(ds, "en-tw", "kasaspeech")


def waxal(lang, split, limit=None):
    """WAXAL natural speech. lang: 'ewe' or 'aka'. split: train | validation | test."""
    # Read only this split's files: the config also holds ~100 unlabeled shards that take 25 min to download.
    files = f"hf://datasets/{WAXAL}/data/ASR/{lang}/{lang}-{split}-*.parquet"
    ds = load_dataset("parquet", data_files=files, split="train")
    if limit:
        ds = ds.shuffle(seed=42).select(range(min(limit, len(ds))))
    return _standard(ds, {"ewe": "ee", "aka": "tw"}[lang], f"waxal-{lang}")


def ga(split, limit=None):
    """Financial Inclusion Ga speech from Hugging Face. split: train | test."""
    ds = load_dataset(GA, split=split).rename_column("audio_path", "audio")  # holds the audio itself
    if limit:
        ds = ds.shuffle(seed=42).select(range(min(limit, len(ds))))
    return _standard(ds, "gaa", "fisd-ga")


def ga_more(split="train", limit=None):
    """Ga Bible speech (98k short phrases, many distinct sentences). The repo has only a train split."""
    # Read only enough of the 38 shards (~2.6k clips each), spread over the whole Bible, not all 20 GB.
    step = 38 // min(38, -(-limit // 2500)) if limit else 1
    files = [f"hf://datasets/{GA_MORE}/data/{split}-{i:05d}-of-00038-*.parquet" for i in range(0, 38, step)]
    ds = load_dataset("parquet", data_files=files, split="train")
    ds = ds.filter(lambda t: any(c.isalpha() for c in t or ""), input_columns=["text"])  # drop "." / "”." rows
    if limit:
        ds = ds.shuffle(seed=42).select(range(min(limit, len(ds))))
    return _standard(ds, "gaa", "ga-bible")


def folder_csv(folder, lang, source, audio_col=None, text_col=None):
    """Audio files + a CSV of transcripts in a local folder.
    Used for the Financial Inclusion Ga data (clone github.com/Ashesi-Org/Financial-Inclusion-Speech-Dataset)
    and for our own recordings (docs/recording/). Column names are guessed if not given."""
    csv_files = glob.glob(os.path.join(folder, "**", "*.csv"), recursive=True)
    if not csv_files:
        raise FileNotFoundError(f"No CSV in {folder}")
    # Find audio by file name: Financial Inclusion paths start with two folders that do not exist locally.
    by_name = {f: os.path.join(d, f) for d, _, files in os.walk(folder) for f in files}
    paths, texts = [], []
    for path in csv_files:
        with open(path, encoding="utf-8-sig", newline="") as f:
            tabs = "\t" in f.readline()  # Financial Inclusion data.csv files are tab-separated
            f.seek(0)
            rows = list(csv.DictReader(f, delimiter="\t" if tabs else ","))
        if not rows:
            continue
        cols = rows[0].keys()
        a_col = audio_col or next((c for c in cols if any(k in c.lower() for k in ("audio", "file", "path", "wav"))), None)
        t_col = text_col or next((c for c in cols if any(k in c.lower() for k in ("transcri", "text", "sentence"))), None)
        if not a_col or not t_col:
            print(f"skip {path}: columns {list(cols)}")
            continue
        missing = 0
        for r in rows:
            audio = by_name.get(os.path.basename(r[a_col].strip().replace("\\", "/")))
            if audio and (r[t_col] or "").strip():
                paths.append(audio)
                texts.append(r[t_col])
            elif not audio:
                missing += 1
        print(f"{path}: {len(rows) - missing}/{len(rows)} rows have audio")
    ds = Dataset.from_dict({"audio": paths, "text": texts, "lang": [lang] * len(paths),
                            "source": [source] * len(paths)})
    return ds.cast_column("audio", Audio(sampling_rate=SR))


def training_mix(kasa_limit=20000, ewe_limit=6000, ga_folder=None, ga_limit=6000, ga_more_limit=0):
    """The training set: KasaSpeech (mixed) + Ewe + Ga on their own."""
    parts = [kasaspeech("train", kasa_limit), waxal("ewe", "train", ewe_limit)]
    if ga_folder:  # local copy of the Financial Inclusion Ga data
        g = folder_csv(ga_folder, "gaa", "fisd-ga")
        if ga_limit and len(g) > ga_limit:
            g = g.shuffle(seed=42).select(range(ga_limit))
        parts.append(g)
    elif ga_limit:  # same data from Hugging Face
        parts.append(ga("train", ga_limit))
    if ga_more_limit:  # extra Ga: Bible readings
        parts.append(ga_more("train", ga_more_limit))
    return concatenate_datasets(parts).shuffle(seed=42)
