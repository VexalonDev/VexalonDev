"""Builds the profile's images into ../assets, in one look: black, logo blue, frosted glass.

    python tools/build.py

SVGs:  hero, title-work / title-stack / title-activity, stack (bento), contact.
WebPs: assets/showcase/<key>.webp, one glass card (transparent corners) per project from tools/showcase-raw/<key>-1.png.
Big headings use Bahnschrift Bold Condensed (Windows), drawn to PNG so every viewer sees the same type.
The activity card is drawn by tools/activity.py in a GitHub Action.
"""
import base64
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape as esc

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
ICONS = Path(__file__).resolve().parent / "icons-src"
RAW = Path(__file__).resolve().parent / "showcase-raw"
LOGO = OUT / "brand" / "logo.png"
FONTS = Path("C:/Windows/Fonts")

# Brand: the logo's own colours.
INK = "#05070c"       # page black
ROYAL = "#0328c5"     # the ">" in the logo
AZURE = "#1f7fff"     # the thin bars in the logo
ICE = "#9cc4ff"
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
    communities=["Onyx Community", "Yes City", "Sun City", "War City SS1–SS3",
                 "Twisty City", "Inception Town", "Festival City SS2", "Ekkamai City"],
)

STACK = [  # (title, [(name, icon file)], tile columns in the bento grid)
    ("FiveM & RedM", [("FiveM", "exe_FiveM.png"), ("RedM", "exe_RedM.png"), ("Lua", "logos__lua.svg"),
                      ("QBCore", "pf_qbcore.png"), ("ESX", "pf_esx.png"), ("VORP Core", "pf_vorp-core.png"),
                      ("OpenIV", "pf_OpenIV.png")], 2),
    ("Languages", [("TypeScript", "logos__typescript-icon.svg"), ("JavaScript", "logos__javascript.svg"),
                   ("Python", "logos__python.svg"), ("Java", "logos__java.svg"), ("C++", "logos__c-plusplus.svg"),
                   ("HTML", "logos__html-5.svg"), ("CSS", "logos__css-3.svg")], 1),
    ("Frontend", [("React", "logos__react.svg"), ("Next.js", "si_next.svg"), ("Vite", "logos__vitejs.svg"),
                  ("Tailwind", "logos__tailwindcss-icon.svg"), ("jQuery", "si_jquery.svg"),
                  ("Figma", "logos__figma.svg")], 1),
    ("Backend", [("Node.js", "logos__nodejs-icon.svg"), ("Bun", "logos__bun.svg"), ("Express", "si_express.svg"),
                 ("Prisma", "si_prisma.svg"), ("Discord.js", "si_discordjs.svg")], 1),
    ("Database", [("MySQL", "logos__mysql-icon.svg"), ("MariaDB", "logos__mariadb-icon.svg"),
                  ("PostgreSQL", "logos__postgresql.svg"), ("MongoDB", "logos__mongodb-icon.svg")], 1),
    ("Tools", [("Docker", "logos__docker-icon.svg"), ("Cloudflare", "logos__cloudflare-icon.svg"),
               ("Git", "logos__git-icon.svg"), ("GitHub", "si_github.svg"), ("Postman", "logos__postman-icon.svg"),
               ("VS Code", "logos__visual-studio-code.svg"), ("Photoshop", "logos__adobe-photoshop.svg"),
               ("Blender", "logos__blender.svg")], 2),
    ("AI & Chat", [("Claude", "logos__claude-icon.svg"), ("ChatGPT", "si_openai.svg"),
                   ("Gemini", "si_gemini.svg"), ("Discord", "logos__discord-icon.svg"),
                   ("LINE", "si_line.svg"), ("Telegram", "logos__telegram.svg")], 1),
]

# raw PNG prefix in tools/showcase-raw -> (title, resource, one-line description, tags)
SHOWCASE = {
    "admin": ("Admin Panel", "vexalon_admin",
              "Live server dashboard, player management and a vehicle manager.", ["React", "TS", "Lua"]),
    "logs": ("Vexalon Logs", "vexalon-azael-logs",
             "Server logs with a player monitor, live map and analytics.", ["React", "Bun", "TS"]),
    "agency": ("Agency Tablet", "vexalon_tablet-agency",
               "In-game tablet for police and EMS: staff, cases and the map.", ["React", "TS", "Lua"]),
    "stars": ("Plucking Stars", "vexalon_event-plucking-stars",
              "Christmas event: pick envelopes off the tree for a jackpot.", ["React", "TS", "Lua"]),
    "tablet-animals": ("Cat Care", "vexalon_tablet-animals",
                       "Raise cats on an in-game tablet: beds, stats, food and toys.", ["React", "TS", "Lua"]),
    "overlay": ("Death Replay", "vexalon_video-overlay",
                "Records the seconds around a death and plays them back.", ["React", "TS", "Lua"]),
    "animals": ("Animal Farm", "vexalon_animals-normal",
                "Feed and collect from farm animals, with auto feed and supplies.", ["React", "TS", "Lua"]),
}


# ---------------------------------------------------------------- helpers
def svg_open(w, h, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" '
            f'height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">')


def png_uri(im):
    buf = BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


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
    return png_uri(im)


def font(name, size, variation=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if variation:
        f.set_variation_by_name(variation)
    return f


def display_font(size):
    return font("bahnschrift.ttf", size, "Bold Condensed")


def rgba(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def display_img(text, size, top=WHITE, bottom=None):
    """Big condensed type on a transparent PNG; optional vertical gradient."""
    f = display_font(size)
    l, t, r, b = f.getbbox(text)
    w, h = r - l + 8, b - t + 8
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((4 - l, 4 - t), text, font=f, fill=255)
    fill = Image.new("RGBA", (w, h), rgba(top))
    if bottom:
        g = Image.linear_gradient("L").resize((w, h))
        fill = Image.composite(Image.new("RGBA", (w, h), rgba(bottom)), fill, g)
    fill.putalpha(mask)
    return fill


def display_svg(text, x, y, height, top=WHITE, bottom=None, anchor="start"):
    """Place big type in an SVG: rendered at 2x, `height` is its box height in SVG units."""
    im = display_img(text, int(height * 2.0 * 1.32), top, bottom)
    w = im.width * height / im.height
    if anchor == "end":
        x -= w
    elif anchor == "middle":
        x -= w / 2
    return f'<image x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{height}" href="{png_uri(im)}"/>', w


# ---------------------------------------------------------------- SVG glass
GLASS_DEFS = """
  <filter id="frost" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="26"/></filter>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.42"/><stop offset="0.35" stop-color="#ffffff" stop-opacity="0.08"/>
    <stop offset="0.75" stop-color="#ffffff" stop-opacity="0.05"/><stop offset="1" stop-color="#ffffff" stop-opacity="0.22"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0.4" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.10"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0.025"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0.04"/>
  </linearGradient>
  <radialGradient id="orbA" cx="0.38" cy="0.32" r="0.7">
    <stop offset="0" stop-color="#7fb3ff"/><stop offset="0.35" stop-color="#1f7fff"/><stop offset="1" stop-color="#0328c5"/>
  </radialGradient>
  <radialGradient id="orbB" cx="0.35" cy="0.3" r="0.75">
    <stop offset="0" stop-color="#2f6bff"/><stop offset="1" stop-color="#03136b"/>
  </radialGradient>
  <radialGradient id="haze" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#0328c5" stop-opacity="0.45"/><stop offset="1" stop-color="#0328c5" stop-opacity="0"/>
  </radialGradient>"""


def glass(x, y, w, h, r, gid, scene="scene", tint=0.42):
    """A frosted panel: the blurred scene, a dark tint, a sheen and a light edge."""
    return (f'<clipPath id="{gid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
            f'<g clip-path="url(#{gid})"><use href="#{scene}" xlink:href="#{scene}" filter="url(#frost)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{INK}" fill-opacity="{tint}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#sheen)"/></g>'
            f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="none" '
            f'stroke="url(#edge)" stroke-width="1.5"/>')


def frame_open(w, h, label, scene, r=28):
    """Page-black rounded card holding `scene` (shapes that the glass panels frost)."""
    return f"""{svg_open(w, h, label)}
<defs>{GLASS_DEFS}
  <clipPath id="card"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>
  <g id="scene"><rect width="{w}" height="{h}" fill="{INK}"/>{scene}</g>
</defs>
<g clip-path="url(#card)"><use href="#scene" xlink:href="#scene"/>"""


def frame_close(w, h, r=28):
    return (f'</g><rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r - .5}" fill="none" '
            f'stroke="#ffffff" stroke-opacity="0.07"/>\n</svg>\n')


# ---------------------------------------------------------------- hero
def hero():
    w, h = 1200, 620
    scene = f"""
  <ellipse cx="180" cy="640" rx="520" ry="300" fill="url(#haze)"/>
  <ellipse cx="1000" cy="60" rx="420" ry="260" fill="url(#haze)"/>
  <circle cx="930" cy="250" r="170" fill="url(#orbA)">
    <animate attributeName="cy" values="250;270;250" dur="9s" repeatCount="indefinite"/></circle>
  <circle cx="1090" cy="455" r="96" fill="url(#orbB)">
    <animate attributeName="cy" values="455;430;455" dur="11s" repeatCount="indefinite"/></circle>
  <circle cx="760" cy="470" r="44" fill="url(#orbA)" opacity="0.85">
    <animate attributeName="cx" values="760;780;760" dur="7s" repeatCount="indefinite"/></circle>"""
    name, _ = display_svg("VEXALON", 60, 232, 158, WHITE, "#8fb6ff")
    stats = ""
    for i, (num, lab) in enumerate([(f"{len(SHOWCASE):02d}", "resources shown below"),
                                     (f"{len(PROFILE['communities']):02d}", "roleplay communities"),
                                     (f"{sum(len(it) for _, it, _ in STACK)}", "tools in my stack")]):
        x = 64 + i * 190
        img, nw = display_svg(num, x, 494, 60, AZURE, ROYAL)
        words = lab.split()
        stats += (img + f'<text x="{x + nw + 10:.0f}" y="518" font-family="{MONO}" font-size="15" fill="{MUTED}">'
                  f'{esc(words[0])}</text><text x="{x + nw + 10:.0f}" y="540" font-family="{MONO}" '
                  f'font-size="15" fill="{MUTED}">{esc(" ".join(words[1:]))}</text>')
    logo = data_uri(LOGO, 400)
    gx, gy, gw = 836, 146, 290
    return f"""{frame_open(w, h, f"{PROFILE['name']}, {PROFILE['role']}. {PROFILE['line']} Open to work.", scene)}
<image x="60" y="46" width="34" height="34" href="{logo}"/>
<text x="106" y="70" font-family="{MONO}" font-size="16" font-weight="700" letter-spacing="3" fill="{WHITE}">VEXALON<tspan fill="{AZURE}">.DEV</tspan></text>
{glass(w - 64 - 196, 40, 196, 46, 23, "gpill", tint=0.3)}
<circle cx="{w - 64 - 196 + 26}" cy="63" r="5" fill="#3ddc84"><animate attributeName="opacity" values="1;.35;1" dur="2s" repeatCount="indefinite"/></circle>
<text x="{w - 64 - 196 + 42}" y="68" font-family="{SANS}" font-size="15" font-weight="600" fill="{WHITE}">Open to work</text>
<text x="64" y="180" font-family="{MONO}" font-size="16" letter-spacing="4" fill="{AZURE}">{esc(PROFILE['role'].upper())}</text>
{name}
<text x="64" y="448" font-family="{SANS}" font-size="22" fill="{MUTED}">{esc(PROFILE['line'])}</text>
{stats}
{glass(gx, gy, gw, gw, 40, "gcard", tint=0.28)}
<image x="{gx + 50}" y="{gy + 50}" width="{gw - 100}" height="{gw - 100}" href="{logo}"/>
<text x="{gx + gw / 2}" y="{gy + gw + 34}" text-anchor="middle" font-family="{MONO}" font-size="14" letter-spacing="3" fill="{DIM}">DISCORD \u00b7 {PROFILE['discord'].upper()}</text>
{frame_close(w, h)}"""


# ---------------------------------------------------------------- section titles
def title(word, count, note):
    w, h = 1200, 150
    img, tw = display_svg(word, 0, 30, 96, WHITE, "#9dbdf5")
    lx = tw + 28
    return f"""{svg_open(w, h, word.title())}
<defs><linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="{AZURE}" stop-opacity="0.8"/>
<stop offset="1" stop-color="#ffffff" stop-opacity="0.04"/></linearGradient></defs>
{img}
<text x="{lx:.0f}" y="62" font-family="{MONO}" font-size="20" fill="{AZURE}">({count})</text>
<rect x="{lx:.0f}" y="111" width="{w - lx:.0f}" height="1.5" fill="url(#ln)"/>
<text x="{w}" y="100" text-anchor="end" font-family="{MONO}" font-size="16" fill="{DIM}">{esc(note)}</text>
</svg>
"""


# ---------------------------------------------------------------- stack (bento)
def stack():
    w, gap, col = 1200, 16, (1200 - 2 * 16) / 3
    chip, cg, pad, head = 64, 12, 28, 78
    rows, row, used = [], [], 0
    for item in STACK:  # pack tiles into rows of three columns
        if used + item[2] > 3:
            rows.append(row)
            row, used = [], 0
        row.append(item)
        used += item[2]
    rows.append(row)

    def per_row(span):
        return int((col * span + gap * (span - 1) - 2 * pad + cg) // (chip + cg))

    def lines(items, span):
        n = per_row(span)
        return (len(items) + n - 1) // n

    heights = [head + max(lines(it, sp) for _, it, sp in r) * (chip + cg) - cg + pad for r in rows]
    h = sum(heights) + gap * (len(rows) - 1)
    scene = f"""
  <circle cx="300" cy="{h * 0.35:.0f}" r="150" fill="url(#orbA)"/>
  <circle cx="860" cy="{h * 0.78:.0f}" r="190" fill="url(#orbB)"/>
  <circle cx="1120" cy="{h * 0.18:.0f}" r="90" fill="url(#orbA)"/>
  <circle cx="560" cy="{h * 0.95:.0f}" r="70" fill="url(#orbA)" opacity="0.8"/>"""
    body, y, k = "", 0, 0
    for r, rh in zip(rows, heights):
        x = 0
        for name, items, span in r:
            tw = col * span + gap * (span - 1)
            body += glass(round(x), y, round(tw), rh, 26, f"g{k}")
            body += (f'<text x="{x + pad:.0f}" y="{y + 50}" font-family="{SANS}" font-size="22" font-weight="700" '
                     f'fill="{WHITE}">{esc(name)}</text><text x="{x + tw - pad:.0f}" y="{y + 50}" text-anchor="end" '
                     f'font-family="{MONO}" font-size="15" fill="{DIM}">{len(items):02d}</text>')
            n = per_row(span)
            for i, (label, fn) in enumerate(items):
                cx = x + pad + (i % n) * (chip + cg)
                cy = y + head + (i // n) * (chip + cg)
                clip = ""
                if fn.startswith(("pf_", "exe_")):
                    clip = f' clip-path="url(#ic{k}_{i})"'
                    body += f'<clipPath id="ic{k}_{i}"><rect x="{cx + 14:.0f}" y="{cy + 14}" width="36" height="36" rx="8"/></clipPath>'
                body += (f'<g><title>{esc(label)}</title><rect x="{cx:.0f}" y="{cy}" width="{chip}" height="{chip}" rx="16" '
                         f'fill="#ffffff" fill-opacity="0.05" stroke="#ffffff" stroke-opacity="0.09"/>'
                         f'<image x="{cx + 14:.0f}" y="{cy + 14}" width="36" height="36" href="{data_uri(ICONS / fn)}"{clip} '
                         f'preserveAspectRatio="xMidYMid meet"/></g>')
            x += tw + gap
            k += 1
        y += rh + gap
    label = "Tech stack. " + " ".join(f"{t}: " + ", ".join(n for n, _ in it) + "." for t, it, _ in STACK)
    return f"""{svg_open(w, h, label)}
<defs>{GLASS_DEFS}
  <g id="scene"><rect width="{w}" height="{h}" fill="{INK}"/>{scene}</g>
</defs>
{body}
</svg>
"""


# ---------------------------------------------------------------- contact
def contact():
    w, h = 1200, 380
    scene = f"""
  <circle cx="1010" cy="120" r="150" fill="url(#orbA)"><animate attributeName="cx" values="1010;980;1010" dur="10s" repeatCount="indefinite"/></circle>
  <circle cx="170" cy="380" r="140" fill="url(#orbB)"/>
  <circle cx="1130" cy="330" r="60" fill="url(#orbA)" opacity="0.9"/>"""
    big, _ = display_svg("LET'S BUILD", 64, 100, 104, WHITE, "#8fb6ff")
    big2, _ = display_svg("SOMETHING.", 64, 216, 104, AZURE, ROYAL)
    px, py, pw = 768, 150, 368
    return f"""{frame_open(w, h, f"Let's build something. Discord: {PROFILE['discord']}.", scene)}
{glass(36, 36, w - 72, h - 72, 32, "gmain", tint=0.5)}
<text x="68" y="78" font-family="{MONO}" font-size="15" letter-spacing="4" fill="{AZURE}">CONTACT</text>
{big}{big2}
{glass(px, py, pw, 76, 38, "gbtn", tint=0.15)}
<image x="{px + 20}" y="{py + 18}" width="40" height="40" href="{data_uri(ICONS / 'logos__discord-icon.svg')}"/>
<text x="{px + 76}" y="{py + 35}" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{MUTED}">DISCORD</text>
<text x="{px + 76}" y="{py + 58}" font-family="{SANS}" font-size="20" font-weight="700" fill="{WHITE}">{PROFILE['discord']}</text>
<text x="{px + pw - 28}" y="{py + 49}" text-anchor="end" font-family="{SANS}" font-size="24" fill="{WHITE}">\u2192</text>
<text x="{px}" y="{py + 112}" font-family="{SANS}" font-size="16" fill="{MUTED}">FiveM, RedM, web apps and Discord bots.</text>
<text x="{px}" y="{py + 136}" font-family="{SANS}" font-size="16" fill="{MUTED}">Freelance or full time, open to both.</text>
{frame_close(w, h)}"""


# ---------------------------------------------------------------- showcase cards (JPG)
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


def cover(im, w, h):
    """Scale and crop to w x h, keeping the top of the UI."""
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im.width - w) // 2
    return im.crop((x, 0, x + w, h))


def rounded_mask(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def orb(bg, cx, cy, r, inner=ICE, outer=ROYAL, soft=6):
    """A sharp-ish blue sphere; the glass in front of it frosts it."""
    d = r * 2
    g = Image.radial_gradient("L").resize((d, d))  # 0 at centre, 255 at the edge
    col = Image.composite(Image.new("RGBA", (d, d), rgba(outer)), Image.new("RGBA", (d, d), rgba(inner)), g)
    m = Image.new("L", (d, d), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
    col.putalpha(m.filter(ImageFilter.GaussianBlur(soft)))
    bg.alpha_composite(col, (cx - r, cy - r))


def scene(W, H, seed):
    bg = Image.new("RGBA", (W, H), rgba(INK))
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    hd.ellipse((-300, H - 500, 900, H + 400), fill=rgba(ROYAL, 120))
    hd.ellipse((W - 800, -400, W + 300, 500), fill=rgba(ROYAL, 90))
    bg.alpha_composite(haze.filter(ImageFilter.GaussianBlur(160)))
    spots = [(W - 220, 260, 210), (260, H - 160, 170), (W // 2 + 200, H - 90, 90)]
    if seed % 2:
        spots = [(240, 230, 200), (W - 260, H - 200, 180), (W // 2 - 150, H - 70, 80)]
    for cx, cy, r in spots:
        orb(bg, cx, cy, r, ICE if r > 150 else AZURE, ROYAL)
    return bg


def pil_glass(bg, box, r, tint=110):
    x0, y0, x1, y1 = box
    size = (x1 - x0, y1 - y0)
    frost = bg.crop(box).filter(ImageFilter.GaussianBlur(48))
    frost.alpha_composite(Image.new("RGBA", size, rgba(INK, tint)))
    sheen = Image.linear_gradient("L").resize(size).point(lambda v: int(26 * (1 - v / 255) ** 2))
    frost.alpha_composite(Image.composite(Image.new("RGBA", size, (255, 255, 255, 255)),
                                          Image.new("RGBA", size, (255, 255, 255, 0)), sheen))
    bg.paste(frost, (x0, y0), rounded_mask(size, r))
    edge = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle(box, r, outline=(255, 255, 255, 40), width=2)
    hi = Image.new("RGBA", bg.size, (0, 0, 0, 0))  # brighter top-left edge
    ImageDraw.Draw(hi).rounded_rectangle(box, r, outline=(255, 255, 255, 120), width=2)
    fade = Image.linear_gradient("L").rotate(45, expand=True).resize(bg.size).point(lambda v: 255 - v)
    hi.putalpha(Image.composite(hi.getchannel("A"), Image.new("L", bg.size, 0), fade))
    bg.alpha_composite(edge)
    bg.alpha_composite(hi)


def shot_window(raw, w, h, r):
    shot = fit_content(Image.open(raw).convert("RGBA"))
    win = Image.new("RGBA", (w, h), rgba("#0a0f1e"))
    wg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(wg).ellipse((-w * 0.2, -h * 0.3, w * 0.8, h * 0.9), fill=rgba("#132457"))
    win.alpha_composite(wg.filter(ImageFilter.GaussianBlur(w // 10)))
    win.alpha_composite(cover(shot, w, h))
    win.putalpha(rounded_mask((w, h), r))
    ImageDraw.Draw(win).rounded_rectangle((0, 0, w - 1, h - 1), r, outline=(255, 255, 255, 34), width=2)
    return win


W_CARD, H_CARD, PAD = 1600, 1280, 44


def card_text(im, idx, title, desc, resource, tags):
    """im is RGB here, so the translucent pills blend instead of replacing pixels."""
    d = ImageDraw.Draw(im, "RGBA")
    x, y = PAD + 56, PAD + 56 + 810 + 56
    t = display_img(title.upper(), 132, WHITE, "#a9c6f7")
    im.paste(t, (x - 4, y - 6), t)
    d.text((W_CARD - PAD - 56, y + 4), f"{idx:02d}", font=font("consola.ttf", 40), fill=rgba(AZURE), anchor="ra")
    d.text((x, y + 136), desc, font=font("segoeui.ttf", 38), fill=rgba(MUTED))
    d.text((x, y + 214), resource, font=font("consola.ttf", 32), fill=rgba(AZURE))
    tx, f = W_CARD - PAD - 56, font("seguisb.ttf", 28)
    for tag in reversed(tags):
        tw = d.textlength(tag, font=f) + 44
        d.rounded_rectangle((tx - tw, y + 202, tx, y + 254), 26, fill=(255, 255, 255, 16), outline=(255, 255, 255, 46), width=2)
        d.text((tx - tw / 2, y + 228), tag, font=f, fill=rgba(WHITE), anchor="mm")
        tx -= tw + 12


def project_card(idx, key):
    title, res, desc, tags = SHOWCASE[key]
    im = scene(W_CARD, H_CARD, idx)
    pil_glass(im, (PAD, PAD, W_CARD - PAD, H_CARD - PAD), 64)
    sw = W_CARD - 2 * PAD - 2 * 56
    win = shot_window(RAW / f"{key}-1.png", sw, 810, 36)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((PAD + 56, PAD + 56 + 24, PAD + 56 + sw, PAD + 56 + 810 + 24), 36, fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24)))
    im.alpha_composite(win, (PAD + 56, PAD + 56))
    im = im.convert("RGB")
    card_text(im, idx, title, desc, res, tags)
    # keep only the glass panel: crop to it and make the rounded corners transparent
    box = (PAD, PAD, W_CARD - PAD, H_CARD - PAD)
    im = im.crop(box).convert("RGBA")
    im.putalpha(rounded_mask(im.size, 64))
    return im


def build_showcase():
    out_dir = OUT / "showcase"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in [*out_dir.glob("*.jpg"), *out_dir.glob("*.webp")]:
        old.unlink()
    made = []
    for i, key in enumerate(SHOWCASE, 1):
        project_card(i, key).save(out_dir / f"{key}.webp", "WEBP", quality=88, method=6)
        made.append(key)
    print("showcase:", ", ".join(made))


def main():
    files = {
        "hero.svg": hero(),
        "title-work.svg": title("SELECTED WORK", f"{len(SHOWCASE):02d}", "real UIs, captured in game"),
        "title-stack.svg": title("STACK", f"{sum(len(it) for _, it, _ in STACK)}", "what I build with"),
        "title-activity.svg": title("ACTIVITY", "12M", "updated every 6 hours"),
        "stack.svg": stack(),
        "contact.svg": contact(),
    }
    for rel, svg in files.items():
        (OUT / rel).write_text(svg, encoding="utf-8")
        print(f"wrote {rel} ({len(svg) // 1024} KB)")
    build_showcase()


if __name__ == "__main__":
    main()
