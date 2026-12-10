"""Builds the profile's images into ../assets.

    python tools/build.py

SVGs: header, vexfetch, stack, tracks, footer (one dark theme, used on both GitHub themes).
Showcase: every PNG in tools/showcase-raw is framed into assets/showcase/<name>.jpg,
using the titles in SHOWCASE below.
"""
import base64
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape as esc

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
ICONS = Path(__file__).resolve().parent / "icons-src"
LOGO = OUT / "brand" / "logo.png"

# Brand: the logo's own colours.
INK = "#07090e"       # page black
TILE = "#111522"
LINE = "#1b2233"
ROYAL = "#0328c5"     # the ">" in the logo
AZURE = "#1f7fff"     # the thin bars in the logo
WHITE = "#f4f6fb"     # the "<" in the logo
MUTED = "#8a93a8"
DIM = "#4d566b"

SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', 'JetBrains Mono', 'SFMono-Regular', Consolas, Menlo, monospace"

PROFILE = dict(
    name="Vexalon",
    role="Full-Stack Developer",
    line="FiveM & RedM systems, web platforms and Discord bots.",
    discord="dek_vexalon",
    fetch=[
        ("role", "Full-Stack Developer"),
        ("game", "FiveM \u00b7 RedM \u00b7 QBCore \u00b7 ESX \u00b7 VORP Core"),
        ("web", "React \u00b7 Next.js \u00b7 Vite \u00b7 Tailwind CSS"),
        ("server", "Node.js \u00b7 Bun \u00b7 Express \u00b7 Prisma"),
        ("data", "MySQL \u00b7 MariaDB \u00b7 PostgreSQL \u00b7 MongoDB"),
        ("ops", "Docker \u00b7 Cloudflare \u00b7 Git"),
        ("design", "Figma \u00b7 Photoshop \u00b7 Blender"),
        ("status", "open to work & freelance"),
        ("discord", "dek_vexalon"),
    ],
    tracks=[  # (title, artist, YouTube video id; its thumbnail sits in tools/covers-src)
        ("One Of The Girls", "The Weeknd", "I7IYfWhHGZw"),
        ("Dangerous", "Kansy", "fnupx2gX_bw"),
        ("Congratulations", "Post Malone", "QNaiifZiNdA"),
    ],
    communities=["Onyx Community", "Yes City", "Sun City", "War City SS1–SS3",
                 "Twisty City", "Inception Town", "Festival City SS2", "Ekkamai City"],
)

STACK = [
    ("Game", [("FiveM", "exe_FiveM.png"), ("RedM", "exe_RedM.png"), ("Lua", "logos__lua.svg"),
              ("QBCore", "pf_qbcore.png"), ("ESX", "pf_esx.png"), ("VORP Core", "pf_vorp-core.png"),
              ("OpenIV", "pf_OpenIV.png")]),
    ("Languages", [("TypeScript", "logos__typescript-icon.svg"), ("JavaScript", "logos__javascript.svg"),
                   ("Python", "logos__python.svg"), ("Java", "logos__java.svg"), ("C++", "logos__c-plusplus.svg"),
                   ("HTML", "logos__html-5.svg"), ("CSS", "logos__css-3.svg")]),
    ("Frontend", [("React", "logos__react.svg"), ("Next.js", "si_next.svg"), ("Vite", "logos__vitejs.svg"),
                  ("Tailwind", "logos__tailwindcss-icon.svg"), ("jQuery", "si_jquery.svg"),
                  ("Figma", "logos__figma.svg")]),
    ("Backend", [("Node.js", "logos__nodejs-icon.svg"), ("Bun", "logos__bun.svg"), ("Express", "si_express.svg"),
                 ("Prisma", "si_prisma.svg"), ("Discord.js", "si_discordjs.svg")]),
    ("Database", [("MySQL", "logos__mysql-icon.svg"), ("MariaDB", "logos__mariadb-icon.svg"),
                  ("PostgreSQL", "logos__postgresql.svg"), ("MongoDB", "logos__mongodb-icon.svg")]),
    ("Tools", [("Docker", "logos__docker-icon.svg"), ("Cloudflare", "logos__cloudflare-icon.svg"),
               ("Git", "logos__git-icon.svg"), ("GitHub", "si_github.svg"), ("Postman", "logos__postman-icon.svg"),
               ("VS Code", "logos__visual-studio-code.svg"), ("Photoshop", "logos__adobe-photoshop.svg"),
               ("Blender", "logos__blender.svg")]),
    ("AI & Chat", [("Claude", "logos__claude-icon.svg"), ("ChatGPT", "si_openai.svg"),
                   ("Gemini", "si_gemini.svg"), ("Discord", "logos__discord-icon.svg"),
                   ("LINE", "si_line.svg"), ("Telegram", "logos__telegram.svg")]),
]

# raw PNG name (without -N.png) -> (title, resource, tags)
SHOWCASE = {
    "admin": ("Admin Panel", "vexalon_admin", ["React", "TypeScript", "Lua"]),
    "agency": ("Agency Tablet", "vexalon_tablet-agency", ["React", "TypeScript", "Lua"]),
    "tablet-animals": ("Cat Care Tablet", "vexalon_tablet-animals", ["React", "TypeScript", "Lua"]),
    "animals": ("Animal Farm", "vexalon_animals-normal", ["React", "TypeScript", "Lua"]),
    "stars": ("Plucking Stars Event", "vexalon_event-plucking-stars", ["React", "TypeScript", "Lua"]),
    "overlay": ("Video Overlay", "vexalon_video-overlay", ["React", "TypeScript", "Lua"]),
    "logs": ("Azael Logs", "vexalon-azael-logs", ["React", "Bun", "TypeScript"]),
}


# ---------------------------------------------------------------- helpers
def svg_open(w, h, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">')


def data_uri(path, px=96):
    if path.suffix == ".svg":
        return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()
    im = Image.open(path).convert("RGBA")
    if path.name == "pf_esx.png":  # black lettering: make it white for the dark tiles
        pix = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = pix[x, y]
                if a and max(r, g, b) < 90:
                    pix[x, y] = (244, 246, 251, a)
    if path.name == "pf_OpenIV.png":  # trim the white frame around the badge
        im = im.crop((int(im.width * .1), int(im.height * .1), int(im.width * .9), int(im.height * .9)))
    im.thumbnail((px, px), Image.LANCZOS)
    buf = BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def logo_uri(px=256):
    return data_uri(LOGO, px)


def backdrop(w, h, glow_x, glow_y, glow_r=0.55, grid=True):
    g = f'<rect width="{w}" height="{h}" fill="url(#grid)"/>' if grid else ""
    return f"""<defs>
  <radialGradient id="glow" cx="{glow_x}" cy="{glow_y}" r="{glow_r}">
    <stop offset="0" stop-color="{ROYAL}" stop-opacity="0.38"/>
    <stop offset="0.55" stop-color="{ROYAL}" stop-opacity="0.08"/>
    <stop offset="1" stop-color="{ROYAL}" stop-opacity="0"/>
  </radialGradient>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
    <path d="M40 0 H0 V40" fill="none" stroke="#ffffff" stroke-opacity="0.035"/>
  </pattern>
  <clipPath id="card"><rect width="{w}" height="{h}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#card)">
  <rect width="{w}" height="{h}" fill="{INK}"/>{g}
  <rect width="{w}" height="{h}" fill="url(#glow)"/>
</g>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="17.5" fill="none" stroke="{LINE}"/>"""


# ---------------------------------------------------------------- header
def header():
    w, h = 1200, 320
    p = PROFILE
    # thin azure bars at 45 degrees, echoing the logo, drifting slowly
    bars = ""
    for x, op, dur in [(990, 0.55, 7), (1070, 0.3, 9), (1140, 0.16, 11)]:
        bars += (f'<rect x="{x}" y="-60" width="10" height="440" rx="5" fill="{AZURE}" opacity="{op}" '
                 f'transform="rotate(45 {x} 160)"><animate attributeName="y" values="-60;-20;-60" dur="{dur}s" '
                 f'repeatCount="indefinite"/></rect>')
    return f"""{svg_open(w, h, f"{p['name']}, {p['role']}. {p['line']}")}
{backdrop(w, h, 0.14, 0.5, 0.5)}
<defs>
  <linearGradient id="fadeR" x1="0" x2="1"><stop offset="0.55" stop-color="#fff" stop-opacity="0"/><stop offset="0.9" stop-color="#fff" stop-opacity="1"/></linearGradient>
  <mask id="barmask"><rect width="{w}" height="{h}" fill="url(#fadeR)"/></mask>
</defs>
<g clip-path="url(#card)"><g mask="url(#barmask)">{bars}</g></g>
<image x="64" y="50" width="220" height="220" href="{logo_uri(320)}"/>
<g font-family="{SANS}">
  <text x="330" y="104" font-family="{MONO}" font-size="14" letter-spacing="4" fill="{AZURE}">FULL-STACK DEVELOPER</text>
  <text x="324" y="184" font-size="86" font-weight="800" letter-spacing="-2" fill="{WHITE}">{p['name']}</text>
  <text x="330" y="224" font-size="19" fill="{MUTED}">{esc(p['line'])}</text>
  <g transform="translate(330 248)">
    <rect width="148" height="30" rx="15" fill="{ROYAL}" fill-opacity="0.22" stroke="{AZURE}" stroke-opacity="0.45"/>
    <circle cx="18" cy="15" r="4" fill="{AZURE}"/>
    <circle cx="18" cy="15" r="4" fill="none" stroke="{AZURE}">
      <animate attributeName="r" values="4;11" dur="2s" repeatCount="indefinite"/>
      <animate attributeName="stroke-opacity" values="0.9;0" dur="2s" repeatCount="indefinite"/>
    </circle>
    <text x="32" y="20" font-size="13" font-weight="600" fill="{WHITE}">Open to work</text>
    <rect x="160" width="200" height="30" rx="15" fill="none" stroke="{LINE}"/>
    <text x="178" y="20" font-family="{MONO}" font-size="12.5" fill="{MUTED}">discord \u00b7 <tspan fill="{WHITE}">{p['discord']}</tspan></text>
  </g>
</g>
</svg>
"""


# ---------------------------------------------------------------- vexfetch
def ascii_logo(cols=58, rows=32):
    """The logo as coloured ASCII, neofetch style."""
    im = Image.open(LOGO).convert("RGBA").resize((cols, rows), Image.LANCZOS)
    ramp = " .:-=+*#%@"
    out = []
    for y in range(rows):
        line = []
        for x in range(cols):
            r, g, b, a = im.getpixel((x, y))
            if a < 40:
                line.append((" ", None))
                continue
            ch = "#" if a > 200 else ("+" if a > 120 else ":")
            col = WHITE if (r > 170 and g > 170) else (AZURE if g > 90 else "#2f5bff")
            line.append((ch, col))
        out.append(line)
    return out


def vexfetch():
    w, h = 1200, 470
    art_svg = ""
    for i, line in enumerate(ascii_logo()):
        spans, cur, buf = "", None, ""
        for ch, col in line + [("", "END")]:
            if col != cur and buf:
                spans += f'<tspan fill="{cur or INK}">{esc(buf)}</tspan>'
                buf = ""
            cur = col
            buf += ch
        art_svg += (f'<text x="52" y="{88 + i * 11.4:.1f}" xml:space="preserve" opacity="0">'
                    f'<animate attributeName="opacity" from="0" to="1" begin="{0.4 + i * 0.03:.3f}s" dur="0.15s" fill="freeze"/>'
                    f'{spans}</text>')

    rows = PROFILE["fetch"]
    info = (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="1.3s" dur="0.2s" fill="freeze"/>'
            f'<text x="560" y="108" font-size="18" font-weight="700"><tspan fill="{WHITE}">vexalon</tspan>'
            f'<tspan fill="{DIM}">@</tspan><tspan fill="{AZURE}">dev</tspan></text>'
            f'<rect x="560" y="122" width="580" height="1" fill="{LINE}"/></g>')
    for i, (k, v) in enumerate(rows):
        y = 156 + i * 28
        info += (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{1.45 + i * 0.1:.2f}s" '
                 f'dur="0.2s" fill="freeze"/>'
                 f'<text x="560" y="{y}" fill="{AZURE}">{esc(k)}</text>'
                 f'<text x="660" y="{y}" fill="{WHITE}">{esc(v)}</text></g>')
    sw = "".join(f'<rect x="{560 + i * 34}" y="{156 + len(rows) * 28 - 4}" width="28" height="12" rx="2" fill="{c}"/>'
                 for i, c in enumerate([ROYAL, "#2f5bff", AZURE, "#7fb2ff", WHITE, MUTED, DIM, TILE]))
    sw_t = 1.45 + len(rows) * 0.1
    return f"""{svg_open(w, h, "vexfetch: the Vexalon logo in ASCII next to my role, stack and contact.")}
{backdrop(w, h, 0.2, 0.55, 0.45, grid=False)}
<g font-family="{MONO}" font-size="13">
  <circle cx="30" cy="28" r="5.5" fill="#ff5f57"/><circle cx="48" cy="28" r="5.5" fill="#febc2e"/><circle cx="66" cy="28" r="5.5" fill="#28c840"/>
  <text x="{w // 2}" y="32" text-anchor="middle" fill="{DIM}">~/vexalon \u2014 vexfetch</text>
  <rect x="0" y="52" width="{w}" height="1" fill="{LINE}"/>
</g>
<g font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="0.4">{art_svg}</g>
<g font-family="{MONO}" font-size="15">{info}
  <g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{sw_t:.2f}s" dur="0.2s" fill="freeze"/>{sw}</g>
</g>
<g font-family="{MONO}" font-size="15" opacity="0">
  <animate attributeName="opacity" from="0" to="1" begin="{sw_t + 0.3:.2f}s" dur="0.1s" fill="freeze"/>
  <text x="560" y="{h - 30}" fill="{AZURE}">\u276f</text>
  <rect x="580" y="{h - 43}" width="9" height="17" fill="{WHITE}">
    <animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="1s" repeatCount="indefinite"/>
  </rect>
</g>
</svg>
"""


# ---------------------------------------------------------------- stack
def stack():
    tw, th, gap, left, top, rowh = 88, 88, 12, 176, 84, 108
    maxn = max(len(items) for _, items in STACK)
    w = left + maxn * (tw + gap) + 28
    h = top + len(STACK) * rowh + 6
    body = ""
    for r, (label, items) in enumerate(STACK):
        y = top + r * rowh
        body += (f'<text x="40" y="{y + 49}" font-family="{MONO}" font-size="13" letter-spacing="2" '
                 f'fill="{MUTED}">{esc(label.upper())}</text>')
        if r:
            body += f'<rect x="40" y="{y - 10}" width="{w - 80}" height="1" fill="{LINE}" opacity="0.6"/>'
        for i, (name, fn) in enumerate(items):
            x = left + i * (tw + gap)
            clip = ""
            if fn.startswith(("pf_", "exe_")):
                clip = f' clip-path="url(#ic{r}_{i})"'
                body += f'<clipPath id="ic{r}_{i}"><rect x="{x + 24}" y="{y + 12}" width="40" height="40" rx="9"/></clipPath>'
            body += (f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="14" fill="{TILE}" stroke="{LINE}"/>'
                     f'<image x="{x + 24}" y="{y + 12}" width="40" height="40" href="{data_uri(ICONS / fn)}"{clip} '
                     f'preserveAspectRatio="xMidYMid meet"/>'
                     f'<text x="{x + tw / 2}" y="{y + 74}" text-anchor="middle" font-family="{SANS}" font-size="12" '
                     f'font-weight="600" fill="{WHITE}">{esc(name)}</text>')
    label = "Tech stack. " + " ".join(f"{l}: " + ", ".join(n for n, _ in it) + "." for l, it in STACK)
    return f"""{svg_open(w, h, label)}
{backdrop(w, h, 0.0, 0.0, 0.7, grid=False)}
<text x="40" y="50" font-family="{SANS}" font-size="22" font-weight="800" fill="{WHITE}">Tech Stack</text>
<text x="{w - 40}" y="50" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">what I build with</text>
{body}
</svg>
"""


# ---------------------------------------------------------------- tracks
def cover_uri(video_id, px=528):
    """Square crop of the video thumbnail, embedded so the SVG stays self-contained."""
    im = Image.open(Path(__file__).resolve().parent / "covers-src" / f"{video_id}.jpg").convert("RGB")
    s = min(im.size)
    im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
    im = im.resize((px, px), Image.LANCZOS)
    buf = BytesIO()
    im.save(buf, "JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def track_card(i):
    title, artist, vid = PROFILE["tracks"][i]
    w, h = 600, 820
    playing = i == 0
    cx, cy, cs = 36, 36, 528
    # a fixed waveform: 44 bars
    import math
    bars_n, bx0, bw = 44, cx, cs / 44
    hs = [10 + 30 * abs(math.sin(k * 0.55 + i) * math.cos(k * 0.21 + i * 2)) for k in range(bars_n)]
    wave = "".join(f'<rect x="{bx0 + k * bw:.1f}" y="{738 - v:.1f}" width="{bw * 0.55:.1f}" height="{v * 2:.1f}" rx="2"/>'
                   for k, v in enumerate(hs))
    played = ""
    if playing:
        played = (f'<clipPath id="prog"><rect x="{cx}" y="690" height="100" width="0">'
                  f'<animate attributeName="width" values="0;{cs}" dur="40s" repeatCount="indefinite"/></rect></clipPath>'
                  f'<g fill="{AZURE}" clip-path="url(#prog)">{wave}</g>')
    eq = ""
    if playing:
        for j, (lo, hi, d) in enumerate([(8, 26, 0.9), (14, 32, 0.7), (6, 22, 1.1), (10, 28, 0.8)]):
            x = cx + 30 + j * 10
            eq += (f'<rect x="{x}" y="{cy + cs - 34 - hi}" width="6" height="{hi}" rx="3" fill="{WHITE}">'
                   f'<animate attributeName="height" values="{lo};{hi};{lo}" dur="{d}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="y" values="{cy + cs - 34 - lo};{cy + cs - 34 - hi};{cy + cs - 34 - lo}" dur="{d}s" repeatCount="indefinite"/></rect>')
        eq += (f'<text x="{cx + 78}" y="{cy + cs - 36}" font-family="{MONO}" font-size="20" font-weight="700" '
               f'letter-spacing="3" fill="{WHITE}">NOW PLAYING</text>')
    bx, by = cx + cs - 58, cy + cs - 58
    if playing:
        btn = (f'<rect x="{bx - 11}" y="{by - 14}" width="8" height="28" rx="2" fill="{WHITE}"/>'
               f'<rect x="{bx + 3}" y="{by - 14}" width="8" height="28" rx="2" fill="{WHITE}"/>')
    else:
        btn = f'<path d="M{bx - 8} {by - 15} L{bx + 15} {by} L{bx - 8} {by + 15} Z" fill="{WHITE}"/>'
    return f"""{svg_open(w, h, f"{title} by {artist}. Watch on YouTube.")}
{backdrop(w, h, 0.5, 0.0, 0.8, grid=False)}
<defs>
  <clipPath id="cv"><rect x="{cx}" y="{cy}" width="{cs}" height="{cs}" rx="22"/></clipPath>
  <linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0.45" stop-color="{INK}" stop-opacity="0"/><stop offset="1" stop-color="{INK}" stop-opacity="0.85"/>
  </linearGradient>
</defs>
<g clip-path="url(#cv)">
  <image x="{cx}" y="{cy}" width="{cs}" height="{cs}" href="{cover_uri(vid)}" preserveAspectRatio="xMidYMid slice"/>
  <rect x="{cx}" y="{cy}" width="{cs}" height="{cs}" fill="url(#shade)"/>
</g>
<rect x="{cx + 0.5}" y="{cy + 0.5}" width="{cs - 1}" height="{cs - 1}" rx="21.5" fill="none" stroke="#ffffff" stroke-opacity="0.08"/>
<rect x="{cx + 20}" y="{cy + 20}" width="66" height="36" rx="18" fill="{INK}" fill-opacity="0.75"/>
<text x="{cx + 53}" y="{cy + 45}" text-anchor="middle" font-family="{MONO}" font-size="18" font-weight="700" fill="{WHITE}">0{i + 1}</text>
{eq}
<circle cx="{bx}" cy="{by}" r="36" fill="{ROYAL if playing else INK}" fill-opacity="{1 if playing else 0.75}" stroke="{AZURE}" stroke-opacity="0.6"/>
{btn}
<text x="{cx}" y="{cy + cs + 66}" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="-0.5" fill="{WHITE}">{esc(title)}</text>
<text x="{cx}" y="{cy + cs + 104}" font-family="{SANS}" font-size="26" fill="{MUTED}">{esc(artist)}</text>
<g fill="{LINE}" opacity="1">{wave}</g>
{played}
<g transform="translate({cx} 784)">
  <rect width="30" height="21" rx="6" fill="#ff0033"/><path d="M12 6 L20 10.5 L12 15 Z" fill="#fff"/>
  <text x="42" y="17" font-family="{SANS}" font-size="18" fill="{MUTED}">Watch on YouTube</text>
</g>
</svg>
"""


# ---------------------------------------------------------------- communities
def communities():
    w, h = 1600, 1032  # same size as a showcase frame, so the table cells match
    names = PROFILE["communities"]
    tiles = ""
    cols, tw, th, gx, gy, x0, y0 = 2, 705, 118, 30, 24, 80, 330
    for k, name in enumerate(names):
        x = x0 + (k % cols) * (tw + gx)
        y = y0 + (k // cols) * (th + gy)
        ix, iy = x + 26, y + 23
        tiles += (f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="22" fill="{TILE}" stroke="{LINE}" stroke-width="2"/>'
                  f'<rect x="{ix}" y="{iy}" width="72" height="72" rx="18" fill="{ROYAL}" fill-opacity="0.28" stroke="{AZURE}" stroke-opacity="0.5" stroke-width="2"/>'
                  # skyline glyph
                  f'<path d="M{ix + 16} {iy + 56} V{iy + 30} H{ix + 28} V{iy + 56} M{ix + 28} {iy + 56} V{iy + 18} H{ix + 44} V{iy + 56} '
                  f'M{ix + 44} {iy + 56} V{iy + 36} H{ix + 56} V{iy + 56} M{ix + 12} {iy + 56} H{ix + 60}" fill="none" stroke="{AZURE}" '
                  f'stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>'
                  f'<text x="{ix + 100}" y="{y + 72}" font-family="{SANS}" font-size="40" font-weight="700" fill="{WHITE}">{esc(name)}</text>')
    return f"""{svg_open(w, h, "Built for roleplay communities: " + ", ".join(names) + ", and more.")}
{backdrop(w, h, 0.05, 0.0, 0.75)}
<image x="80" y="76" width="92" height="92" href="{logo_uri(184)}"/>
<text x="196" y="102" font-family="{MONO}" font-size="22" letter-spacing="6" fill="{AZURE}">COMMUNITIES</text>
<text x="194" y="162" font-family="{SANS}" font-size="60" font-weight="800" letter-spacing="-1.5" fill="{WHITE}">Built for roleplay servers</text>
<text x="82" y="250" font-family="{SANS}" font-size="32" fill="{MUTED}">FiveM and RedM communities that run systems I built, and more.</text>
{tiles}
<rect x="80" y="{h - 128}" width="{w - 160}" height="76" rx="38" fill="{ROYAL}" fill-opacity="0.22" stroke="{AZURE}" stroke-opacity="0.5" stroke-width="2"/>
<text x="124" y="{h - 79}" font-family="{SANS}" font-size="30" font-weight="600" fill="{WHITE}">Need a system for your server?</text>
<text x="{w - 124}" y="{h - 79}" text-anchor="end" font-family="{MONO}" font-size="28" fill="{AZURE}">discord \u00b7 <tspan fill="{WHITE}">{PROFILE['discord']}</tspan>  \u2192</text>
</svg>
"""


# ---------------------------------------------------------------- footer
def footer():
    w, h = 1200, 90
    return f"""{svg_open(w, h, "")}
<defs><linearGradient id="ln" x1="0" x2="1">
  <stop offset="0" stop-color="{AZURE}" stop-opacity="0"/><stop offset="0.5" stop-color="{AZURE}" stop-opacity="0.8"/>
  <stop offset="1" stop-color="{AZURE}" stop-opacity="0"/></linearGradient></defs>
<rect x="0" y="44" width="{w}" height="1" fill="url(#ln)"/>
<rect x="{w // 2 - 46}" y="12" width="92" height="66" fill="{INK}" rx="12" stroke="{LINE}"/>
<image x="{w // 2 - 30}" y="15" width="60" height="60" href="{logo_uri(120)}"/>
</svg>
"""


# ---------------------------------------------------------------- showcase frames
def font(name, size):
    for f in (name, "segoeui.ttf"):
        try:
            return ImageFont.truetype(f"C:/Windows/Fonts/{f}", size)
        except OSError:
            continue
    return ImageFont.load_default()


def rgba(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def fit_content(im, pad=0.06):
    """Transparent overlay shots: crop to the UI (plus padding) at 16:9."""
    a = im.getchannel("A")
    if a.getextrema()[0] > 10:
        return im
    bb = a.point(lambda v: 255 if v > 10 else 0).getbbox()
    if not bb:
        return im
    l, t, r, b = bb
    cw, ch = (r - l) * (1 + 2 * pad), (b - t) * (1 + 2 * pad)
    if cw / ch < 16 / 9:
        cw = ch * 16 / 9
    else:
        ch = cw * 9 / 16
    cx, cy = (l + r) / 2, (t + b) / 2
    box = (round(cx - cw / 2), round(cy - ch / 2), round(cx + cw / 2), round(cy + ch / 2))
    out = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0))
    out.alpha_composite(im.crop(box))
    return out


def frame(raw: Path, title, resource, tags):
    W = 1600
    sx, sy, sw = 80, 72, 1440
    shot = fit_content(Image.open(raw).convert("RGBA"))
    sh = round(sw * shot.height / shot.width)
    shot = shot.resize((sw, sh), Image.LANCZOS)
    H = sy + sh + 150

    bg = Image.new("RGBA", (W, H), rgba(INK))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-300, -380, 1100, 700), fill=rgba(ROYAL, 120))
    gd.ellipse((1000, 500, 2000, 1300), fill=rgba(AZURE, 45))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grid)
    for x in range(0, W, 40):
        gdraw.line((x, 0, x, H), fill=(255, 255, 255, 9))
    for y in range(0, H, 40):
        gdraw.line((0, y, W, y), fill=(255, 255, 255, 9))
    bg.alpha_composite(grid)

    # in-game overlays are transparent: give them a dark blue scene inside the window
    window = Image.new("RGBA", (sw, sh), rgba("#0a0f1e"))
    wg = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    ImageDraw.Draw(wg).ellipse((-sw * 0.2, -sh * 0.3, sw * 0.8, sh * 0.9), fill=rgba("#132457"))
    ImageDraw.Draw(wg).ellipse((sw * 0.55, sh * 0.4, sw * 1.3, sh * 1.4), fill=rgba("#0c1a45"))
    window.alpha_composite(wg.filter(ImageFilter.GaussianBlur(140)))
    window.alpha_composite(shot)

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((sx, sy + 24, sx + sw, sy + sh + 24), 22, fill=(0, 0, 0, 200))
    bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(28)))
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw - 1, sh - 1), 18, fill=255)
    bg.paste(window, (sx, sy), mask)
    logo = Image.open(LOGO).convert("RGBA").resize((64, 64), Image.LANCZOS)
    by = sy + sh + 44
    bg.alpha_composite(logo, (80, by - 4))
    bg = bg.convert("RGB")  # drawing with alpha only blends on RGB images
    d = ImageDraw.Draw(bg, "RGBA")
    d.rounded_rectangle((sx, sy, sx + sw - 1, sy + sh - 1), 18, outline=rgba("#26314a"), width=2)

    d.text((164, by - 6), title, font=font("segoeuib.ttf", 38), fill=rgba(WHITE))
    d.text((166, by + 42), resource, font=font("consola.ttf", 22), fill=rgba(AZURE))
    tx = W - 80
    f = font("seguisb.ttf", 20)
    for t in reversed(tags):
        tw = d.textlength(t, font=f) + 34
        d.rounded_rectangle((tx - tw, by + 10, tx, by + 50), 20, fill=rgba(ROYAL, 70), outline=rgba(AZURE, 140))
        d.text((tx - tw + 17, by + 17), t, font=f, fill=rgba(WHITE))
        tx -= tw + 10
    return bg


def build_showcase():
    raw_dir = Path(__file__).resolve().parent / "showcase-raw"
    made = []
    for raw in sorted(raw_dir.glob("*.png")):
        key = raw.stem.rsplit("-", 1)[0]
        if key not in SHOWCASE:
            print("skip (no title):", raw.name)
            continue
        out = OUT / "showcase" / f"{raw.stem}.jpg"
        frame(raw, *SHOWCASE[key]).save(out, "JPEG", quality=86, optimize=True, progressive=True)
        made.append(out.name)
    print("showcase:", ", ".join(made) or "none")


def main():
    files = {"header.svg": header(), "vexfetch.svg": vexfetch(), "stack.svg": stack(),
             "communities.svg": communities(), "footer.svg": footer(),
             **{f"track-{i + 1}.svg": track_card(i) for i in range(len(PROFILE["tracks"]))}}
    for rel, svg in files.items():
        (OUT / rel).write_text(svg, encoding="utf-8")
        print(f"wrote {rel} ({len(svg) // 1024} KB)")
    build_showcase()


if __name__ == "__main__":
    main()
