// Dev-only fake backend, loaded when VITE_MOCK=1 (`npm run dev:mock`).
import type { Result, ServerSettings } from "./api";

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
  if (path === "/api/review") {
    const { transcript, pair } = JSON.parse(String(init?.body));
    return { ...result, transcript, pair, duration_s: null };
  }
  const form = init?.body as FormData;
  return { ...result, pair: form.get("pair") };
}
