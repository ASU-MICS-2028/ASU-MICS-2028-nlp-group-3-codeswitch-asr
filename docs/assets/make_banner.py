"""Build the animated README banner (banner.svg) and a GIF copy (banner.gif).

    python docs/assets/make_banner.py            # writes banner.svg
    python docs/assets/make_banner.py --gif      # also renders banner.gif (needs google-chrome + ffmpeg)

Story (8-second loop):
  0.0-4.0 s  the patient speaks (sound bars move, "speaking" indicator)
  0.6-3.8 s  words stream onto the draft clinical note as they are recognised
  4.2-5.0 s  each word gets its language tag (tw / en)
  5.2 s      the switch point is marked
  5.8 s      the English draft appears
  7.6-8.0 s  fade out, loop
"""
import argparse
import os
import random
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DUR = 8.0
W, H = 900, 304

WORDS = [("Me", 0, "tw"), ("tirim", 40, "tw"), ("yɛ", 98, "tw"), ("me", 134, "tw"), ("ya", 174, "tw"),
         ("since", 218, "en"), ("yesterday", 276, "en")]
WORD_COLOUR = {"tw": "#15803d", "en": "#1d4ed8"}
TAG_COLOUR = {"tw": "#86efac", "en": "#93c5fd"}


def k(t):
    """Seconds -> keyTime fraction."""
    return f"{max(0.0, min(1.0, t / DUR)):.4f}"


def appear(t_in, t_out=7.6, fade=0.25):
    """Opacity animation: hidden, fade in at t_in, hold, fade out at t_out."""
    return (f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k(t_in)};{k(t_in + fade)};{k(t_out)};{k(t_out + 0.35)};1" '
            f'dur="{DUR}s" repeatCount="indefinite"/>')


def bars():
    """Sound bars that move while the patient speaks (0-4 s), then settle."""
    rnd = random.Random(7)
    out = []
    steps = [i * 0.2 for i in range(21)]  # 0.0 .. 4.0 s
    for b in range(10):
        heights = [rnd.randint(10, 40) for _ in steps] + [6, 6]
        times = steps + [4.3, DUR]
        hv = ";".join(str(h) for h in heights)
        yv = ";".join(str(-h / 2) for h in heights)
        kt = ";".join(k(t) for t in times)
        out.append(
            f'<rect x="{b * 11}" y="-3" width="6" height="6" rx="3">'
            f'<animate attributeName="height" values="{hv}" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{yv}" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/></rect>')
    return "\n      ".join(out)


def words():
    out = []
    for i, (w, x, lang) in enumerate(WORDS):
        t_word = 0.6 + i * 0.47
        t_tag = 4.2 + i * 0.11
        out.append(f'<g opacity="0">{appear(t_word)}<text x="{x}" class="word" fill="{WORD_COLOUR[lang]}">{w}</text></g>')
        out.append(f'<g opacity="0">{appear(t_tag)}<rect x="{x}" y="9" width="24" height="14" rx="4" '
                   f'fill="{TAG_COLOUR[lang]}"/><text x="{x + 5}" y="20" class="tag">{lang}</text></g>')
    # typing cursor that follows the newest word, then disappears
    xs = [x + 8 * len(w) + 22 for w, x, _ in WORDS]
    times = [0.6 + i * 0.47 for i in range(len(WORDS))]
    xv = ";".join(str(v) for v in [0] + xs + [xs[-1], xs[-1]])
    kt = ";".join(k(t) for t in [0] + times + [4.0, DUR])
    out.append(f'<rect x="0" y="-18" width="2.5" height="22" fill="#0f766e">'
               f'<animate attributeName="x" values="{xv}" keyTimes="{kt}" calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values="1;0;1;0;1;0;1;0;0;0" '
               f'keyTimes="0;{k(0.5)};{k(1)};{k(1.5)};{k(2)};{k(2.5)};{k(3)};{k(3.5)};{k(4)};1" '
               f'calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"/></rect>')
    return "\n        ".join(out)


SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Animated banner: a patient speaks mixed Twi and English, the words stream onto a draft clinical note, each is tagged with its language, the switch point is marked and an English draft appears for clinician review">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#042f2e"/><stop offset="1" stop-color="#0f172a"/></linearGradient>
    <linearGradient id="ecgFade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#2dd4bf" stop-opacity="0"/><stop offset="0.15" stop-color="#2dd4bf" stop-opacity="0.9"/>
      <stop offset="0.85" stop-color="#2dd4bf" stop-opacity="0.9"/><stop offset="1" stop-color="#2dd4bf" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    .title {{ font: 700 26px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #f0fdfa; }}
    .sub   {{ font: 400 14px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #99f6e4; }}
    .word  {{ font: 600 20px 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .tag   {{ font: 700 10px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #0f172a; }}
    .small {{ font: 600 11px 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .legend {{ font: 500 12px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #cbd5e1; }}
  </style>
  <rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>

  <g transform="translate(40,30)"><circle cx="20" cy="20" r="20" fill="#14b8a6"/>
    <path d="M16 9 h8 v7 h7 v8 h-7 v7 h-8 v-7 h-7 v-8 h7 z" fill="#f0fdfa"/></g>
  <text x="96" y="50" class="title">Code-switched speech recognition for Ghanaian clinics</text>
  <text x="96" y="72" class="sub">English mixed with Twi, Ewe and Ga · Whisper + n-gram models · ICS554 NLP · Ashesi University</text>

  <path d="M20 112 H200 L215 112 L225 92 L237 134 L249 100 L258 112 H420 L435 112 L445 92 L457 134 L469 100 L478 112 H640 L655 112 L665 92 L677 134 L689 100 L698 112 H880"
        fill="none" stroke="url(#ecgFade)" stroke-width="2.5" stroke-linejoin="round" stroke-dasharray="1100" stroke-dashoffset="1100">
    <animate attributeName="stroke-dashoffset" values="1100;0;0" keyTimes="0;0.6;1" dur="2.66667s" repeatCount="indefinite"/>
  </path>

  <!-- Patient -->
  <g transform="translate(40,148)">
    <rect x="0" y="0" width="236" height="96" rx="14" fill="#134e4a" stroke="#2dd4bf" stroke-opacity="0.5"/>
    <path d="M28 96 L22 112 L46 96 Z" fill="#134e4a"/>
    <!-- patient avatar -->
    <g transform="translate(14,14)"><circle cx="13" cy="13" r="13" fill="#5eead4"/>
      <circle cx="13" cy="10" r="5" fill="#134e4a"/><path d="M4 23 a9 7 0 0 1 18 0 z" fill="#134e4a"/></g>
    <text x="48" y="25" class="small" fill="#ccfbf1">PATIENT</text>
    <text x="48" y="39" class="small" fill="#5eead4">Twi + English</text>
    <g opacity="0">{speaking}<circle cx="168" cy="21" r="4" fill="#f87171"><animate attributeName="opacity" values="1;0.2;1" dur="0.8s" repeatCount="indefinite"/></circle>
      <text x="177" y="25" class="small" fill="#fecaca">speaking</text></g>
    <g transform="translate(20,68)" fill="#2dd4bf">
      {bars}
    </g>
  </g>

  <g transform="translate(288,196)">
    <path d="M0 0 H38" stroke="#5eead4" stroke-width="3" stroke-dasharray="6 6"><animate attributeName="stroke-dashoffset" values="12;0" dur="0.8s" repeatCount="indefinite"/></path>
    <path d="M38 -7 L50 0 L38 7 Z" fill="#5eead4"/>
  </g>

  <!-- Draft clinical note -->
  <g transform="translate(346,140)">
    <rect x="0" y="0" width="514" height="120" rx="12" fill="#f8fafc"/>
    <rect x="0" y="0" width="514" height="28" rx="12" fill="#e2e8f0"/><rect x="0" y="16" width="514" height="12" fill="#e2e8f0"/>
    <text x="14" y="19" class="small" fill="#334155">CLINICAL NOTE · DRAFT</text>
    <g transform="translate(346,7)"><rect x="0" y="0" width="156" height="16" rx="8" fill="#fef3c7" stroke="#f59e0b"/>
      <circle cx="10" cy="8" r="3" fill="#f59e0b"><animate attributeName="opacity" values="1;0.2;1" dur="1s" repeatCount="indefinite"/></circle>
      <text x="18" y="12" class="tag" style="fill:#92400e">NEEDS CLINICIAN REVIEW</text></g>
    <g transform="translate(16,62)">
        {words}
      <g opacity="0">{switch}<line x1="210" y1="-24" x2="210" y2="28" stroke="#d97706" stroke-width="2" stroke-dasharray="4 3"/>
        <text x="170" y="-28" class="small" fill="#b45309">switch point</text></g>
      <g opacity="0">{english}<text x="0" y="46" class="small" fill="#64748b">English draft:</text>
        <text x="86" y="46" class="small" fill="#334155">"My head has been hurting since yesterday"</text></g>
    </g>
  </g>

  <g transform="translate(40,286)" class="legend">
    <rect x="0" y="-10" width="12" height="12" rx="3" fill="#93c5fd"/><text x="18" y="0">English</text>
    <rect x="90" y="-10" width="12" height="12" rx="3" fill="#86efac"/><text x="108" y="0">Twi</text>
    <rect x="160" y="-10" width="12" height="12" rx="3" fill="#fcd34d"/><text x="178" y="0">Ewe</text>
    <rect x="232" y="-10" width="12" height="12" rx="3" fill="#c4b5fd"/><text x="250" y="0">Ga</text>
    <text x="330" y="0" style="fill:#5eead4">Research prototype · every transcript is checked by a clinician</text>
  </g>
</svg>
"""


def build_svg():
    return SVG.format(W=W, H=H, bars=bars(), words=words(),
                      speaking=appear(0.0, t_out=4.0, fade=0.1),
                      switch=appear(5.2), english=appear(5.8))


def render_gif(svg_text, out_gif, fps=12.5):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    tmp = tempfile.mkdtemp()
    n = int(DUR * fps)
    for i in range(n):
        t = i / fps
        frame_svg = svg_text.replace(
            "</svg>", f"<script>document.documentElement.pauseAnimations();"
                      f"document.documentElement.setCurrentTime({t:.3f});</script></svg>")
        path = os.path.join(tmp, "f.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(frame_svg)
        subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        f"--window-size={W},{H}", f"--screenshot={tmp}/f{i:04d}.png", path],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pal = os.path.join(tmp, "pal.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%04d.png",
                    "-vf", "palettegen=max_colors=256:stats_mode=full", pal], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%04d.png",
                    "-i", pal, "-lavfi", "paletteuse=dither=sierra2_4a", "-loop", "0", out_gif], check=True)
    shutil.rmtree(tmp)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--gif", action="store_true")
    a = p.parse_args()
    svg = build_svg()
    with open(os.path.join(HERE, "banner.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote banner.svg")
    if a.gif:
        render_gif(svg, os.path.join(HERE, "banner.gif"))
        print("wrote banner.gif")
