import { useState } from "react";
import { AudioWaveform, Calendar, FileText, Mic, Search, X } from "lucide-react";
import { APP_NAME, PAIR_NAMES, fmtDate, fmtDuration, titleOf, wordCount, type Recording } from "../api";
import { Card, IconButton, Logo } from "../components/ui";

export function Home({ recordings, onOpen }: { recordings: Recording[]; onOpen: (id: string) => void }) {
  const [searching, setSearching] = useState(false);
  const [q, setQ] = useState("");

  const list = recordings.filter((r) => titleOf(r).toLowerCase().includes(q.trim().toLowerCase()));

  return (
    <div className="space-y-5">
      <header className="flex items-center gap-3 py-2">
        <Logo className="size-9 lg:hidden" />
        <h1 className="flex-1 text-2xl font-extrabold tracking-tight">
          <span className="lg:hidden">{APP_NAME}</span>
          <span className="hidden lg:inline">Recordings</span>
        </h1>
        <IconButton
          aria-label={searching ? "Close search" : "Search recordings"}
          onClick={() => {
            setSearching(!searching);
            setQ("");
          }}
        >
          {searching ? <X className="size-5" /> : <Search className="size-5" />}
        </IconButton>
      </header>

      {searching && (
        <input
          autoFocus
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search by title"
          className="h-12 w-full rounded-full bg-card px-5 text-[15px] shadow-card outline-none ring-1 ring-line placeholder:text-faint focus:ring-ink"
        />
      )}

      <div className="flex items-baseline justify-between px-1">
        <h2 className="text-lg font-bold lg:invisible">Recordings</h2>
        <span className="text-sm text-muted">{recordings.length}</span>
      </div>

      {recordings.length === 0 ? (
        <Card className="flex flex-col items-center gap-3 py-10 text-center">
          <div className="grid size-14 place-items-center rounded-full bg-accent-soft text-accent">
            <Mic className="size-6" />
          </div>
          <p className="font-semibold">No recordings yet</p>
          <p className="max-w-[16rem] text-sm text-muted">Tap the mic to record a patient.</p>
        </Card>
      ) : list.length === 0 ? (
        <p className="px-1 text-sm text-muted">No recordings match “{q}”.</p>
      ) : (
        <ul className="space-y-3 lg:grid lg:grid-cols-2 lg:gap-4 lg:space-y-0">
          {list.map((r) => (
            <li key={r.id}>
              <button onClick={() => onOpen(r.id)} className="w-full text-left transition active:scale-[0.99]">
                <Card className="flex gap-4">
                  <div className="grid size-12 shrink-0 place-items-center rounded-full bg-sunken">
                    <AudioWaveform className="size-5" />
                  </div>
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <p className="truncate font-semibold">{titleOf(r)}</p>
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
                      <span className="inline-flex items-center gap-1">
                        <Calendar className="size-3.5" />
                        {fmtDate(r.created)}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <FileText className="size-3.5" />
                        {wordCount(r)} words
                      </span>
                    </div>
                    <div className="flex items-center justify-between pt-1">
                      <span className="text-sm font-medium tabular-nums">{fmtDuration(r.duration_s)}</span>
                      <span className="rounded-full bg-sunken px-2.5 py-1 text-[11px] font-semibold text-muted">
                        {PAIR_NAMES[r.pair] ?? r.pair}
                      </span>
                    </div>
                  </div>
                </Card>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
