import { Home, Mic, Settings } from "lucide-react";

type Tab = "home" | "settings";

export function BottomNav({ active, onNav, onRecord }: { active?: Tab; onNav: (t: Tab) => void; onRecord: () => void }) {
  const tab = (t: Tab) => `grid size-12 place-items-center rounded-full transition ${active === t ? "text-ink" : "text-faint"}`;
  return (
    <nav className="pointer-events-none fixed inset-x-0 bottom-0 z-20 flex justify-center px-4 pb-[max(16px,env(safe-area-inset-bottom))]">
      <div className="pointer-events-auto flex items-center gap-6 rounded-full bg-card px-3 py-2 shadow-nav ring-1 ring-line">
        <button className={tab("home")} onClick={() => onNav("home")} aria-label="Home">
          <Home className="size-6" />
        </button>
        <button
          onClick={onRecord}
          aria-label="Record"
          className="flex h-12 w-24 items-center justify-center rounded-full bg-ink text-on-ink transition active:scale-95"
        >
          <Mic className="size-6" />
        </button>
        <button className={tab("settings")} onClick={() => onNav("settings")} aria-label="Settings">
          <Settings className="size-6" />
        </button>
      </div>
    </nav>
  );
}
