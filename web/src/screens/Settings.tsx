import { useState, type ReactNode } from "react";
import { AlertTriangle, BarChart3, ChevronRight, Cpu, GitCompare, HardDriveDownload, Info, Languages, Moon, Server, Sparkles, Trash2, CheckCircle2, Circle } from "lucide-react";
import { APP_NAME, APP_VERSION, PAIR_NAMES, type LocalSettings, type Pair, type ServerSettings, type SpeechModel } from "../api";
import { ErrorCard, Segmented } from "../components/ui";

interface Props {
  local: LocalSettings;
  onLocal: (s: LocalSettings) => void;
  server: ServerSettings | null;
  serverError: string | null;
  engine: string;
  model: string;
  shadow: string;
  count: number;
  onClear: () => void;
  onInsights: () => void;
}

function Row({ icon, label, desc, right, onClick }: { icon: ReactNode; label: string; desc?: ReactNode; right?: ReactNode; onClick?: () => void }) {
  const body = (
    <>
      <span className="grid size-11 shrink-0 place-items-center rounded-full bg-sunken">{icon}</span>
      <span className="min-w-0 flex-1">
        <span className="block font-semibold">{label}</span>
        {desc && <span className="block text-xs text-muted">{desc}</span>}
      </span>
      {right}
    </>
  );
  const cls = "flex w-full items-center gap-3 rounded-card bg-card p-4 text-left shadow-card";
  return onClick ? (
    <button className={`${cls} transition active:scale-[0.99]`} onClick={onClick}>
      {body}
    </button>
  ) : (
    <div className={cls}>{body}</div>
  );
}

/** Radio card used by the engine, model and shadow pickers. */
function Choice({ selected, disabled, onClick, icon, children }: { selected: boolean; disabled?: boolean; onClick: () => void; icon: ReactNode; children: ReactNode }) {
  return (
    <button
      role="radio"
      aria-checked={selected}
      disabled={disabled}
      onClick={onClick}
      className={`flex w-full items-start gap-3 rounded-card bg-card p-4 text-left shadow-card ring-2 transition disabled:opacity-50 ${
        selected ? "ring-ink" : "ring-transparent"
      }`}
    >
      <span className="grid size-10 shrink-0 place-items-center rounded-full bg-accent-soft text-accent">{icon}</span>
      <span className="min-w-0 flex-1 space-y-1">{children}</span>
      {selected ? <CheckCircle2 className="size-5 shrink-0" /> : <Circle className="size-5 shrink-0 text-faint" />}
    </button>
  );
}

const Toggle = ({ on }: { on: boolean }) => (
  <span role="switch" aria-checked={on} className={`flex h-7 w-12 shrink-0 items-center rounded-full p-0.5 transition ${on ? "bg-ink" : "bg-line"}`}>
    <span className={`size-6 rounded-full bg-card shadow transition ${on ? "translate-x-5" : ""}`} />
  </span>
);

function offlineLine(m: SpeechModel) {
  const parts = [
    m.offline?.kasa != null && `English–Twi ${m.offline.kasa}%`,
    m.offline?.ours_ga != null && `English–Ga ${m.offline.ours_ga}%`,
  ].filter(Boolean);
  return parts.length ? `Offline WER: ${parts.join(" · ")}` : null;
}

const Value = ({ children }: { children: ReactNode }) => (
  <span className="flex max-w-[45%] items-center gap-1 text-sm text-muted">
    <span className="truncate">{children}</span>
    <ChevronRight className="size-4 shrink-0" />
  </span>
);

export function Settings({ local, onLocal, server, serverError, engine, model, shadow, count, onClear, onInsights }: Props) {
  const [open, setOpen] = useState<"engine" | "model" | "shadow" | null>(null);
  const toggle = (k: typeof open) => setOpen(open === k ? null : k);
  const models = server?.models ?? [];
  const nameOf = (id: string) => models.find((m) => m.id === id)?.name ?? id;
  const [confirmClear, setConfirmClear] = useState(false);
  const engines = server?.engines ?? [];
  const current = engines.find((e) => e.id === engine);
  const pairs = server?.pairs ?? (Object.entries(PAIR_NAMES) as [Pair, string][]).map(([id, name]) => ({ id, name }));

  return (
    <div className="space-y-6 lg:max-w-[720px]">
      <h1 className="pt-4 text-4xl font-extrabold tracking-tight">Settings</h1>

      {serverError && <ErrorCard message={serverError} />}

      <section className="space-y-3">
        <h2 className="px-1 text-xs font-semibold uppercase tracking-wider text-muted">Transcription</h2>

        <Row
          icon={<Sparkles className="size-5" />}
          label="Key complaint extraction"
          desc="When I stop, turn it into…"
          right={<Value>{current?.name ?? engine}</Value>}
          onClick={() => toggle("engine")}
        />
        {open === "engine" && (
          <div className="space-y-2" role="radiogroup">
            {engines.length === 0 && <p className="px-1 text-sm text-muted">Engines load from the server.</p>}
            {engines.map((e) => {
              const selected = e.id === engine;
              return (
                <Choice
                  key={e.id}
                  selected={selected}
                  disabled={!e.available}
                  onClick={() => onLocal({ ...local, engine: e.id })}
                  icon={e.external ? <Server className="size-5" /> : <Sparkles className="size-5" />}
                >
                  <span className="block font-semibold">{e.name}</span>
                  <span className="block text-xs text-muted">{e.description}</span>
                  {!e.available && e.reason && <span className="block text-xs font-medium text-danger-ink">{e.reason}</span>}
                  {selected && e.external && (
                    <span className="flex items-center gap-1 text-xs font-medium text-accent">
                      <AlertTriangle className="size-3.5" />
                      Sends the transcript text to an external service
                    </span>
                  )}
                </Choice>
              );
            })}
          </div>
        )}

        <Row
          icon={<Cpu className="size-5" />}
          label="Speech model"
          desc="Turns the recording into text"
          right={<Value>{models.length ? nameOf(model) : server?.model ?? "—"}</Value>}
          onClick={() => toggle("model")}
        />
        {open === "model" && (
          <div className="space-y-2" role="radiogroup">
            {models.length === 0 && <p className="px-1 text-sm text-muted">Models load from the server.</p>}
            {models.map((m) => (
              <Choice
                key={m.id}
                selected={m.id === model}
                disabled={!m.available}
                onClick={() => onLocal({ ...local, model: m.id })}
                icon={<Cpu className="size-5" />}
              >
                <span className="block font-semibold">{m.name}</span>
                <span className="block text-xs text-muted">{m.description}</span>
                {offlineLine(m) && <span className="block text-xs text-faint">{offlineLine(m)}</span>}
                {!m.available && m.reason && <span className="block text-xs font-medium text-danger-ink">{m.reason}</span>}
              </Choice>
            ))}
          </div>
        )}

        <Row
          icon={<GitCompare className="size-5" />}
          label="Compare with (shadow model)"
          desc="Also transcribes each recording with this model in the background, so the two can be compared on your corrections. Takes about twice as long."
          right={<Value>{shadow ? nameOf(shadow) : "None"}</Value>}
          onClick={() => toggle("shadow")}
        />
        {open === "shadow" && (
          <div className="space-y-2" role="radiogroup">
            {[{ id: "", name: "None", description: "Only the active model transcribes" }, ...models.filter((m) => m.available && m.id !== model)].map((m) => (
              <Choice key={m.id || "none"} selected={m.id === shadow} onClick={() => onLocal({ ...local, shadow: m.id })} icon={<GitCompare className="size-5" />}>
                <span className="block font-semibold">{m.name}</span>
                <span className="block text-xs text-muted">{m.description}</span>
              </Choice>
            ))}
          </div>
        )}

        <Row
          icon={<HardDriveDownload className="size-5" />}
          label="Keep audio to improve the model"
          desc="Only with the patient's consent. Audio is stored on this server and used for retraining."
          onClick={() => onLocal({ ...local, keepAudio: !local.keepAudio })}
          right={<Toggle on={!!local.keepAudio} />}
        />

        <div className="space-y-3 rounded-card bg-card p-4 shadow-card">
          <div className="flex items-center gap-3">
            <span className="grid size-11 shrink-0 place-items-center rounded-full bg-sunken">
              <Languages className="size-5" />
            </span>
            <span className="flex-1">
              <span className="block font-semibold">Default languages</span>
              <span className="block text-xs text-muted">Pre-selected when you record</span>
            </span>
          </div>
          <Segmented value={local.pair} options={pairs} onChange={(pair) => onLocal({ ...local, pair })} />
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="px-1 text-xs font-semibold uppercase tracking-wider text-muted">App</h2>
        <Row
          icon={<Moon className="size-5" />}
          label="Display mode"
          desc={local.dark ? "Dark" : "Light"}
          onClick={() => onLocal({ ...local, dark: !local.dark })}
          right={<Toggle on={local.dark} />}
        />
        <Row
          icon={<BarChart3 className="size-5" />}
          label="Insights"
          desc="Live accuracy from corrections and feedback"
          onClick={onInsights}
          right={<ChevronRight className="size-4 text-muted" />}
        />
        <Row icon={<Server className="size-5" />} label="Server" desc="Device running the model" right={<Value>{server?.device ?? "offline"}</Value>} />

        {confirmClear ? (
          <div className="space-y-3 rounded-card bg-card p-4 shadow-card">
            <p className="font-semibold">Delete all {count} recordings?</p>
            <p className="text-xs text-muted">Removes saved transcripts from this device. This can't be undone.</p>
            <div className="flex gap-3">
              <button className="h-11 flex-1 rounded-full bg-sunken text-sm font-semibold" onClick={() => setConfirmClear(false)}>
                Cancel
              </button>
              <button
                className="h-11 flex-1 rounded-full bg-danger-ink text-sm font-semibold text-white"
                onClick={() => {
                  onClear();
                  setConfirmClear(false);
                }}
              >
                Clear history
              </button>
            </div>
          </div>
        ) : (
          <Row
            icon={<Trash2 className="size-5 text-danger-ink" />}
            label="Clear history"
            desc={`${count} recording${count === 1 ? "" : "s"} on this device`}
            onClick={() => count && setConfirmClear(true)}
            right={<ChevronRight className="size-4 text-muted" />}
          />
        )}

        <Row
          icon={<Info className="size-5" />}
          label="About"
          desc={`${APP_NAME} ${APP_VERSION} · ICS554 Group 3 · Ashesi University`}
        />
      </section>
    </div>
  );
}
