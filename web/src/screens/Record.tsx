import { useEffect, useRef, useState } from "react";
import { HardDriveDownload, Mic, Pause, Play, Square, Upload, X } from "lucide-react";
import { PAIR_NAMES, transcribe, type Pair, type Result, type SpeechModel } from "../api";
import { Button, Card, ErrorCard, IconButton, Segmented, Spinner } from "../components/ui";
import { Waveform } from "../components/Waveform";

type State = "idle" | "recording" | "paused" | "processing";

// getUserMedia only exists in secure contexts (https or localhost), so phones on plain http can't record.
const canRecord = typeof window !== "undefined" && !!navigator.mediaDevices?.getUserMedia && "MediaRecorder" in window;

function pickMime() {
  for (const t of ["audio/webm;codecs=opus", "audio/mp4"]) if (MediaRecorder.isTypeSupported(t)) return t;
  return "";
}

function fmtTimer(ms: number) {
  const cs = Math.floor(ms / 10);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(Math.floor(cs / 6000))}:${p(Math.floor(cs / 100) % 60)}:${p(cs % 100)}`;
}

interface Props {
  defaultPair: Pair;
  pairs?: { id: Pair; name: string }[];
  engine: string;
  models: SpeechModel[];
  opts: { model: string; shadow: string; keepAudio: boolean };
  onClose: () => void;
  onDone: (r: Result) => void;
}

export function Record({ defaultPair, pairs, engine, models, opts, onClose, onDone }: Props) {
  const nameOf = (id: string) => models.find((m) => m.id === id)?.name ?? id;
  const [pair, setPair] = useState<Pair>(defaultPair);
  const [state, setState] = useState<State>("idle");
  const [error, setError] = useState<string | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const [analyser, setAnalyser] = useState<AnalyserNode | null>(null);

  const rec = useRef<{ recorder: MediaRecorder; stream: MediaStream; ctx: AudioContext } | null>(null);
  const clock = useRef({ base: 0, since: 0 }); // base = ms banked before last resume
  const fileInput = useRef<HTMLInputElement>(null);

  const release = () => {
    rec.current?.stream.getTracks().forEach((t) => t.stop());
    rec.current?.ctx.close().catch(() => {});
    rec.current = null;
    setAnalyser(null);
  };
  // Leaving mid-recording discards it: detach onstop so stopping the tracks doesn't upload.
  useEffect(
    () => () => {
      if (rec.current) rec.current.recorder.onstop = null;
      release();
    },
    [],
  );

  useEffect(() => {
    if (state !== "recording") return;
    const id = setInterval(() => setElapsed(clock.current.base + performance.now() - clock.current.since), 47);
    return () => clearInterval(id);
  }, [state]);

  async function send(audio: Blob, filename: string) {
    setState("processing");
    setError(null);
    try {
      onDone(await transcribe(audio, filename, pair, engine, opts));
    } catch (e) {
      setError((e as Error).message);
      setState("idle");
      setElapsed(0);
    }
  }

  async function start() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ctx = new AudioContext();
      const node = ctx.createAnalyser();
      node.fftSize = 1024;
      ctx.createMediaStreamSource(stream).connect(node);

      const mimeType = pickMime();
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      const chunks: Blob[] = [];
      recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      recorder.onstop = () => {
        const type = recorder.mimeType || mimeType || "audio/webm";
        release();
        send(new Blob(chunks, { type }), type.includes("mp4") ? "recording.m4a" : "recording.webm");
      };
      recorder.start(1000);

      rec.current = { recorder, stream, ctx };
      clock.current = { base: 0, since: performance.now() };
      setAnalyser(node);
      setElapsed(0);
      setState("recording");
    } catch (e) {
      release();
      setError(
        (e as Error).name === "NotAllowedError"
          ? "Microphone permission was denied. Allow it in the browser, or upload an audio file."
          : `Couldn't start the microphone: ${(e as Error).message}`,
      );
    }
  }

  function togglePause() {
    const r = rec.current?.recorder;
    if (!r) return;
    if (state === "recording") {
      r.pause();
      clock.current.base += performance.now() - clock.current.since;
      setState("paused");
    } else {
      r.resume();
      clock.current.since = performance.now();
      setState("recording");
    }
  }

  const stop = () => rec.current?.recorder.stop();

  const live = state === "recording" || state === "paused";
  const pairOptions = pairs ?? (Object.entries(PAIR_NAMES) as [Pair, string][]).map(([id, name]) => ({ id, name }));

  return (
    <div className="space-y-5 lg:mx-auto lg:max-w-[640px]">
      <header className="flex items-center gap-3 py-2">
        <IconButton aria-label="Close" onClick={onClose} disabled={state === "processing"}>
          <X className="size-5" />
        </IconButton>
        <h1 className="flex-1 text-center text-lg font-bold">New recording</h1>
        <div className="size-11" />
      </header>

      <div className={live || state === "processing" ? "pointer-events-none opacity-50" : ""}>
        <Segmented value={pair} options={pairOptions} onChange={setPair} />
      </div>

      {error && <ErrorCard message={error} onClose={() => setError(null)} />}

      <Card className="flex flex-col items-center gap-6 py-8">
        {state === "processing" ? (
          <div className="flex flex-col items-center gap-4 py-16 text-muted">
            <Spinner className="size-8 text-ink" />
            <p className="font-semibold text-ink">Transcribing…</p>
            <p className="text-sm">{PAIR_NAMES[pair]}</p>
          </div>
        ) : (
          <>
            <span
              className={`inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-xs font-bold tracking-widest ${
                live ? "bg-accent-soft text-accent" : "bg-sunken text-muted"
              }`}
            >
              <span className={`size-2 rounded-full ${live ? "bg-accent" : "bg-faint"} ${state === "recording" ? "animate-pulse" : ""}`} />
              {state === "recording" ? "RECORDING" : state === "paused" ? "PAUSED" : "READY"}
            </span>

            <p className="text-5xl font-extrabold tracking-tight tabular-nums">{fmtTimer(elapsed)}</p>

            <Waveform analyser={analyser} running={state === "recording"} />

            <div className="flex flex-col items-center gap-2">
              <p className="text-center text-xs text-muted">
                Model: {nameOf(opts.model)}
                {opts.shadow && ` · comparing with ${nameOf(opts.shadow)}`}
              </p>
              {opts.keepAudio && (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-accent-soft px-3 py-1.5 text-xs font-medium text-accent">
                  <HardDriveDownload className="size-3.5" />
                  Audio will be kept — patient consent required
                </span>
              )}
            </div>

            {live ? (
              <div className="flex w-full gap-3">
                <Button variant="secondary" className="flex-1" onClick={togglePause}>
                  {state === "paused" ? <Play className="size-4" /> : <Pause className="size-4" />}
                  {state === "paused" ? "Resume" : "Pause"}
                </Button>
                <Button className="flex-1" onClick={stop}>
                  <Square className="size-4 fill-current" />
                  Stop
                </Button>
              </div>
            ) : canRecord ? (
              <button onClick={start} className="flex flex-col items-center gap-3">
                <span className="grid size-20 place-items-center rounded-full bg-ink text-on-ink shadow-nav transition active:scale-95">
                  <Mic className="size-8" />
                </span>
                <span className="text-sm font-semibold">Tap to record</span>
              </button>
            ) : (
              <p className="px-2 text-center text-sm text-muted">
                The microphone needs a secure (https) connection on this device. Upload a recording instead.
              </p>
            )}
          </>
        )}
      </Card>

      {!live && state !== "processing" && (
        <>
          <Button variant="secondary" className="w-full" onClick={() => fileInput.current?.click()}>
            <Upload className="size-4" />
            Upload audio
          </Button>
          <input
            ref={fileInput}
            type="file"
            accept="audio/*"
            hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) send(f, f.name);
            }}
          />
        </>
      )}
    </div>
  );
}
