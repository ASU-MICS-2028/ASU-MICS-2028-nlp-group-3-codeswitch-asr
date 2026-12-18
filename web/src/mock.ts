// Dev-only fake backend, loaded when VITE_MOCK=1 (`npm run dev:mock`).
import type { Insights, Result, ServerSettings } from "./api";

const settings: ServerSettings = {
  engines: [
    { id: "lexicon", name: "Clinical lexicon", description: "Runs on this server. Every item points to the patient's own words.", available: true, external: false, reason: null },
    { id: "claude", name: "Claude", description: "LLM summary of the complaint. Sends the transcript text to Anthropic.", available: false, external: true, reason: "Set ANTHROPIC_API_KEY on the server" },
  ],
  pairs: [
    { id: "en-tw", name: "English + Twi" },
    { id: "en-ga", name: "English + Ga" },
  ],
  model: "runs/lora/final",
  device: "mps",
  default_engine: "lexicon",
  models: [
    { id: "lora", name: "LoRA fine-tuned", description: "Whisper-small + LoRA on English–Twi, Ewe, Ga", available: true, reason: null, offline: { kasa: 13.3, ours_ga: 58.6 } },
    { id: "base", name: "Whisper-small (zero-shot)", description: "No fine-tuning", available: true, reason: null, offline: { kasa: 62.7, ours_ga: 70.4 } },
    { id: "lora_gamore", name: "LoRA + extra Ga", description: "LoRA with extra Ga training data", available: false, reason: "Model files not on this server", offline: { kasa: 16.7, ours_ga: 54.9 } },
  ],
  default_model: "lora",
};

const insights: Insights = {
  total_sessions: 7,
  corrected_sessions: 4,
  since: "2026-12-18T14:00:00Z",
  models: [
    { model_id: "lora", pair: "en-ga", sessions: 3, corrected: 2, wer: 0.412, cer: 0.21, wer_by_language: { en: 0.3, gaa: 0.8 }, switch: { near: 0.7, away: 0.4 }, edit_rate: 0.67, complaints: { correct: 5, wrong: 1, missed: 2, precision: 0.83, recall: 0.71 }, rating: 4.2, ratings: 5, latency_s: 4.1 },
    { model_id: "base", pair: "en-ga", sessions: 2, corrected: 2, wer: 0.7, cer: 0.44, wer_by_language: { en: 0.45, gaa: 0.95 }, switch: { near: 0.9, away: 0.6 }, edit_rate: 1, complaints: null, rating: null, ratings: 0, latency_s: 3.2 },
    { model_id: "lora", pair: "en-tw", sessions: 2, corrected: 0, wer: null, cer: null, wer_by_language: null, switch: null, edit_rate: 0, complaints: { correct: 2, wrong: 0, missed: 0, precision: 1, recall: 1 }, rating: 5, ratings: 1, latency_s: 3.9 },
  ],
  comparisons: [
    { pair: "en-ga", a: "lora", b: "base", sessions: 2, wer_a: 0.41, wer_b: 0.7, p_b_better: 0.04 },
    { pair: "en-tw", a: "lora", b: "base", sessions: 6, wer_a: 0.18, wer_b: 0.55, p_b_better: 0.01 },
  ],
};

const result: Result = {
  transcript: "Mieyɛ headache kɛ dzee yesterday.",
  pair: "en-ga",
  model: "runs/lora/final",
  engine: "lexicon",
  duration_s: 3.6,
  words: [
    { text: "mieyɛ", lang: "gaa" },
    { text: "headache", lang: "en" },
    { text: "kɛ", lang: "gaa" },
    { text: "dzee", lang: "en" },
    { text: "yesterday", lang: "en" },
  ],
  spans: [
    { lang: "gaa", text: "mieyɛ" },
    { lang: "en", text: "headache" },
    { lang: "gaa", text: "kɛ" },
    { lang: "en", text: "dzee yesterday" },
  ],
  switches: 3,
  shares: { gaa: 0.4, en: 0.6 },
  english: "My Visit headache and dzee yesterday",
  complaints: [
    { label: "Headache", category: "symptom", evidence: "headache", detail: "since yesterday", lang: "en" },
    { label: "Since yesterday", category: "duration", evidence: "yesterday", detail: "onset", lang: "en" },
  ],
  complaints_error: null,
  timings: { asr_s: 3.1, total_s: 4.2 },
};

export async function mock(path: string, init?: RequestInit): Promise<unknown> {
  await new Promise((r) => setTimeout(r, path === "/api/settings" ? 150 : 1200));
  if (path === "/api/settings") return settings;
  if (path === "/api/insights") return insights;
  if (path === "/api/feedback") return { ok: true };
  if (path === "/api/review") {
    const { transcript, pair, session_id } = JSON.parse(String(init?.body));
    return { ...result, transcript, pair, duration_s: null, session_id };
  }
  const form = init?.body as FormData;
  const shadow = String(form.get("shadow") ?? "");
  return {
    ...result,
    pair: form.get("pair"),
    session_id: crypto.randomUUID?.() ?? String(Date.now()),
    model_id: form.get("model"),
    shadow: shadow ? { model_id: shadow, transcript: "Mie yɛ head ache kɛ dze yesterday." } : null,
  };
}
