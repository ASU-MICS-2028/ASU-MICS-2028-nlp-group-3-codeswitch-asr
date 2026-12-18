import { Fragment, useState } from "react";
import { ArrowLeft, ArrowLeftRight, Check, ChevronDown, Copy, Cpu, GitCompare, Info, Pencil, Plus, Sparkles, Star, Tags, Wand2, X } from "lucide-react";
import {
  fmtDate,
  fmtDuration,
  review,
  sendFeedback,
  titleOf,
  type Complaint,
  type Engine,
  type Feedback,
  type Recording,
  type SpeechModel,
  type Verdict,
} from "../api";
import { Button, Card, ErrorCard, IconButton, Pill, Spinner, langName, tintOf } from "../components/ui";

const CATEGORIES: Record<string, { name: string; chip: string; dot: string }> = {
  red_flag: { name: "Red flag", chip: "bg-danger text-danger-ink", dot: "bg-danger-ink" },
  symptom: { name: "Symptom", chip: "bg-accent-soft text-accent", dot: "bg-accent" },
  duration: { name: "Duration", chip: "bg-en text-en-ink", dot: "bg-en-ink" },
  medication: { name: "Medication", chip: "bg-tw text-tw-ink", dot: "bg-tw-ink" },
  body_part: { name: "Body part", chip: "bg-ga text-ga-ink", dot: "bg-ga-ink" },
};
const categoryOf = (c: string) =>
  CATEGORIES[c] ?? { name: c.replace(/_/g, " "), chip: "bg-sunken text-muted", dot: "bg-faint" };

interface Props {
  rec: Recording;
  engines: Engine[];
  models: SpeechModel[];
  onBack: () => void;
  onUpdate: (r: Recording) => void;
}

export function ResultScreen({ rec, engines, models, onBack, onUpdate }: Props) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(rec.transcript);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [missedOpen, setMissedOpen] = useState(false);
  const [missed, setMissed] = useState("");
  const [shadowOpen, setShadowOpen] = useState(false);

  const fb = rec.feedback ?? {};
  const sid = rec.session_id; // old recordings have none: feedback controls stay hidden

  // Optimistic: store locally, then tell the server; a failed send only shows an error.
  function feedback(f: Feedback, next: Recording["feedback"]) {
    onUpdate({ ...rec, feedback: next });
    sendFeedback(f).catch((e: Error) => setError(e.message));
  }

  const engineName = engines.find((e) => e.id === rec.engine)?.name ?? rec.engine;
  const otherLang = rec.pair === "en-ga" ? "Ga" : "Twi";
  const complaints = [...(rec.complaints ?? [])].sort(
    (a, b) => Number(b.category === "red_flag") - Number(a.category === "red_flag"),
  );
  const shares = Object.entries(rec.shares ?? {})
    .sort((a, b) => b[1] - a[1])
    .map(([l, v]) => `${langName(l)} ${Math.round(v * 100)}%`)
    .join(" · ");

  async function update() {
    setBusy(true);
    setError(null);
    try {
      const r = await review(draft, rec.pair, rec.engine, sid ? { session_id: sid, model_id: rec.model_id } : undefined);
      onUpdate({
        ...r,
        id: rec.id,
        created: rec.created,
        duration_s: rec.duration_s,
        model: rec.model,
        session_id: sid,
        model_id: rec.model_id,
        shadow: rec.shadow,
        feedback: { ...fb, corrected: true },
      });
      setEditing(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(rec.english);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("Copy isn't available here (needs https). Select the text instead.");
    }
  }

  return (
    <div className="space-y-4 lg:grid lg:grid-cols-[minmax(0,1fr)_400px] lg:items-start lg:gap-5 lg:space-y-0">
      <header className="flex items-center gap-3 py-2 lg:col-span-2">
        <IconButton aria-label="Back" onClick={onBack}>
          <ArrowLeft className="size-5" />
        </IconButton>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-lg font-bold">{titleOf(rec)}</h1>
          <p className="text-xs text-muted">
            {fmtDate(rec.created)} · {fmtDuration(rec.duration_s)}
          </p>
        </div>
      </header>

      {error && <div className="lg:col-span-2"><ErrorCard message={error} onClose={() => setError(null)} /></div>}

      <div className="space-y-4">
      {/* Transcript, exactly as spoken */}
      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-bold">Transcript</h2>
          {!editing && (
            <button
              onClick={() => {
                setDraft(rec.transcript);
                setEditing(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-full bg-sunken px-3 py-1.5 text-xs font-semibold"
            >
              <Pencil className="size-3.5" />
              Edit transcript
            </button>
          )}
        </div>

        {editing ? (
          <div className="space-y-3">
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              rows={5}
              className="w-full resize-y rounded-2xl bg-sunken p-4 text-[15px] leading-relaxed outline-none ring-1 ring-line focus:ring-ink"
            />
            <div className="flex gap-3">
              <Button variant="secondary" className="flex-1" onClick={() => setEditing(false)} disabled={busy}>
                Cancel
              </Button>
              <Button className="flex-1" onClick={update} disabled={busy || !draft.trim()}>
                {busy ? <Spinner className="size-4" /> : <Check className="size-4" />}
                Update
              </Button>
            </div>
          </div>
        ) : (
          <p className="flex flex-wrap items-center gap-x-1.5 gap-y-2 text-[15px] leading-relaxed">
            {rec.spans.length === 0 && <span className="text-muted">No speech detected.</span>}
            {rec.spans.map((s, i) => {
              const t = tintOf(s.lang);
              return (
                <Fragment key={i}>
                  {i > 0 && rec.spans[i - 1].lang !== s.lang && (
                    <ArrowLeftRight className="size-3.5 text-faint" aria-label="language switch" />
                  )}
                  <span className={`inline-flex items-baseline gap-1.5 rounded-chip px-2 py-1 ${t.bg}`}>
                    <span>{s.text}</span>
                    <span className={`text-[10px] font-bold uppercase tracking-wide ${t.ink}`}>{langName(s.lang)}</span>
                  </span>
                </Fragment>
              );
            })}
          </p>
        )}

        <div className="flex flex-wrap gap-2">
          <Pill>
            <Tags className="size-3.5" />
            {rec.switches} code-switch{rec.switches === 1 ? "" : "es"} tagged
          </Pill>
          <Pill>
            <Cpu className="size-3.5" />
            {rec.model}
          </Pill>
          <Pill>
            <Wand2 className="size-3.5" />
            Extraction: {engineName}
          </Pill>
        </div>
        {shares && <p className="text-xs text-muted">{shares}</p>}
        {sid && fb.corrected && <p className="text-xs text-faint">Your correction is used to measure accuracy.</p>}
      </Card>

      {rec.shadow && (
        <Card className="space-y-3 p-4">
          <button className="flex w-full items-center gap-2 text-left text-sm font-semibold" onClick={() => setShadowOpen(!shadowOpen)} aria-expanded={shadowOpen}>
            <GitCompare className="size-4 text-muted" />
            <span className="flex-1">Shadow model ({models.find((m) => m.id === rec.shadow!.model_id)?.name ?? rec.shadow.model_id})</span>
            <ChevronDown className={`size-4 text-muted transition ${shadowOpen ? "rotate-180" : ""}`} />
          </button>
          {shadowOpen && (
            <>
              <p className="text-[15px] leading-relaxed text-muted">{rec.shadow.transcript || "—"}</p>
              <p className="text-xs text-faint">Not shown to the clinician by default; used for comparison.</p>
            </>
          )}
        </Card>
      )}
      </div>

      {/* Desktop: complaints and the English draft in a right column, like the Kasamed dashboard */}
      <div className="space-y-4">
      {/* Key complaints */}
      <Card className="space-y-4">
        <h2 className="flex items-center gap-2 font-bold">
          <Sparkles className="size-4 text-accent" />
          Key Complaint Extraction
        </h2>
        {complaints.length === 0 ? (
          <p className="text-sm text-muted">No key complaints found.</p>
        ) : (
          <ul className="space-y-3">
            {complaints.map((c, i) => (
              <ComplaintItem
                key={i}
                c={c}
                verdict={fb.complaints?.[c.label]}
                onVerdict={
                  sid
                    ? (verdict) =>
                        feedback(
                          { session_id: sid, kind: "complaint", label: c.label, verdict },
                          { ...fb, complaints: { ...fb.complaints, [c.label]: verdict } },
                        )
                    : undefined
                }
              />
            ))}
          </ul>
        )}
        {sid && (
          <div className="space-y-2">
            {!!fb.missed?.length && (
              <div className="flex flex-wrap gap-2">
                {fb.missed.map((m, i) => (
                  <span key={i} className="rounded-full border border-dashed border-faint px-3 py-1 text-xs font-medium text-muted">
                    {m}
                  </span>
                ))}
              </div>
            )}
            {missedOpen ? (
              <form
                className="flex gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  const label = missed.trim();
                  if (!label) return;
                  feedback({ session_id: sid, kind: "missed", label }, { ...fb, missed: [...(fb.missed ?? []), label] });
                  setMissed("");
                  setMissedOpen(false);
                }}
              >
                <input
                  autoFocus
                  value={missed}
                  onChange={(e) => setMissed(e.target.value)}
                  placeholder="e.g. Dizziness"
                  className="h-10 min-w-0 flex-1 rounded-full bg-sunken px-4 text-sm outline-none ring-1 ring-line placeholder:text-faint focus:ring-ink"
                />
                <button type="submit" disabled={!missed.trim()} className="h-10 rounded-full bg-ink px-4 text-sm font-semibold text-on-ink disabled:opacity-40">
                  Add
                </button>
              </form>
            ) : (
              <button onClick={() => setMissedOpen(true)} className="inline-flex items-center gap-1.5 rounded-full bg-sunken px-3 py-1.5 text-xs font-semibold">
                <Plus className="size-3.5" />
                Add a missed complaint
              </button>
            )}
          </div>
        )}
        {rec.complaints_error && <p className="text-xs text-muted">{rec.complaints_error}</p>}
        <Pill>
          <ArrowLeftRight className="size-3.5" />
          Mapped from {otherLang} ⇄ English switches
        </Pill>
      </Card>

      {/* English draft */}
      <Card className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-bold">English Draft</h2>
          <button aria-label="Copy English draft" className="grid size-9 place-items-center rounded-full bg-sunken" onClick={copy}>
            {copied ? <Check className="size-4 text-ok-ink" /> : <Copy className="size-4" />}
          </button>
        </div>
        <p className="text-[15px] leading-relaxed">{rec.english || <span className="text-muted">—</span>}</p>
        {sid && (
          <div className="flex items-center justify-between border-t border-line pt-3">
            <span className="text-xs font-medium text-muted">Rate this draft</span>
            <div className="flex" role="radiogroup" aria-label="Rate this draft">
              {[1, 2, 3, 4, 5].map((v) => (
                <button
                  key={v}
                  role="radio"
                  aria-checked={fb.rating === v}
                  aria-label={`${v} star${v === 1 ? "" : "s"}`}
                  className="grid size-8 place-items-center"
                  onClick={() => feedback({ session_id: sid, kind: "rating", value: v }, { ...fb, rating: v })}
                >
                  <Star className={`size-5 ${fb.rating && v <= fb.rating ? "fill-current text-accent" : "text-faint"}`} />
                </button>
              ))}
            </div>
          </div>
        )}
      </Card>

      <p className="flex items-center justify-center gap-1.5 px-4 text-center text-xs text-muted">
        <Info className="size-3.5 shrink-0" />
        Research demo · a clinician must review every transcript
      </p>
      </div>
    </div>
  );
}

function ComplaintItem({ c, verdict, onVerdict }: { c: Complaint; verdict?: Verdict; onVerdict?: (v: Verdict) => void }) {
  const cat = categoryOf(c.category);
  return (
    <li className="flex gap-3 rounded-2xl bg-sunken p-3.5">
      <span className={`mt-1.5 size-2 shrink-0 rounded-full ${cat.dot}`} />
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex items-start justify-between gap-2">
          <p className="text-[15px]">
            <span className="font-bold">{c.label}</span>{" "}
            {c.evidence && <span className="text-muted">(“{c.evidence}”)</span>}
          </p>
          <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${cat.chip}`}>
            {cat.name}
          </span>
        </div>
        {c.detail && (
          <p className="text-xs text-muted">
            {c.detail} · {cat.name.toLowerCase()}
          </p>
        )}
      </div>
      {onVerdict && (
        <div className="flex shrink-0 gap-1 self-center">
          <button
            aria-label={`${c.label} is correct`}
            aria-pressed={verdict === "correct"}
            onClick={() => onVerdict("correct")}
            className={`grid size-8 place-items-center rounded-full transition active:scale-95 ${verdict === "correct" ? "bg-ink text-on-ink" : "bg-card text-muted"}`}
          >
            <Check className="size-4" />
          </button>
          <button
            aria-label={`${c.label} is wrong`}
            aria-pressed={verdict === "wrong"}
            onClick={() => onVerdict("wrong")}
            className={`grid size-8 place-items-center rounded-full transition active:scale-95 ${verdict === "wrong" ? "bg-danger-ink text-white" : "bg-card text-muted"}`}
          >
            <X className="size-4" />
          </button>
        </div>
      )}
    </li>
  );
}
