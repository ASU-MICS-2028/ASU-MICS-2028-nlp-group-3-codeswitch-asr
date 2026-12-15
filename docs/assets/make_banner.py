"""Build the animated README banner (banner.svg) and a GIF copy (banner.gif).

    python docs/assets/make_banner.py            # writes banner.svg
    python docs/assets/make_banner.py --gif      # also renders banner.gif (needs google-chrome + ffmpeg)
    python docs/assets/make_banner.py --frame 3  # one still at 3 s, for checking

The banner shows the pipeline as a process, in an 8-second loop:
  Step 1  the patient speaks: mouth moves, sound waves pulse            0.0-4.0 s
  Step 2  each spoken word goes into Whisper as sound; a pulse carries the
          text to the note, where the written word drops into place                                            0.5-4.2 s
  Step 3  the character n-gram tagger labels each word (tw / en) and
          the switch point is marked                                     4.3-5.6 s
  Step 4  the English draft appears, for clinician review                5.8-7.6 s
"""
import argparse
import os
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DUR = 8.0
W, H = 900, 322
END = 7.6  # everything fades out here, then the loop restarts

MOUTH = (128, 214)          # where words leave the patient
CHIP = (322, 214)           # centre of the Whisper step
NOTE_X, WORD_Y = 436, 212   # first word slot on the clinical note
WORDS = [("Me", 0, "tw"), ("tirim", 40, "tw"), ("yɛ", 98, "tw"), ("me", 134, "tw"), ("ya", 174, "tw"),
         ("since", 218, "en"), ("yesterday", 276, "en")]
WORD_COLOUR = {"tw": "#15803d", "en": "#1d4ed8"}
TAG_COLOUR = {"tw": "#86efac", "en": "#93c5fd"}
STEPS = [("1", "Patient speaks", 0.0, 4.0),
         ("2", "Whisper transcribes", 0.5, 4.3),
         ("3", "n-grams tag languages", 4.3, 5.6),
         ("4", "English draft → review", 5.8, END)]


def k(t):
    return f"{max(0.0, min(1.0, t / DUR)):.4f}"


def appear(t_in, t_out=END, fade=0.2):
    return (f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k(t_in)};{k(t_in + fade)};{k(t_out)};{k(t_out + 0.3)};1" '
            f'dur="{DUR}s" repeatCount="indefinite"/>')


def stepper():
    out = []
    for i, (num, label, t0, t1) in enumerate(STEPS):
        x = 40 + i * 210
        out.append(f'<g transform="translate({x},92)">'
                   f'<rect width="192" height="30" rx="15" fill="#123b3a" stroke="#2dd4bf" stroke-opacity="0.35"/>'
                   f'<rect width="192" height="30" rx="15" fill="#14b8a6" opacity="0">{appear(t0, t1, 0.15)}</rect>'
                   f'<circle cx="16" cy="15" r="10" fill="#042f2e"/>'
                   f'<text x="16" y="19" text-anchor="middle" class="num">{num}</text>'
                   f'<text x="32" y="19.5" class="step">{label}</text></g>')
        if i < len(STEPS) - 1:
            ax = x + 194
            out.append(f'<path d="M{ax} 107 h10 m-4 -4 l4 4 l-4 4" stroke="#5eead4" stroke-width="2" fill="none"/>')
    return "\n  ".join(out)


def patient():
    ry = ";".join(["1.5", "5", "2", "6", "1.5", "4.5", "2", "5.5", "1.5", "5", "2.5", "6", "1.5", "4", "2", "5", "1.5",
                   "1.5", "1.5"])
    times = [i * 0.25 for i in range(17)] + [4.1, DUR]
    kt = ";".join(k(t) for t in times)
    waves = []
    for j, r in enumerate((14, 24, 34)):
        waves.append(
            f'<path d="M{MOUTH[0] + r} {MOUTH[1] - r * 0.8} a{r} {r} 0 0 1 0 {r * 1.6}" fill="none" stroke="#5eead4" '
            f'stroke-width="2.5" stroke-linecap="round" opacity="0">'
            f'<animate attributeName="opacity" values="0;0.9;0" dur="0.8s" begin="{j * 0.2}s" repeatCount="indefinite"/>'
            f'</path>')
    waves_g = f'<g opacity="0">{appear(0.0, 4.0, 0.1)}{"".join(waves)}</g>'
    return f"""
  <g>
    <rect x="40" y="140" width="200" height="150" rx="16" fill="#0f3d3b" stroke="#2dd4bf" stroke-opacity="0.4"/>
    <text x="56" y="162" class="label">PATIENT · Twi + English</text>
    <path d="M70 284 C70 252 92 238 118 238 C144 238 166 252 166 284 Z" fill="#14b8a6"/>
    <path d="M108 238 L118 256 L128 238 Z" fill="#f0fdfa"/>
    <circle cx="118" cy="206" r="30" fill="#a0673e"/>
    <path d="M88 204 C84 170 152 170 148 204 C146 190 136 182 118 182 C100 182 90 190 88 204 Z" fill="#1f2937"/>
    <circle cx="107" cy="202" r="3" fill="#1f2937"/>
    <circle cx="129" cy="202" r="3" fill="#1f2937"/>
    <ellipse cx="{MOUTH[0] - 10}" cy="{MOUTH[1] + 2}" rx="7" ry="1.5" fill="#4a1d0f">
      <animate attributeName="ry" values="{ry}" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/>
    </ellipse>
    {waves_g}
  </g>"""


def chip():
    dots = "".join(
        f'<circle cx="{CHIP[0] - 12 + 12 * i}" cy="{CHIP[1] + 8}" r="3" fill="#99f6e4">'
        f'<animate attributeName="opacity" values="0.2;1;0.2" dur="0.9s" begin="{i * 0.3}s" repeatCount="indefinite"/></circle>'
        for i in range(3))
    return f"""
  <g>
    <rect x="{CHIP[0] - 62}" y="{CHIP[1] - 30}" width="124" height="60" rx="12" fill="#0f3d3b" stroke="#2dd4bf" stroke-opacity="0.4"/>
    <rect x="{CHIP[0] - 62}" y="{CHIP[1] - 30}" width="124" height="60" rx="12" fill="none" stroke="#5eead4" stroke-width="2" opacity="0">{appear(0.5, 4.3, 0.15)}</rect>
    <text x="{CHIP[0]}" y="{CHIP[1] - 8}" text-anchor="middle" class="chiplabel">Whisper ASR</text>
    <g opacity="0">{appear(0.5, 4.3, 0.15)}{dots}</g>
    <path d="M246 {CHIP[1]} H{CHIP[0] - 66}" stroke="#5eead4" stroke-width="2" stroke-dasharray="5 5"><animate attributeName="stroke-dashoffset" values="10;0" dur="0.6s" repeatCount="indefinite"/></path>
    <path d="M{CHIP[0] + 66} {CHIP[1]} H414" stroke="#5eead4" stroke-width="2" stroke-dasharray="5 5"><animate attributeName="stroke-dashoffset" values="10;0" dur="0.6s" repeatCount="indefinite"/></path>
  </g>"""


def flying_words():
    """Each word: a sound token leaves the mouth and enters Whisper, then the written word comes out
    of Whisper and slides into its place on the note."""
    out = []
    left_in = (CHIP[0] - 74, CHIP[1] - 8)    # where the sound token disappears into Whisper
    right_out = CHIP[0] + 70                 # where the written word comes out
    for i, (w, x, lang) in enumerate(WORDS):
        fx, fy = NOTE_X + x, WORD_Y
        t0 = 0.5 + i * 0.5
        # Phase A: sound token (pill with three bars) from mouth to Whisper
        sx0, sy0 = MOUTH[0] + 10, MOUTH[1] - 8
        vals_a = f"0,0;0,0;{left_in[0] - sx0},{left_in[1] - sy0};{left_in[0] - sx0},{left_in[1] - sy0}"
        kt_a = f"0;{k(t0)};{k(t0 + 0.32)};1"
        out.append(
            f'<g transform="translate({sx0},{sy0})"><g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k(t0)};{k(t0 + 0.05)};{k(t0 + 0.28)};{k(t0 + 0.34)};1" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" values="{vals_a}" keyTimes="{kt_a}" '
            f'dur="{DUR}s" repeatCount="indefinite"/>'
            f'<rect width="30" height="16" rx="8" fill="#5eead4"/>'
            f'<rect x="8" y="5" width="2.5" height="6" rx="1" fill="#042f2e"/><rect x="14" y="3" width="2.5" height="10" rx="1" fill="#042f2e"/>'
            f'<rect x="20" y="5" width="2.5" height="6" rx="1" fill="#042f2e"/></g></g>')
        # Phase B: a text pulse runs from Whisper to the note, then the written word drops into its slot
        tb = t0 + 0.34
        px0, px1 = CHIP[0] + 66, 414
        out.append(
            f'<circle cx="{px0}" cy="{CHIP[1]}" r="5" fill="#f0fdfa" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k(tb)};{k(tb + 0.02)};{k(tb + 0.18)};{k(tb + 0.22)};1" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cx" values="{px0};{px0};{px1};{px1}" keyTimes="0;{k(tb)};{k(tb + 0.2)};1" '
            f'dur="{DUR}s" repeatCount="indefinite"/></circle>')
        td = tb + 0.2
        out.append(
            f'<g transform="translate({fx},{fy})"><g opacity="0">{appear(td, END, 0.12)}'
            f'<animateTransform attributeName="transform" type="translate" values="0,-16;0,-16;0,0;0,0" '
            f'keyTimes="0;{k(td)};{k(td + 0.22)};1" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<text class="word" fill="{WORD_COLOUR[lang]}">{w}</text></g></g>')
        t_tag = 4.4 + i * 0.12
        out.append(f'<g opacity="0">{appear(t_tag)}<rect x="{fx}" y="{fy + 9}" width="24" height="14" rx="4" '
                   f'fill="{TAG_COLOUR[lang]}"/><text x="{fx + 5}" y="{fy + 20}" class="tag">{lang}</text></g>')
    return "\n  ".join(out)


def note():
    sx = NOTE_X + 210
    return f"""
  <g>
    <rect x="420" y="140" width="440" height="150" rx="14" fill="#f8fafc"/>
    <path d="M420 154 a14 14 0 0 1 14 -14 h412 a14 14 0 0 1 14 14 v16 h-440 z" fill="#e2e8f0"/>
    <text x="436" y="160" class="small" fill="#334155">CLINICAL NOTE · DRAFT</text>
    <g transform="translate(688,147)"><rect width="160" height="17" rx="8.5" fill="#fef3c7" stroke="#f59e0b"/>
      <circle cx="11" cy="8.5" r="3" fill="#f59e0b"><animate attributeName="opacity" values="1;0.2;1" dur="1s" repeatCount="indefinite"/></circle>
      <text x="19" y="12.5" class="tag" style="fill:#92400e">NEEDS CLINICIAN REVIEW</text></g>
    <g opacity="0">{appear(5.3)}<line x1="{sx}" y1="{WORD_Y - 26}" x2="{sx}" y2="{WORD_Y + 26}" stroke="#d97706" stroke-width="2" stroke-dasharray="4 3"/>
      <text x="{sx - 38}" y="{WORD_Y - 30}" class="small" fill="#b45309">switch point</text></g>
    <g opacity="0">{appear(5.9)}<line x1="436" y1="{WORD_Y + 36}" x2="844" y2="{WORD_Y + 36}" stroke="#e2e8f0"/>
      <text x="436" y="{WORD_Y + 58}" class="small" fill="#64748b">English draft:</text>
      <text x="522" y="{WORD_Y + 58}" class="small" fill="#334155">"My head has been hurting since yesterday"</text></g>
  </g>"""


def build_svg():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Animated process: 1 a patient speaks mixed Twi and English; 2 each word flies through Whisper onto a draft clinical note; 3 n-grams tag each word's language and mark the switch point; 4 an English draft appears for clinician review">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#042f2e"/><stop offset="1" stop-color="#0f172a"/></linearGradient></defs>
  <style>
    .title {{ font: 700 26px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #f0fdfa; }}
    .sub {{ font: 400 14px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #99f6e4; }}
    .step {{ font: 600 12.5px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #f0fdfa; }}
    .num {{ font: 700 12px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #5eead4; }}
    .label {{ font: 700 10.5px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #99f6e4; letter-spacing: 0.5px; }}
    .chiplabel {{ font: 700 13px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #f0fdfa; }}
    .word {{ font: 600 20px 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .tag {{ font: 700 10px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #0f172a; }}
    .small {{ font: 600 11px 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .legend {{ font: 500 12px 'Segoe UI', Helvetica, Arial, sans-serif; fill: #cbd5e1; }}
  </style>
  <rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>
  <g transform="translate(40,26)"><circle cx="20" cy="20" r="20" fill="#14b8a6"/>
    <path d="M16 9 h8 v7 h7 v8 h-7 v7 h-8 v-7 h-7 v-8 h7 z" fill="#f0fdfa"/></g>
  <text x="96" y="46" class="title">Code-switched speech recognition for Ghanaian clinics</text>
  <text x="96" y="68" class="sub">English mixed with Twi, Ewe and Ga · Whisper + n-gram models · ICS554 NLP · Ashesi University</text>
  {stepper()}
  {patient()}
  {chip()}
  {note()}
  {flying_words()}
  <g transform="translate(40,310)" class="legend">
    <rect x="0" y="-10" width="12" height="12" rx="3" fill="#93c5fd"/><text x="18" y="0">English</text>
    <rect x="90" y="-10" width="12" height="12" rx="3" fill="#86efac"/><text x="108" y="0">Twi</text>
    <rect x="160" y="-10" width="12" height="12" rx="3" fill="#fcd34d"/><text x="178" y="0">Ewe</text>
    <rect x="232" y="-10" width="12" height="12" rx="3" fill="#c4b5fd"/><text x="250" y="0">Ga</text>
    <text x="380" y="0" style="fill:#5eead4">Research prototype · every transcript is checked by a clinician</text>
  </g>
</svg>
"""


def render_frame(chrome, svg_text, t, out_png, tmp):
    path = os.path.join(tmp, "f.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg_text.replace("</svg>", "<script>document.documentElement.pauseAnimations();"
                                           f"document.documentElement.setCurrentTime({t:.3f});</script></svg>"))
    subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    f"--window-size={W},{H}", f"--screenshot={out_png}", path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def render_gif(svg_text, out_gif, fps=15):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    tmp = tempfile.mkdtemp()
    for i in range(int(DUR * fps)):
        render_frame(chrome, svg_text, i / fps, f"{tmp}/f{i:04d}.png", tmp)
    pal = os.path.join(tmp, "pal.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%04d.png",
                    "-vf", "palettegen=max_colors=256:stats_mode=full", pal], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%04d.png",
                    "-i", pal, "-lavfi", "paletteuse=dither=sierra2_4a", "-loop", "0", out_gif], check=True)
    shutil.rmtree(tmp)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--gif", action="store_true")
    p.add_argument("--frame", type=float, help="render one PNG at this time (seconds) for checking")
    a = p.parse_args()
    svg = build_svg()
    with open(os.path.join(HERE, "banner.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote banner.svg")
    if a.frame is not None:
        tmp = tempfile.mkdtemp()
        render_frame(shutil.which("google-chrome"), svg, a.frame, f"/tmp/frame_{a.frame}.png", tmp)
        print("wrote", f"/tmp/frame_{a.frame}.png")
    if a.gif:
        render_gif(svg, os.path.join(HERE, "banner.gif"))
        print("wrote banner.gif")
