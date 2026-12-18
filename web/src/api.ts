// All backend calls + local persistence live here.

export const APP_NAME = "Kasa";
export const APP_VERSION = "0.1";

export type Pair = "en-tw" | "en-ga";
export type Lang = "en" | "tw" | "gaa" | "ee";

export interface Engine {
  id: string;
  name: string;
  description: string;
  available: boolean;
  external: boolean;
  reason: string | null;
}

export interface ServerSettings {
  engines: Engine[];
  pairs: { id: Pair; name: string }[];
  model: string;
  device: string;
  default_engine: string;
}

export interface Complaint {
  label: string;
  category: string; // symptom | duration | medication | body_part | red_flag
  evidence: string;
  detail: string;
  lang: string;
}

export interface Result {
  transcript: string;
  pair: Pair;
  model: string;
  engine: string;
  duration_s: number | null;
  words: { text: string; lang: string }[];
  spans: { lang: string; text: string }[];
  switches: number;
  shares: Record<string, number>;
  english: string;
  complaints: Complaint[];
  complaints_error: string | null;
  timings: Record<string, number>;
}

export interface Recording extends Result {
  id: string;
  created: string; // ISO date
}

export const LANG_NAMES: Record<string, string> = { en: "English", tw: "Twi", gaa: "Ga", ee: "Ewe" };
export const PAIR_NAMES: Record<Pair, string> = { "en-tw": "English + Twi", "en-ga": "English + Ga" };

const MOCK = import.meta.env.VITE_MOCK === "1";

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  if (MOCK) return (await import("./mock")).mock(path, init) as Promise<T>;
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new Error("Can't reach the server. Is it running?");
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error(body?.detail ? String(body.detail) : `Server error (${res.status})`);
  return body as T;
}

export const getSettings = () => call<ServerSettings>("/api/settings");

export function transcribe(audio: Blob, filename: string, pair: Pair, engine: string) {
  const form = new FormData();
  form.append("audio", audio, filename);
  form.append("pair", pair);
  form.append("engine", engine);
  return call<Result>("/api/transcribe", { method: "POST", body: form });
}

export const review = (transcript: string, pair: Pair, engine: string) =>
  call<Result>("/api/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ transcript, pair, engine }),
  });

// ---------- localStorage (may be blocked: private mode, quota) ----------

function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable: app still works for this session */
  }
}

export interface LocalSettings {
  engine?: string;
  pair: Pair;
  dark: boolean;
}

export const loadRecordings = () => load<Recording[]>("kasa.recordings", []);
export const saveRecordings = (r: Recording[]) => save("kasa.recordings", r);
export const loadLocalSettings = () => load<LocalSettings>("kasa.settings", { pair: "en-tw", dark: false });
export const saveLocalSettings = (s: LocalSettings) => save("kasa.settings", s);

// ---------- small display helpers ----------

export function titleOf(r: Result) {
  const words = (r.english || r.transcript).trim().split(/\s+/).filter(Boolean);
  if (!words.length) return "Untitled recording";
  return words.slice(0, 6).join(" ") + (words.length > 6 ? "…" : "");
}

export function wordCount(r: Result) {
  return r.words?.length ?? r.transcript.trim().split(/\s+/).filter(Boolean).length;
}

export function fmtDuration(s: number | null) {
  if (s == null) return "—";
  const t = Math.round(s);
  return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
}

export function fmtDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}
