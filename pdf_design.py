"""
Space-themed PDF design shared by the Celestial Blueprint reports.

Dark deep-space cover with the customer's own chart wheel, light pages
inside, a dark back cover. Rendered by WeasyPrint, so everything here is
plain HTML, CSS and inline SVG (no JavaScript).
"""
import base64
import html
import math
import os
import random

SIGN_ORDER = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
              "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
VS = ""  # a text-style selector renders as a dotted circle in WeasyPrint, so none
SIGN_GLYPHS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"]
PLANET_GLYPHS = {
    "Sun": "☉", "Moon": "☽", "Mercury": "☿", "Venus": "♀", "Mars": "♂",
    "Jupiter": "♃", "Saturn": "♄", "Uranus": "♅", "Neptune": "♆", "Pluto": "♇",
    "North Node": "☊", "Chiron": "⚷",
}

THEMES = {
    "love": {
        "line1": "The Love", "line2": "Blueprint",
        "tagline": "Love · Desire · Partnership · Intimacy",
        "accent": "#AA3157", "accent_light": "#F4A9C0",
        "accent2": "#C04C2D", "accent2_light": "#E77850",
        "glow": "170,49,87", "glow2": "92,52,150",
        "tint": "#FBEEF1", "paper": "#F6F1EC",
        "seed": 7,
    },
    "purpose": {
        "line1": "The Purpose", "line2": "Blueprint",
        "tagline": "Life Purpose · Career · Personal Brand",
        "accent": "#A8541E", "accent_light": "#F2C38E",
        "accent2": "#C04C2D", "accent2_light": "#E77850",
        "glow": "190,110,40", "glow2": "120,60,110",
        "tint": "#FBF1E6", "paper": "#F6F1EA",
        "seed": 11,
    },
    "shadow": {
        "line1": "The Shadow", "line2": "Blueprint",
        "tagline": "The Wound · The Pattern · The Hidden Gift",
        "accent": "#5B42A8", "accent_light": "#BBA8F5",
        "accent2": "#C04C2D", "accent2_light": "#E77850",
        "glow": "92,62,170", "glow2": "36,96,140",
        "tint": "#EFEDFA", "paper": "#F3F1F2",
        "seed": 23,
    },
}

SYMBOL_FONTS = "'Noto Sans Symbols', 'Noto Sans Symbols 2', 'DejaVu Sans', 'Segoe UI Symbol', 'Apple Symbols', sans-serif"


def _data_uri(mime, raw):
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def _starfield_svg(seed, w=595, h=842, n=420):
    """A deterministic field of stars as an SVG data URI."""
    rnd = random.Random(seed)
    cols = ["#FFFFFF", "#FFFFFF", "#FFF4EC", "#FFE2D6", "#D6E2FF", "#E2CEFF"]
    dots = []
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = 0.25 + (rnd.random() ** 3) * 1.25
        o = 0.25 + rnd.random() * 0.7
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{rnd.choice(cols)}" fill-opacity="{o:.2f}"/>')
    for _ in range(9):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#FFFFFF" fill-opacity="0.07"/>'
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.3" fill="#FFFFFF" fill-opacity="0.95"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           + "".join(dots) + "</svg>")
    return _data_uri("image/svg+xml", svg.encode("utf-8"))


_LOGO_CACHE = {}


def _light_logo():
    """The Luna by Lena logo recoloured to cream for dark pages, as a data URI."""
    if "uri" in _LOGO_CACHE:
        return _LOGO_CACHE["uri"]
    uri = ""
    try:
        from PIL import Image
        import io
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "luna-logo.png")
        im = Image.open(path).convert("RGBA")
        cream = Image.new("RGBA", im.size, (244, 237, 234, 255))
        cream.putalpha(im.getchannel("A"))
        buf = io.BytesIO()
        cream.save(buf, "PNG")
        uri = _data_uri("image/png", buf.getvalue())
    except Exception as e:  # never let the logo stop a report going out
        print(f"PDF logo skipped: {e}")
    _LOGO_CACHE["uri"] = uri
    return uri


def _nice_date(value):
    """'1992-09-13' -> '13 September 1992'; anything else is shown as given."""
    import datetime
    try:
        d = datetime.date.fromisoformat(str(value).strip())
        return f"{d.day} {d.strftime('%B')} {d.year}"
    except ValueError:
        return str(value)


def _lon(sign, pos):
    try:
        return SIGN_ORDER.index(sign) * 30 + float(pos)
    except (ValueError, TypeError):
        return None


def _spread(lons, sep):
    """Spread glyph positions so neighbours are at least `sep` degrees apart.
    Planets closer than that (conjunctions, stelliums) form a cluster that is laid out evenly
    around its own centre; clusters keep merging until nothing overlaps. Input must be sorted."""
    n = len(lons)
    if n < 2:
        return list(lons)
    gaps = [((lons[(i + 1) % n] - lons[i]) % 360, i) for i in range(n)]
    cut = max(gaps)[1] + 1  # start just after the widest empty arc, so the line never wraps mid-cluster
    order = [(cut + k) % n for k in range(n)]
    xs, prev = [], None
    for i in order:
        x = lons[i]
        while prev is not None and x < prev:
            x += 360
        xs.append(x)
        prev = x
    clusters = [[k] for k in range(n)]

    def layout(c):
        centre = sum(xs[k] for k in c) / len(c)
        return [centre + (j - (len(c) - 1) / 2) * sep for j in range(len(c))]

    merged = True
    while merged:
        merged = False
        for i in range(len(clusters) - 1):
            if layout(clusters[i])[-1] + sep > layout(clusters[i + 1])[0] + 1e-6:
                clusters[i] = clusters[i] + clusters.pop(i + 1)
                merged = True
                break
    out = [0.0] * n
    for c in clusters:
        for k, d in zip(c, layout(c)):
            out[order[k]] = d % 360
    return out


def chart_wheel_svg(chart, theme):
    """The customer's natal chart as a wheel: signs, whole-sign houses, planets and main aspects."""
    t = THEMES[theme]
    C, R_OUT, R_SIGN, R_HOUSE, R_PL, R_ASP = 300, 292, 248, 218, 182, 144
    asc = chart["angles"]["ASC"]
    asc_lon = _lon(asc["sign"], asc["position"]) or 0.0
    asc_idx = SIGN_ORDER.index(asc["sign"]) if asc["sign"] in SIGN_ORDER else 0

    def pt(lon, r):
        a = math.radians(180 + (lon - asc_lon))
        return C + r * math.cos(a), C - r * math.sin(a)

    out = []
    labels = []  # HTML text laid over the SVG: some PDF viewers draw SVG text in black

    def label(x, y, text, kind):
        labels.append((x, y, text, kind))

    line = "#FFECF0"
    out.append(f'<circle cx="{C}" cy="{C}" r="{R_OUT}" fill="rgb({t["glow"]})" fill-opacity="0.10"/>')
    for r, op, wdt in ((R_OUT, 0.38, 1.2), (R_SIGN, 0.34, 1), (R_HOUSE, 0.18, 1), (R_ASP, 0.18, 1)):
        out.append(f'<circle cx="{C}" cy="{C}" r="{r}" fill="none" stroke="{line}" stroke-opacity="{op}" stroke-width="{wdt}"/>')

    for i in range(12):
        x1, y1 = pt(i * 30, R_HOUSE); x2, y2 = pt(i * 30, R_OUT)
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{line}" stroke-opacity="0.34" stroke-width="1"/>')
        gx, gy = pt(i * 30 + 15, (R_OUT + R_SIGN) / 2)
        label(gx, gy, SIGN_GLYPHS[i], "sign")
        for d in range(5, 30, 5):
            a1, b1 = pt(i * 30 + d, R_SIGN); a2, b2 = pt(i * 30 + d, R_SIGN - (3 if d % 10 else 6))
            out.append(f'<line x1="{a1:.1f}" y1="{b1:.1f}" x2="{a2:.1f}" y2="{b2:.1f}" stroke="{line}" stroke-opacity="0.2" stroke-width="1"/>')

    for h in range(12):
        s = (asc_idx + h) % 12
        hx, hy = pt(s * 30 + 15, (R_SIGN + R_HOUSE) / 2)
        label(hx, hy, str(h + 1), "house")

    mc = chart["angles"].get("MC", {})
    mc_lon = _lon(mc.get("sign"), mc.get("position"))
    axes = [(asc_lon, "AC"), (asc_lon + 180, "DC")]
    if mc_lon is not None:
        axes += [(mc_lon, "MC"), (mc_lon + 180, "IC")]
    for lon, lab in axes:
        x1, y1 = pt(lon, R_ASP); x2, y2 = pt(lon, R_HOUSE)
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{t["accent2_light"]}" stroke-opacity="0.75" stroke-width="1.4"/>')
        lx, ly = pt(lon, R_ASP - 19)
        label(lx, ly, lab, "angle")

    planets = []
    for pname, glyph in PLANET_GLYPHS.items():
        p = chart["planets"].get(pname)
        if not p:
            continue
        lon = _lon(p.get("sign"), p.get("position"))
        if lon is not None:
            planets.append({"name": pname, "glyph": glyph, "lon": lon % 360, "disp": lon % 360})
    planets.sort(key=lambda q: q["lon"])
    for q, d in zip(planets, _spread([q["lon"] for q in planets], 11.5)):
        q["disp"] = d

    pos = {}
    for q in planets:
        tx1, ty1 = pt(q["lon"], R_HOUSE); tx2, ty2 = pt(q["lon"], R_HOUSE - 9)
        out.append(f'<line x1="{tx1:.1f}" y1="{ty1:.1f}" x2="{tx2:.1f}" y2="{ty2:.1f}" stroke="{t["accent_light"]}" stroke-width="1.6"/>')
        gx, gy = pt(q["disp"], R_PL)
        if abs(((q["disp"] - q["lon"] + 180) % 360) - 180) > 1.5:
            cx1, cy1 = pt(q["lon"], R_HOUSE - 10); cx2, cy2 = pt(q["disp"], R_PL + 14)
            out.append(f'<line x1="{cx1:.1f}" y1="{cy1:.1f}" x2="{cx2:.1f}" y2="{cy2:.1f}" stroke="{line}" stroke-opacity="0.2" stroke-width="0.8"/>')
        label(gx, gy, q["glyph"], "planet")
        pos[q["name"]] = q["lon"]

    asp_cols = {"trine": t["accent_light"], "sextile": t["accent_light"],
                "square": t["accent2_light"], "opposition": t["accent2_light"]}
    for a in chart.get("aspects", []):
        kind = str(a.get("aspect", "")).lower()
        p1, p2 = a.get("p1"), a.get("p2")
        if kind not in asp_cols or p1 not in pos or p2 not in pos:
            continue
        try:
            orb = float(a.get("orb", 9))
        except (TypeError, ValueError):
            continue
        if orb > 6:
            continue
        x1, y1 = pt(pos[p1], R_ASP); x2, y2 = pt(pos[p2], R_ASP)
        op = 0.25 + 0.5 * (1 - orb / 6)
        dash = ' stroke-dasharray="4 3"' if kind in ("sextile", "square") else ""
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{asp_cols[kind]}" stroke-opacity="{op:.2f}" stroke-width="1.5"{dash}/>')

    svg = ('<svg class="wheel" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="600" height="600">'
           + "".join(out) + "</svg>")
    k = 112 / 600  # mm per SVG unit (wheel is 112mm wide)
    html = "".join(
        f'<div class="wl wl-{kind}" style="left:{x * k - 6:.2f}mm;top:{y * k - 3:.2f}mm">{text}</div>'
        for x, y, text, kind in labels)
    return svg + html


def build_space_pdf_html(theme, name, report_body_html, birth_info, chart, cells):
    """The full PDF document. cells: list of (label, sign, house) for the chart strip on the cover."""
    t = THEMES[theme]
    esc = html.escape
    name_e = esc(name)
    poss = "&#39;" if name.endswith("s") else "&#39;s"
    meta = (f"{esc(_nice_date(birth_info['date']))} · {esc(str(birth_info['time']))} · "
            f"{esc(str(birth_info['city'])).upper()}, {esc(str(birth_info['country'])).upper()}")
    stars = _starfield_svg(t["seed"])
    stars_small = _starfield_svg(t["seed"] + 100, 595, 300, 150)
    logo = _light_logo()
    logo_html = f'<img class="logo" src="{logo}" alt="Luna by Lena">' if logo else ""
    wheel = chart_wheel_svg(chart, theme)

    def cell(label, value, house):
        return (f'<td><div class="c-label">{esc(str(label))}</div>'
                f'<div class="c-value">{esc(str(value))}</div>'
                f'<div class="c-house">{esc(str(house))}</div></td>')
    half = (len(cells) + 1) // 2
    strip = ("<tr>" + "".join(cell(*c) for c in cells[:half]) + "</tr>"
             "<tr>" + "".join(cell(*c) for c in cells[half:]) + "</tr>")
    running = f"{t['line1']} {t['line2']}".upper()
    running_name = name_e.upper().replace('"', "")

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>{esc(t['line1'])} {esc(t['line2'])}: {name_e}</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Playfair+Display:ital,wght@0,400;0,500;0,700;1,400;1,500;1,700&family=Noto+Sans+Symbols&family=Noto+Sans+Symbols+2&display=swap');
@page {{
  size: A4; margin: 24mm 21mm 24mm; background: {t['paper']};
  @top-center {{ content: "{running}   ✦   {running_name}"; font-family: Anton, 'Arial Narrow', sans-serif; font-size: 7pt; letter-spacing: 0.32em; color: {t['accent']}; }}
  @bottom-center {{ content: "✦   " counter(page) "   ✦"; font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 8.5pt; color: #8A7575; }}
}}
@page dark {{
  margin: 0; background: #07050D;
  @top-center {{ content: none; }}
  @bottom-center {{ content: none; }}
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{ font-family: 'Playfair Display', Georgia, serif; color: #2E2630; }}

/* ── dark pages: cover and back ── */
.dark {{
  page: dark; break-after: page;
  width: 210mm; height: 296.6mm; overflow: hidden; position: relative;
  color: #F4EDEA; text-align: center;
  background-color: #07050D;
  background-image:
    radial-gradient(circle at 50% 52%, rgba({t['glow']},0.34) 0%, rgba({t['glow']},0.10) 32%, rgba(7,5,13,0) 58%),
    radial-gradient(circle at 12% 88%, rgba({t['glow2']},0.30) 0%, rgba(7,5,13,0) 42%),
    radial-gradient(circle at 92% 8%, rgba({t['glow2']},0.22) 0%, rgba(7,5,13,0) 36%),
    url("{stars}");
  background-size: 100% 100%;
  background-repeat: no-repeat;
}}
.cover {{ padding: 14mm 16mm 0; }}
.logo {{ width: 30mm; height: auto; opacity: 0.92; }}
.cover .eyebrow {{ margin: 5mm 0 2.5mm; font-family: Anton, 'Arial Narrow', sans-serif; font-size: 8pt; letter-spacing: 0.42em; text-transform: uppercase; color: {t['accent_light']}; }}
.brand {{ margin: 0; font-family: Anton, 'Arial Narrow', sans-serif; font-weight: 400; font-size: 44pt; line-height: 0.98; letter-spacing: 0.02em; text-transform: uppercase; }}
.brand .l1 {{ display: block; color: {t['accent_light']}; }}
.brand .l2 {{ display: block; color: {t['accent2_light']}; }}
.cover .tagline {{ margin: 3mm 0 0; font-style: italic; font-size: 10.5pt; color: rgba(240,226,232,0.78); letter-spacing: 0.04em; }}
.wheel-wrap {{ margin: 4mm auto 0; width: 112mm; height: 112mm; position: relative; }}
.wheel {{ width: 112mm; height: 112mm; position: absolute; left: 0; top: 0; }}
.wl {{ position: absolute; width: 12mm; height: 6mm; line-height: 6mm; text-align: center; color: #FFFFFF; }}
.wl-sign {{ font-family: 'DejaVu Sans', {SYMBOL_FONTS}; font-size: 12.5pt; color: #FFFFFF; }}
.wl-planet {{ font-family: 'DejaVu Sans', {SYMBOL_FONTS}; font-size: 13pt; color: #FFFFFF; }}
.wl-house {{ font-family: 'Playfair Display', serif; font-style: italic; font-size: 7.5pt; color: rgba(255,255,255,0.75); }}
.wl-angle {{ font-family: 'Anton', sans-serif; font-size: 7.5pt; letter-spacing: 0.5pt; color: {t['accent2_light']}; }}
.w-sign {{ font-family: {SYMBOL_FONTS}; font-size: 27px; fill: #F4EDEA; fill-opacity: 0.88; }}
.w-planet {{ font-family: {SYMBOL_FONTS}; font-size: 28px; fill: {t['accent_light']}; }}
.w-house {{ font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 14px; fill: #F4EDEA; fill-opacity: 0.6; }}
.w-angle {{ font-family: Anton, 'Arial Narrow', sans-serif; font-size: 15px; letter-spacing: 1px; fill: {t['accent2_light']}; }}
.prepared {{ margin: 4mm 0 0; font-weight: 700; font-size: 21pt; line-height: 1.1; color: #F4EDEA; }}
.prepared .it {{ font-style: italic; color: {t['accent_light']}; }}
.cover .meta {{ margin: 2.2mm 0 0; font-family: Anton, 'Arial Narrow', sans-serif; font-size: 7.5pt; letter-spacing: 0.26em; color: rgba(205,182,236,0.9); }}
.strip {{ margin: 6mm auto 0; width: 168mm; border-collapse: collapse; table-layout: fixed; }}
.strip td {{ padding: 2.2mm 1mm; text-align: center; border: 0.6pt solid rgba(255,227,236,0.22); background: rgba(16,11,26,0.55); }}
.c-label {{ font-family: Anton, 'Arial Narrow', sans-serif; font-size: 6.5pt; letter-spacing: 0.2em; text-transform: uppercase; color: {t['accent_light']}; }}
.c-value {{ margin-top: 0.6mm; font-size: 10pt; font-weight: 500; color: #F4EDEA; }}
.c-house {{ margin-top: 0.4mm; font-style: italic; font-size: 7pt; color: rgba(240,226,232,0.6); }}

.back {{ break-after: auto; break-before: page; }}
.back-inner {{ padding-top: 112mm; }}
.back .logo {{ width: 44mm; }}
.back .stars-row {{ margin: 9mm 0 5mm; color: {t['accent_light']}; letter-spacing: 0.6em; font-size: 10pt; }}
.back .site {{ font-family: Anton, 'Arial Narrow', sans-serif; font-size: 9pt; letter-spacing: 0.36em; text-transform: uppercase; color: #F4EDEA; }}
.back .note {{ margin-top: 3mm; font-style: italic; font-size: 9pt; color: rgba(240,226,232,0.6); }}

/* ── the report: light pages ── */
.report {{ counter-reset: chap; }}
.report > h2 {{
  break-before: page; break-after: avoid;
  counter-increment: chap;
  margin: 6mm 0 7mm; font-weight: 700; font-size: 25pt; line-height: 1.12; color: #1E1A24;
}}
.report > h2::before {{
  content: counter(chap, decimal-leading-zero) "   ✦";
  display: block; margin-bottom: 4mm;
  font-family: Anton, 'Arial Narrow', sans-serif; font-weight: 400; font-size: 10pt; letter-spacing: 0.34em; color: {t['accent']};
}}
.report > h2::after {{
  content: ""; display: block; margin-top: 6mm; width: 70mm; height: 1.2pt;
  background: linear-gradient(90deg, {t['accent']} 0%, {t['accent2_light']} 55%, rgba(255,255,255,0) 100%);
}}
.report > h2:first-child + p {{ font-size: 14.5pt; line-height: 1.7; font-style: italic; color: #2A2230; }}
.report h3 {{ break-after: avoid; margin: 7mm 0 2.5mm; font-weight: 700; font-style: italic; font-size: 13pt; color: #1E1A24; }}
.report h3::before {{ content: "✦  "; font-style: normal; font-weight: 400; font-size: 9pt; color: {t['accent']}; }}
.report p {{ margin: 0 0 3.4mm; font-size: 11pt; line-height: 1.78; color: #3A3036; orphans: 3; widows: 3; }}
.report strong {{ color: #1E1A24; }}

/* the message from the chart: a small window of night sky */
.message-callout {{
  break-before: page; break-inside: avoid;
  margin: 4mm 0 0; padding: 14mm 13mm 12mm; border-radius: 5mm;
  color: #F4EDEA; text-align: left;
  background-color: #0A0712;
  background-image:
    radial-gradient(circle at 80% 15%, rgba({t['glow']},0.40) 0%, rgba(10,7,18,0) 55%),
    radial-gradient(circle at 10% 95%, rgba({t['glow2']},0.32) 0%, rgba(10,7,18,0) 50%),
    url("{stars_small}");
  background-size: 100% 100%;
  background-repeat: no-repeat;
}}
.message-callout h2 {{ margin: 0 0 7mm; font-family: Anton, 'Arial Narrow', sans-serif; font-weight: 400; font-size: 12pt; letter-spacing: 0.32em; text-transform: uppercase; color: {t['accent_light']}; }}
.message-callout h2::before {{ content: "✦   "; }}
.report .message-callout p {{ margin: 0 0 4mm; font-style: italic; font-size: 13.5pt; line-height: 1.85; color: #F4EDEA; }}
.report .message-callout strong, .report .message-callout h3 {{ color: #FFFFFF; }}

/* steps and other closing sections: a soft tinted card */
.steps-section, .business-section {{
  break-before: page;
  margin: 4mm 0 0; padding: 11mm 12mm 7mm; border-radius: 5mm;
  background: {t['tint']}; border: 0.8pt solid {t['accent']};
}}
.steps-section h2, .business-section h2 {{ margin: 0 0 6mm; font-weight: 700; font-size: 22pt; line-height: 1.15; color: #1E1A24; }}
.steps-section h2::after, .business-section h2::after {{
  content: ""; display: block; margin-top: 5mm; width: 50mm; height: 1.2pt;
  background: linear-gradient(90deg, {t['accent']} 0%, rgba(255,255,255,0) 100%);
}}
.report .steps-section h3 {{ font-family: Anton, 'Arial Narrow', sans-serif; font-style: normal; font-weight: 400; font-size: 9.5pt; letter-spacing: 0.24em; text-transform: uppercase; color: {t['accent']}; margin-top: 6mm; }}
.ornament {{ margin: 10mm 0 0; text-align: center; color: {t['accent']}; letter-spacing: 0.6em; font-size: 10pt; }}
</style>
</head>
<body>

<section class="dark cover">
  {logo_html}
  <div class="eyebrow">A Celestial Blueprint Report</div>
  <h1 class="brand"><span class="l1">{esc(t['line1'])}</span><span class="l2">{esc(t['line2'])}</span></h1>
  <p class="tagline">{esc(t['tagline'])}</p>
  <div class="wheel-wrap">{wheel}</div>
  <p class="prepared">{name_e}{poss} <span class="it">{esc(t['line1'].replace('The ', ''))} Blueprint</span></p>
  <p class="meta">{meta}</p>
  <table class="strip">{strip}</table>
</section>

<div class="report">
{report_body_html}
<p class="ornament">✦ ✦ ✦</p>
</div>

<section class="dark back">
  <div class="back-inner">
    {logo_html}
    <div class="stars-row">✦ ✦ ✦</div>
    <div class="site">Lunabylena.com</div>
    <div class="note">Whole Sign houses · Swiss Ephemeris</div>
  </div>
</section>

</body></html>"""
