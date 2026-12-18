import { useState, type ReactNode } from "react";
import { AlertTriangle, ChevronRight, Cpu, Info, Languages, Moon, Server, Sparkles, Trash2, CheckCircle2, Circle } from "lucide-react";
import { APP_NAME, APP_VERSION, PAIR_NAMES, type LocalSettings, type Pair, type ServerSettings } from "../api";
import { ErrorCard, Segmented } from "../components/ui";

interface Props {
  local: LocalSettings;
  onLocal: (s: LocalSettings) => void;
  server: ServerSettings | null;
  serverError: string | null;
  engine: string;
  count: number;
  onClear: () => void;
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

const Value = ({ children }: { children: ReactNode }) => (
  <span className="flex max-w-[45%] items-center gap-1 text-sm text-muted">
    <span className="truncate">{children}</span>
    <ChevronRight className="size-4 shrink-0" />
  </span>
);

export function Settings({ local, onLocal, server, serverError, engine, count, onClear }: Props) {
  const [engineOpen, setEngineOpen] = useState(false);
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
          onClick={() => setEngineOpen(!engineOpen)}
        />
        {engineOpen && (
          <div className="space-y-2" role="radiogroup">
            {engines.length === 0 && <p className="px-1 text-sm text-muted">Engines load from the server.</p>}
            {engines.map((e) => {
              const selected = e.id === engine;
              return (
                <button
                  key={e.id}
                  role="radio"
                  aria-checked={selected}
                  disabled={!e.available}
                  onClick={() => onLocal({ ...local, engine: e.id })}
                  className={`flex w-full items-start gap-3 rounded-card bg-card p-4 text-left shadow-card ring-2 transition disabled:opacity-50 ${
                    selected ? "ring-ink" : "ring-transparent"
                  }`}
                >
                  <span className="grid size-10 shrink-0 place-items-center rounded-full bg-accent-soft text-accent">
                    {e.external ? <Server className="size-5" /> : <Sparkles className="size-5" />}
                  </span>
                  <span className="min-w-0 flex-1 space-y-1">
                    <span className="block font-semibold">{e.name}</span>
                    <span className="block text-xs text-muted">{e.description}</span>
                    {!e.available && e.reason && <span className="block text-xs font-medium text-danger-ink">{e.reason}</span>}
                    {selected && e.external && (
                      <span className="flex items-center gap-1 text-xs font-medium text-accent">
                        <AlertTriangle className="size-3.5" />
                        Sends the transcript text to an external service
                      </span>
                    )}
                  </span>
                  {selected ? <CheckCircle2 className="size-5 shrink-0" /> : <Circle className="size-5 shrink-0 text-faint" />}
                </button>
              );
            })}
          </div>
        )}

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
          right={
            <span
              role="switch"
              aria-checked={local.dark}
              className={`flex h-7 w-12 shrink-0 items-center rounded-full p-0.5 transition ${local.dark ? "bg-ink" : "bg-line"}`}
            >
              <span className={`size-6 rounded-full bg-card shadow transition ${local.dark ? "translate-x-5" : ""}`} />
            </span>
          }
        />
        <Row icon={<Cpu className="size-5" />} label="Speech model" right={<Value>{server?.model ?? "—"}</Value>} />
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
