"""Fine-tune Whisper-small on mixed English-Twi + Ewe + Ga speech, fully or with LoRA.

Adapted from our Prosit 3 script (baselines/whisper_ft/finetune.py).

    python scripts/finetune.py --mode lora --out runs/lora --ga_folder data/fisd_ga
    python scripts/finetune.py --mode full --out runs/full --ga_folder data/fisd_ga
    python scripts/finetune.py --mode lora --out runs/smoke --max_steps 20 --kasa_limit 200   # quick test

Whisper has no language token for Twi, Ewe or Ga, so we keep the "english" token for
every clip (as in Prosit 3) and let fine-tuning teach the model the local words.
The final model (LoRA merged in) is saved to <out>/final.
"""
import argparse
import glob

from datasets import Audio

from transformers import (Seq2SeqTrainer, Seq2SeqTrainingArguments, WhisperForConditionalGeneration,
                          WhisperProcessor)

from csasr.data.sources import kasaspeech, training_mix, waxal

BASE = "openai/whisper-small"
MAX_SECONDS = 30
MAX_LABEL_TOKENS = 448
SETTINGS = {"full": {"lr": 1e-5, "warmup": 500}, "lora": {"lr": 1e-3, "warmup": 50}}


def make_transform(processor):
    def transform(batch):
        arrays = [a["array"] for a in batch["audio"]]
        features = processor.feature_extractor(arrays, sampling_rate=16_000).input_features
        labels = processor.tokenizer(batch["text"]).input_ids
        return {"input_features": features, "labels": labels}
    return transform


class Collator:
    """Stack log-mel inputs; pad labels with -100 so the loss ignores padding."""

    def __init__(self, processor, start_token):
        self.processor, self.start_token = processor, start_token

    def __call__(self, rows):
        inputs = [{"input_features": r["input_features"]} for r in rows]
        labels = [{"input_ids": r["labels"][:MAX_LABEL_TOKENS]} for r in rows]
        batch = self.processor.feature_extractor.pad(inputs, return_tensors="pt")
        padded = self.processor.tokenizer.pad(labels, return_tensors="pt")
        ids = padded["input_ids"].masked_fill(padded["attention_mask"].ne(1), -100)
        if (ids[:, 0] == self.start_token).all():
            ids = ids[:, 1:]
        batch["labels"] = ids
        return batch


def short_enough(ds, workers=8):
    """Drop clips longer than Whisper's 30 s window, and clips that cannot be decoded (a corrupt clip crashes training)."""
    audio = Audio(sampling_rate=16_000)

    def ok(a):
        try:
            return len(audio.decode_example(a)["array"]) <= MAX_SECONDS * 16_000
        except Exception:
            return False

    ds = ds.cast_column("audio", Audio(sampling_rate=16_000, decode=False))
    before = len(ds)
    ds = ds.filter(ok, input_columns=["audio"], num_proc=workers)
    print(f"kept {len(ds)}/{before} clips", flush=True)
    return ds.cast_column("audio", audio)


def main(a):
    processor = WhisperProcessor.from_pretrained(BASE, language="english", task="transcribe")
    model = WhisperForConditionalGeneration.from_pretrained(BASE, attn_implementation="sdpa")
    model.generation_config.language = "english"
    model.generation_config.task = "transcribe"
    model.generation_config.forced_decoder_ids = None

    if a.mode == "lora":
        from peft import LoraConfig, get_peft_model
        model = get_peft_model(model, LoraConfig(r=32, lora_alpha=64, lora_dropout=0.05, bias="none",
                                                 target_modules=["q_proj", "v_proj"]))
        model.print_trainable_parameters()

    train = short_enough(training_mix(a.kasa_limit, a.ewe_limit, a.ga_folder, a.ga_limit, a.ga_more_limit))
    dev = short_enough(kasaspeech("validation", 500))
    try:
        from datasets import concatenate_datasets
        dev = concatenate_datasets([dev, short_enough(waxal("ewe", "validation", 300))])
    except Exception as e:  # dev set still works with KasaSpeech alone
        print("Ewe dev skipped:", e)
    print(f"train clips: {len(train)}, dev clips: {len(dev)}", flush=True)
    train = train.with_transform(make_transform(processor))
    dev = dev.with_transform(make_transform(processor))

    s = SETTINGS[a.mode]
    args = Seq2SeqTrainingArguments(
        output_dir=a.out, per_device_train_batch_size=a.batch, per_device_eval_batch_size=a.batch,
        gradient_accumulation_steps=a.accum, learning_rate=s["lr"], warmup_steps=s["warmup"],
        num_train_epochs=a.epochs, max_steps=a.max_steps, lr_scheduler_type="linear",
        bf16=a.bf16, fp16=not a.bf16, gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        eval_strategy="epoch", save_strategy="steps", save_steps=200, save_total_limit=1, logging_steps=50,
        dataloader_num_workers=a.workers, remove_unused_columns=False, label_names=["labels"], report_to=[])
    trainer = Seq2SeqTrainer(model=model, args=args, train_dataset=train, eval_dataset=dev,
                             data_collator=Collator(processor, model.config.decoder_start_token_id))
    # Checkpoints every 200 steps: a Colab disconnect resumes from the last one instead of starting over.
    trainer.train(resume_from_checkpoint=bool(glob.glob(f"{a.out}/checkpoint-*")))

    if a.mode == "lora":
        model = model.merge_and_unload()
    model.save_pretrained(f"{a.out}/final")
    processor.save_pretrained(f"{a.out}/final")
    print("saved", f"{a.out}/final", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["full", "lora"], required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--ga_folder", default=None, help="local Financial Inclusion Ga folder")
    p.add_argument("--kasa_limit", type=int, default=20000)
    p.add_argument("--ewe_limit", type=int, default=6000)
    p.add_argument("--ga_limit", type=int, default=6000)
    p.add_argument("--ga_more_limit", type=int, default=0, help="extra Ga Bible clips (0 = off)")
    p.add_argument("--epochs", type=float, default=1)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--accum", type=int, default=2)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--max_steps", type=int, default=-1)
    p.add_argument("--bf16", action="store_true", help="use on A100/L4; leave off on T4 (uses fp16)")
    main(p.parse_args())
