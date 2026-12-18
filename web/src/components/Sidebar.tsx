import { BarChart3, Info, Mic, Mic2, Settings } from "lucide-react";
import { APP_NAME, fmtDate, titleOf, type Recording } from "../api";
import { Logo } from "./ui";

type Tab = "home" | "insights" | "settings";

/** Desktop only (lg and up): replaces the floating bottom nav, like the Kasamed dashboard's left column. */
export function Sidebar({
  active,
  recordings,
  openId,
  onNav,
  onRecord,
  onOpen,
}: {
  active?: Tab;
  recordings: Recording[];
  openId?: string;
  onNav: (t: Tab) => void;
  onRecord: () => void;
  onOpen: (id: string) => void;
}) {
  const item = (on: boolean) =>
    `flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-[15px] font-medium transition ${
      on ? "bg-sunken text-ink" : "text-muted hover:bg-sunken/60 hover:text-ink"
    }`;
  return (
    <aside className="fixed inset-y-4 left-4 z-20 hidden w-[272px] flex-col gap-6 rounded-card bg-card p-5 shadow-card ring-1 ring-line lg:flex">
      <div className="flex items-center gap-3 px-1">
        <Logo />
        <span className="text-xl font-bold tracking-tight">{APP_NAME}</span>
      </div>

      <button
        onClick={onRecord}
        className="flex h-14 items-center gap-3 rounded-full bg-ink px-5 font-semibold text-on-ink shadow-card transition active:scale-[0.98]"
      >
        <span className="grid size-8 place-items-center rounded-full bg-white/15">
          <Mic className="size-4" />
        </span>
        New recording
      </button>

      <nav className="space-y-1">
        <button className={item(active === "home")} onClick={() => onNav("home")}>
          <Mic2 className="size-5" />
          <span className="flex-1 text-left">Recordings</span>
          <span className="text-sm text-faint">{recordings.length}</span>
        </button>
        <button className={item(active === "insights")} onClick={() => onNav("insights")}>
          <BarChart3 className="size-5" />
          <span className="flex-1 text-left">Insights</span>
        </button>
        <button className={item(active === "settings")} onClick={() => onNav("settings")}>
          <Settings className="size-5" />
          <span className="flex-1 text-left">Settings</span>
        </button>
      </nav>

      {recordings.length > 0 && (
        <div className="min-h-0 flex-1 space-y-1 overflow-y-auto">
          <p className="px-4 pb-1 text-xs font-semibold uppercase tracking-wide text-faint">Recent</p>
          {recordings.slice(0, 12).map((r) => (
            <button key={r.id} onClick={() => onOpen(r.id)} className={item(r.id === openId)}>
              <span className="min-w-0 flex-1 text-left">
                <span className="block truncate text-sm">{titleOf(r)}</span>
                <span className="block text-xs text-faint">{fmtDate(r.created)}</span>
              </span>
            </button>
          ))}
        </div>
      )}

      <p className="mt-auto flex items-start gap-2 rounded-2xl bg-sunken p-3 text-xs text-muted">
        <Info className="mt-0.5 size-3.5 shrink-0" />
        Research demo. A clinician must review every transcript.
      </p>
    </aside>
  );
}
