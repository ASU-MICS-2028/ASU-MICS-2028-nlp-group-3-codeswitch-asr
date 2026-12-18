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
import { InsightsScreen } from "./screens/Insights";
import { Record } from "./screens/Record";
import { ResultScreen } from "./screens/Result";
import { Settings } from "./screens/Settings";

type Screen = { name: "home" | "record" | "settings" | "insights" } | { name: "result"; id: string };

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
  // Same rule for the speech model; the shadow must be available and differ from the active model.
  const models = server?.models ?? [];
  const model = models.find((m) => m.id === local.model && m.available)?.id ?? server?.default_model ?? local.model ?? "lora";
  const shadow = models.find((m) => m.id === local.shadow && m.available && m.id !== model)?.id ?? "";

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
        active={screen.name === "settings" || screen.name === "home" || screen.name === "insights" ? screen.name : undefined}
        recordings={recordings}
        openId={screen.name === "result" ? screen.id : undefined}
        onNav={(t) => setScreen({ name: t })}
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
          models={models}
          opts={{ model, shadow, keepAudio: !!local.keepAudio }}
          onClose={home}
          onDone={addRecording}
        />
      )}
      {screen.name === "result" &&
        (current ? (
          <ResultScreen rec={current} engines={engines} models={models} onBack={home} onUpdate={updateRecording} />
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
          model={model}
          shadow={shadow}
          count={recordings.length}
          onClear={() => setRecordings([])}
          onInsights={() => setScreen({ name: "insights" })}
        />
      )}
      {screen.name === "insights" && <InsightsScreen models={models} />}

      {screen.name !== "record" && (
        <div className="lg:hidden">
        <BottomNav
          active={screen.name === "settings" || screen.name === "insights" ? "settings" : screen.name === "home" ? "home" : undefined}
          onNav={(t) => setScreen({ name: t })}
          onRecord={() => setScreen({ name: "record" })}
        />
        </div>
      )}
    </div>
    </div>
  );
}
