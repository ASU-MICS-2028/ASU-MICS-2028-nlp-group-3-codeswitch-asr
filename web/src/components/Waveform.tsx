import { useEffect, useRef } from "react";

const BAR_W = 4;
const GAP = 3;

/**
 * Scrolling level meter: each animation frame pushes the current loudness (RMS)
 * from the AnalyserNode, so the bars read like a voice-memo waveform.
 * With no analyser (idle) or when paused it just holds / shows a flat line.
 */
export function Waveform({ analyser, running }: { analyser: AnalyserNode | null; running: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const levels = useRef<number[]>([]);

  useEffect(() => {
    const c = canvas.current!;
    const ctx = c.getContext("2d")!;
    const buf = analyser ? new Float32Array(analyser.fftSize) : null;
    let raf = 0;

    const draw = () => {
      const dpr = window.devicePixelRatio || 1;
      const w = c.clientWidth;
      const h = c.clientHeight;
      if (c.width !== w * dpr || c.height !== h * dpr) {
        c.width = w * dpr;
        c.height = h * dpr;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      const count = Math.floor(w / (BAR_W + GAP));
      if (analyser && buf && running) {
        analyser.getFloatTimeDomainData(buf);
        let sum = 0;
        for (const v of buf) sum += v * v;
        const rms = Math.sqrt(sum / buf.length);
        levels.current.push(Math.min(1, rms * 4));
        if (levels.current.length > count) levels.current.splice(0, levels.current.length - count);
      }

      ctx.fillStyle = getComputedStyle(c).getPropertyValue("--color-accent").trim() || "#f26b3a";
      const data = levels.current;
      for (let i = 0; i < count; i++) {
        // right-align the history so new bars appear on the right
        const lvl = data[data.length - count + i] ?? 0;
        const bh = Math.max(4, lvl * h);
        const x = i * (BAR_W + GAP);
        ctx.globalAlpha = data.length - count + i < 0 ? 0.25 : 1;
        ctx.beginPath();
        ctx.roundRect(x, (h - bh) / 2, BAR_W, bh, BAR_W / 2);
        ctx.fill();
      }
      raf = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(raf);
  }, [analyser, running]);

  return <canvas ref={canvas} className="h-24 w-full" aria-hidden />;
}
