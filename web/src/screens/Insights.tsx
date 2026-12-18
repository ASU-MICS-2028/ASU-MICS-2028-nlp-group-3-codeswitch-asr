import { useEffect, useState, type ReactNode } from "react";
import { BarChart3, RefreshCw, Star } from "lucide-react";
import { PAIR_NAMES, fmtDate, getInsights, pct, type Comparison, type Insights, type ModelInsight, type SpeechModel } from "../api";
import { Card, ErrorCard, IconButton, Spinner, langName, tintOf } from "../components/ui";

export function InsightsScreen({ models }: { models: SpeechModel[] }) {
  const [data, setData] = useState<Insights | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const nameOf = (id: string) => models.find((m) => m.id === id)?.name ?? id;

  const load = () => {
    setLoading(true);
    setError(null);
    getInsights()
      .then(setData, (e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  };
  useEffect(load, []);

  return (
    <div className="space-y-5">
      <header className="flex items-center gap-3 py-2">
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-extrabold tracking-tight">Insights</h1>
          <p className="text-xs text-muted">
            Live accuracy from clinicians' corrections and feedback
            {data?.since && ` · since ${fmtDate(data.since)}`}
          </p>
        </div>
        <IconButton aria-label="Refresh" onClick={load} disabled={loading}>
          <RefreshCw className={`size-5 ${loading ? "animate-spin" : ""}`} />
        </IconButton>
      </header>

      {error && <ErrorCard message={error} onClose={() => setError(null)} />}

      {!data ? (
        loading && (
          <div className="flex justify-center py-16 text-muted">
            <Spinner className="size-8" />
          </div>
        )
      ) : data.total_sessions === 0 ? (
        <Card className="flex flex-col items-center gap-3 py-10 text-center">
          <div className="grid size-14 place-items-center rounded-full bg-accent-soft text-accent">
            <BarChart3 className="size-6" />
          </div>
          <p className="max-w-[20rem] text-sm text-muted">
            No usage yet — record a patient and correct the transcript to start measuring.
          </p>
        </Card>
      ) : (
        <>
          <div className="grid grid-cols-3 gap-3">
            <Tile label="Sessions" value={data.total_sessions} />
            <Tile label="Corrected" value={data.corrected_sessions} />
            <Tile label="Models compared" value={data.comparisons.length} />
          </div>

          <div className="space-y-4 lg:grid lg:grid-cols-2 lg:gap-4 lg:space-y-0">
            {data.models.map((m) => (
              <ModelCard key={`${m.model_id}-${m.pair}`} m={m} name={nameOf(m.model_id)} />
            ))}
          </div>

          {data.comparisons.length > 0 && (
            <section className="space-y-3">
              <h2 className="px-1 text-lg font-bold">Head-to-head (same recordings)</h2>
              <Card className="divide-y divide-line py-1">
                {data.comparisons.map((c, i) => (
                  <HeadToHead key={i} c={c} nameOf={nameOf} />
                ))}
              </Card>
            </section>
          )}
        </>
      )}

      <p className="px-4 text-center text-xs text-muted">
        Corrections only cover errors clinicians notice, so live WER is a lower bound. Offline test sets stay frozen and are never
        trained on.
      </p>
    </div>
  );
}

function Tile({ label, value }: { label: string; value: number }) {
  return (
    <Card className="space-y-1 p-4">
      <p className="text-2xl font-extrabold tabular-nums">{value}</p>
      <p className="text-xs text-muted">{label}</p>
    </Card>
  );
}

const Stat = ({ label, children }: { label: string; children: ReactNode }) => (
  <div className="rounded-2xl bg-sunken p-3">
    <p className="text-[11px] font-medium text-muted">{label}</p>
    <p className="text-sm font-semibold tabular-nums">{children}</p>
  </div>
);

function ModelCard({ m, name }: { m: ModelInsight; name: string }) {
  const byLang = Object.entries(m.wer_by_language ?? {});
  return (
    <Card className="space-y-4">
      <div>
        <h3 className="font-bold">
          {name} · {PAIR_NAMES[m.pair] ?? m.pair}
        </h3>
        <p className="text-xs text-muted">
          {m.corrected} of {m.sessions} recording{m.sessions === 1 ? "" : "s"} corrected
        </p>
      </div>

      <div>
        <p className="text-4xl font-extrabold tracking-tight tabular-nums">{pct(m.wer)}</p>
        <p className="text-xs text-muted">{m.wer == null ? "No corrections yet" : "Live word error rate"}</p>
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        <Stat label="CER">{pct(m.cer)}</Stat>
        <Stat label="Edit rate">{pct(m.edit_rate)}</Stat>
        <Stat label="Complaint precision">{pct(m.complaints?.precision)}</Stat>
        <Stat label="Complaint recall">{pct(m.complaints?.recall)}</Stat>
        <Stat label="Draft rating">
          {m.rating == null ? (
            "—"
          ) : (
            <span className="inline-flex items-center gap-1">
              <Star className="size-3.5 fill-current text-accent" />
              {m.rating.toFixed(1)}
              <span className="font-normal text-muted">from {m.ratings ?? 0}</span>
            </span>
          )}
        </Stat>
        <Stat label="Latency">{m.latency_s == null ? "—" : `${m.latency_s.toFixed(1)} s`}</Stat>
      </div>

      {byLang.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-muted">WER by language</span>
          {byLang.map(([lang, v]) => {
            const t = tintOf(lang);
            return (
              <span key={lang} className={`inline-flex items-baseline gap-1.5 rounded-chip px-2 py-1 text-xs ${t.bg}`}>
                <span className={`font-bold ${t.ink}`}>{langName(lang)}</span>
                <span className="tabular-nums">{pct(v)}</span>
              </span>
            );
          })}
        </div>
      )}

      {m.switch && (
        <p className="text-xs text-muted">
          Near a language switch <span className="font-semibold text-ink tabular-nums">{pct(m.switch.near)}</span> · away from it{" "}
          <span className="font-semibold text-ink tabular-nums">{pct(m.switch.away)}</span>
        </p>
      )}
    </Card>
  );
}

function verdict(c: Comparison, nameOf: (id: string) => string) {
  if (c.sessions < 5) return "Too few corrected recordings to call";
  if (c.p_b_better != null && c.p_b_better >= 0.95) return `${nameOf(c.b)} is better`;
  if (c.p_b_better != null && c.p_b_better <= 0.05) return `${nameOf(c.a)} is better`;
  return "No clear difference yet";
}

function HeadToHead({ c, nameOf }: { c: Comparison; nameOf: (id: string) => string }) {
  const best = c.wer_a == null || c.wer_b == null ? null : c.wer_a <= c.wer_b ? "a" : "b";
  const bar = (side: "a" | "b", id: string, wer: number | null) => (
    <div className="space-y-1">
      <div className="flex justify-between gap-2 text-xs">
        <span className="truncate font-medium">{nameOf(id)}</span>
        <span className="tabular-nums text-muted">{pct(wer)}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-sunken">
        <div
          className={`h-full rounded-full ${best === side ? "bg-accent" : "bg-faint"}`}
          style={{ width: `${Math.min(wer ?? 0, 1) * 100}%` }}
        />
      </div>
    </div>
  );
  return (
    <div className="space-y-3 py-4">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-sm font-semibold">{PAIR_NAMES[c.pair] ?? c.pair}</span>
        <span className="text-xs text-muted">
          {c.sessions} recording{c.sessions === 1 ? "" : "s"}
        </span>
      </div>
      {bar("a", c.a, c.wer_a)}
      {bar("b", c.b, c.wer_b)}
      <p className="text-sm font-medium">{verdict(c, nameOf)}</p>
    </div>
  );
}
