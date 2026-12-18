import { useEffect, useState } from "react";
import {
  getSettings,
  loadLocalSettings,
  loadRecordings,
  saveLocalSettings,
  saveRecordings,
  type LocalSettings,
  type Recording,
  type Result,
  type ServerSettings,
} from "./api";
import { BottomNav } from "./components/BottomNav";
import { Sidebar } from "./components/Sidebar";
import { Home } from "./screens/Home";
import { Record } from "./screens/Record";
import { ResultScreen } from "./screens/Result";
import { Settings } from "./screens/Settings";

type Screen = { name: "home" } | { name: "record" } | { name: "result"; id: string } | { name: "settings" };

export default function App() {
  const [screen, setScreen] = useState<Screen>({ name: "home" });
  const [recordings, setRecordings] = useState<Recording[]>(loadRecordings);
  const [local, setLocal] = useState<LocalSettings>(loadLocalSettings);
  const [server, setServer] = useState<ServerSettings | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);

  useEffect(() => {
    getSettings().then(setServer, (e: Error) => setServerError(e.message));
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", local.dark);
    saveLocalSettings(local);
  }, [local]);

  useEffect(() => { saveRecordings(recordings); }, [recordings]);

  useEffect(() => { window.scrollTo(0, 0); }, [screen]);

  // Use the saved engine only if the server says it is available; otherwise the server default.
  const engines = server?.engines ?? [];
  const engine =
    engines.find((e) => e.id === local.engine && e.available)?.id ?? server?.default_engine ?? local.engine ?? "lexicon";

  const addRecording = (r: Result) => {
    const rec: Recording = { ...r, id: crypto.randomUUID?.() ?? String(Date.now()), created: new Date().toISOString() };
    setRecordings((all) => [rec, ...all]);
    setScreen({ name: "result", id: rec.id });
  };

  const updateRecording = (rec: Recording) => setRecordings((all) => all.map((r) => (r.id === rec.id ? rec : r)));

  const current = screen.name === "result" ? recordings.find((r) => r.id === screen.id) : undefined;
  const home = () => setScreen({ name: "home" });

  return (
    <div className="min-h-dvh lg:pl-[304px]">
      <Sidebar
        active={screen.name === "settings" ? "settings" : screen.name === "home" ? "home" : undefined}
        recordings={recordings}
        openId={screen.name === "result" ? screen.id : undefined}
        onNav={(t) => setScreen(t === "home" ? { name: "home" } : { name: "settings" })}
        onRecord={() => setScreen({ name: "record" })}
        onOpen={(id) => setScreen({ name: "result", id })}
      />
    <div className="mx-auto min-h-dvh max-w-[480px] px-4 pt-[max(16px,env(safe-area-inset-top))] pb-32 lg:max-w-[1120px] lg:px-10 lg:pt-8 lg:pb-12">
      {screen.name === "home" && <Home recordings={recordings} onOpen={(id) => setScreen({ name: "result", id })} />}
      {screen.name === "record" && (
        <Record
          defaultPair={local.pair}
          pairs={server?.pairs}
          engine={engine}
          onClose={home}
          onDone={addRecording}
        />
      )}
      {screen.name === "result" &&
        (current ? (
          <ResultScreen rec={current} engines={engines} onBack={home} onUpdate={updateRecording} />
        ) : (
          <Home recordings={recordings} onOpen={(id) => setScreen({ name: "result", id })} />
        ))}
      {screen.name === "settings" && (
        <Settings
          local={local}
          onLocal={setLocal}
          server={server}
          serverError={serverError}
          engine={engine}
          count={recordings.length}
          onClear={() => setRecordings([])}
        />
      )}

      {screen.name !== "record" && (
        <div className="lg:hidden">
        <BottomNav
          active={screen.name === "settings" ? "settings" : screen.name === "home" ? "home" : undefined}
          onNav={(t) => setScreen(t === "home" ? { name: "home" } : { name: "settings" })}
          onRecord={() => setScreen({ name: "record" })}
        />
        </div>
      )}
    </div>
    </div>
  );
}
