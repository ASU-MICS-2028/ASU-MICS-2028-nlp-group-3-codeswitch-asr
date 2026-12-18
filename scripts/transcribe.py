"""Transcribe a test set and save the top-N guesses per clip (for n-gram rescoring later).

    python scripts/transcribe.py --model openai/whisper-small --test kasa --out results/baseline_kasa.jsonl
    python scripts/transcribe.py --model runs/lora/final --test kasa --out results/lora_kasa.jsonl
    python scripts/transcribe.py --model runs/lora/final --test ewe --out results/lora_ewe.jsonl
    python scripts/transcribe.py --model runs/lora/final --test ours --ours_folder data/recordings/en-ee ...

Each output line: {"id", "lang", "source", "ref", "hyp", "nbest": [[text, score], ...]}
score = the sequence log-probability Whisper gives that guess.
"""
import argparse
import json
import os

import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor
from transformers.generation import GenerationMixin

from csasr.data.sources import folder_csv, ga, kasaspeech, waxal


def load_test(a):
    if a.test == "kasa":
        return kasaspeech("test", a.limit)
    if a.test == "kasa_dev":  # for tuning the n-gram LM weights (evaluate.py --tune_on)
        return kasaspeech("validation", a.limit)
    if a.test in ("ewe", "aka"):
        return waxal(a.test, "test", a.limit)
    if a.test == "ga":
        return ga("test", a.limit)
    if a.test == "ours":
        return folder_csv(a.ours_folder, a.ours_lang, "ours")
    raise ValueError(a.test)


def decode(model, processor, feats, a):
    """Top-N guesses and scores for a batch. Out of GPU memory (long runaway outputs): split the batch in two."""
    # Plain beam search: WhisperForConditionalGeneration.generate (transformers 5) returns the best beam
    # N times instead of the N best, which left the n-gram LM nothing to re-rank.
    prompt = [model.generation_config.decoder_start_token_id] + [
        t for _, t in processor.get_decoder_prompt_ids(language="english", task="transcribe", no_timestamps=True)]
    try:
        with torch.no_grad():
            out = GenerationMixin.generate(model, input_features=feats,
                                           decoder_input_ids=torch.tensor([prompt] * len(feats), device=feats.device),
                                           num_beams=a.beams, num_return_sequences=a.nbest, max_new_tokens=225,
                                           no_repeat_ngram_size=a.no_repeat, return_dict_in_generate=True,
                                           output_scores=True)
    except torch.OutOfMemoryError:
        if len(feats) == 1:
            raise
        torch.cuda.empty_cache()
        half = len(feats) // 2
        t1, s1 = decode(model, processor, feats[:half], a)
        t2, s2 = decode(model, processor, feats[half:], a)
        return t1 + t2, s1 + s2
    texts = processor.batch_decode(out.sequences, skip_special_tokens=True)
    scores = out.sequences_scores.tolist() if out.sequences_scores is not None else [0.0] * len(texts)
    return texts, scores


def main(a):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = WhisperProcessor.from_pretrained(a.model)
    model = WhisperForConditionalGeneration.from_pretrained(a.model).to(device).eval()
    if device == "cuda":
        model = model.half()
    ds = load_test(a)
    with open(a.out + ".part", "w", encoding="utf-8") as f:  # renamed when complete, so a crash leaves no half file
        for start in range(0, len(ds), a.batch):
            rows = ds[start:start + a.batch]
            arrays = [x["array"] for x in rows["audio"]]
            feats = processor.feature_extractor(arrays, sampling_rate=16_000, return_tensors="pt").input_features
            feats = feats.to(device, dtype=model.dtype)
            texts, scores = decode(model, processor, feats, a)
            for k in range(len(arrays)):
                group = list(zip(texts[k * a.nbest:(k + 1) * a.nbest], scores[k * a.nbest:(k + 1) * a.nbest]))
                f.write(json.dumps({"id": start + k, "lang": rows["lang"][k], "source": rows["source"][k],
                                    "ref": rows["text"][k], "hyp": group[0][0].strip(),
                                    "nbest": [[t.strip(), s] for t, s in group]}, ensure_ascii=False) + "\n")
            print(f"{min(start + a.batch, len(ds))}/{len(ds)}", flush=True)
    os.replace(a.out + ".part", a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--test", choices=["kasa", "kasa_dev", "ewe", "aka", "ga", "ours"], required=True)
    p.add_argument("--ours_folder")
    p.add_argument("--ours_lang", default="en-ee")
    p.add_argument("--out", required=True)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--beams", type=int, default=5)
    p.add_argument("--nbest", type=int, default=5)
    p.add_argument("--no_repeat", type=int, default=0, help="e.g. 4 to curb repetition loops (Prosit 3)")
    main(p.parse_args())
