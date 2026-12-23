"""
PDF design shared by the Celestial Blueprint reports (bold light design, like the website).

Cream cover with a coloured title box and the customer's own chart wheel, cream
pages inside, a coloured back cover. Rendered by WeasyPrint, so everything here is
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
    # same colours as each report's sales page (bold light design)
    "love": {
        "line1": "The Love", "line2": "Blueprint",
        "tagline": "Love · Desire · Partnership · Intimacy",
        "main": "#F4A9C0", "soft": "#F9D6E1", "deep": "#AA3157", "hard": "#C04C2D",
        "art": "love",
    },
    "purpose": {
        "line1": "The Purpose", "line2": "Blueprint",
        "tagline": "Life Purpose · Career · Personal Brand",
        "main": "#F5B47A", "soft": "#FBE3C6", "deep": "#C04C2D", "hard": "#5B3FA8",
        "art": "purpose",
    },
    "shadow": {
        "line1": "The Shadow", "line2": "Blueprint",
        "tagline": "The Wound · The Pattern · The Hidden Gift",
        "main": "#CDB6EC", "soft": "#EAE0FA", "deep": "#5B3FA8", "hard": "#C04C2D",
        "art": "shadow",
    },
}
INK, CREAM = "#1E1416", "#F6EEE8"
WHEEL_MM = 98

SYMBOL_FONTS = "'Noto Sans Symbols', 'Noto Sans Symbols 2', 'DejaVu Sans', 'Segoe UI Symbol', 'Apple Symbols', sans-serif"


def _data_uri(mime, raw):
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


_IMG_CACHE = {}
_HERE = os.path.dirname(os.path.abspath(__file__))


def _logo():
    """The Luna by Lena logo (dark ink, as on the website) as a data URI."""
    if "logo" not in _IMG_CACHE:
        try:
            with open(os.path.join(_HERE, "static", "luna-logo.png"), "rb") as f:
                _IMG_CACHE["logo"] = _data_uri("image/png", f.read())
        except Exception as e:  # never let the logo stop a report going out
            print(f"PDF logo skipped: {e}")
            _IMG_CACHE["logo"] = ""
    return _IMG_CACHE["logo"]


def _art(kind):
    """The report's planet illustration from the homepage, scaled down, as a data URI."""
    key = "art-" + kind
    if key not in _IMG_CACHE:
        uri = ""
        try:
            from PIL import Image
            import io
            im = Image.open(os.path.join(_HERE, "static", "home", f"{kind}.jpg")).convert("RGB")
            im.thumbnail((560, 560))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=84)
            uri = _data_uri("image/jpeg", buf.getvalue())
        except Exception as e:
            print(f"PDF illustration skipped: {e}")
        _IMG_CACHE[key] = uri
    return _IMG_CACHE[key]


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

    line = INK
    out.append(f'<circle cx="{C}" cy="{C}" r="{R_OUT}" fill="#FFFFFF"/>')
    out.append(f'<circle cx="{C}" cy="{C}" r="{R_HOUSE}" fill="{t["soft"]}" fill-opacity="0.55"/>')
    for r, op, wdt in ((R_OUT, 1, 3), (R_SIGN, 0.7, 1.4), (R_HOUSE, 0.45, 1.2), (R_ASP, 0.35, 1)):
        out.append(f'<circle cx="{C}" cy="{C}" r="{r}" fill="none" stroke="{line}" stroke-opacity="{op}" stroke-width="{wdt}"/>')

    for i in range(12):
        x1, y1 = pt(i * 30, R_HOUSE); x2, y2 = pt(i * 30, R_OUT)
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{line}" stroke-opacity="0.6" stroke-width="1.2"/>')
        gx, gy = pt(i * 30 + 15, (R_OUT + R_SIGN) / 2)
        label(gx, gy, SIGN_GLYPHS[i], "sign")
        for d in range(5, 30, 5):
            a1, b1 = pt(i * 30 + d, R_SIGN); a2, b2 = pt(i * 30 + d, R_SIGN - (3 if d % 10 else 6))
            out.append(f'<line x1="{a1:.1f}" y1="{b1:.1f}" x2="{a2:.1f}" y2="{b2:.1f}" stroke="{line}" stroke-opacity="0.4" stroke-width="1"/>')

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
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" stroke-opacity="0.85" stroke-width="1.8"/>')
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
        out.append(f'<line x1="{tx1:.1f}" y1="{ty1:.1f}" x2="{tx2:.1f}" y2="{ty2:.1f}" stroke="{t["deep"]}" stroke-width="2.4"/>')
        gx, gy = pt(q["disp"], R_PL)
        if abs(((q["disp"] - q["lon"] + 180) % 360) - 180) > 1.5:
            cx1, cy1 = pt(q["lon"], R_HOUSE - 10); cx2, cy2 = pt(q["disp"], R_PL + 14)
            out.append(f'<line x1="{cx1:.1f}" y1="{cy1:.1f}" x2="{cx2:.1f}" y2="{cy2:.1f}" stroke="{line}" stroke-opacity="0.35" stroke-width="0.8"/>')
        label(gx, gy, q["glyph"], "planet")
        pos[q["name"]] = q["lon"]

    asp_cols = {"trine": t["deep"], "sextile": t["deep"],
                "square": t["hard"], "opposition": t["hard"]}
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
        op = 0.35 + 0.55 * (1 - orb / 6)
        dash = ' stroke-dasharray="4 3"' if kind in ("sextile", "square") else ""
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{asp_cols[kind]}" stroke-opacity="{op:.2f}" stroke-width="1.5"{dash}/>')

    svg = ('<svg class="wheel" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="600" height="600">'
           + "".join(out) + "</svg>")
    k = WHEEL_MM / 600  # mm per SVG unit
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
            f"{esc(str(birth_info['city']))}, {esc(str(birth_info['country']))}")
    logo = _logo()
    logo_html = f'<img class="logo" src="{logo}" alt="Luna by Lena">' if logo else ""
    art = _art(t["art"])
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
    back_art = f'<div class="back-art"><img src="{art}" alt=""></div>' if art else ""
    D = "Anton, 'Arial Narrow', sans-serif"  # display face: tall, condensed capitals like the website

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>{esc(t['line1'])} {esc(t['line2'])}: {name_e}</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=DM+Sans:ital,wght@0,400;0,500;0,700;1,400&family=Playfair+Display:ital,wght@0,400;0,500;0,700;1,400;1,500;1,700&family=Noto+Sans+Symbols&family=Noto+Sans+Symbols+2&display=swap');
@page {{
  size: A4; margin: 24mm 21mm 24mm; background: {CREAM};
  @top-center {{ content: "{running}   ✦   {running_name}"; font-family: {D}; font-size: 7.5pt; letter-spacing: 0.2em; color: {t['deep']}; }}
  @bottom-center {{ content: "✦  " counter(page) "  ✦"; font-family: 'DM Sans', sans-serif; font-weight: 700; font-size: 8.5pt; color: {INK}; }}
}}
@page full {{
  margin: 0; background: {CREAM};
  @top-center {{ content: none; }}
  @bottom-center {{ content: none; }}
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{ font-family: 'DM Sans', Helvetica, Arial, sans-serif; color: {INK}; }}

/* ── cover ── */
.full {{ page: full; break-after: page; width: 210mm; height: 296.6mm; overflow: hidden; position: relative; text-align: center; }}
.cover {{ padding: 11mm 15mm 0; }}
.logo {{ width: 27mm; height: auto; }}
.hero {{
  position: relative; margin: 5mm 0 0; padding: 8mm 10mm 8mm;
  background: {t['main']}; border: 0.6mm solid {INK}; border-right-width: 2.2mm; border-bottom-width: 2.2mm; border-radius: 7mm;
}}
.pill {{
  display: inline-block; padding: 1.3mm 3.6mm 1.1mm; border: 0.5mm solid {INK}; border-radius: 10mm; background: {CREAM};
  font-family: {D}; font-size: 7.5pt; letter-spacing: 0.08em; text-transform: uppercase; color: {INK};
}}
.brand {{ margin: 4mm 0 0; font-family: {D}; font-weight: 400; font-size: 48pt; line-height: 0.98; letter-spacing: 0.005em; text-transform: uppercase; }}
.brand .l1 {{ color: {INK}; }}
.brand .l2 {{ color: {t['deep']}; }}
.hero .tagline {{ margin: 3mm 0 0; font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 11pt; color: {INK}; }}
.wheel-zone {{ position: relative; margin: 6mm auto 0; width: {WHEEL_MM}mm; height: {WHEEL_MM}mm; }}
.wheel-wrap {{ position: absolute; left: 0; top: 0; width: {WHEEL_MM}mm; height: {WHEEL_MM}mm; }}
.wheel {{ width: {WHEEL_MM}mm; height: {WHEEL_MM}mm; position: absolute; left: 0; top: 0; }}
.wl {{ position: absolute; width: 12mm; height: 6mm; line-height: 6mm; text-align: center; color: {INK}; }}
.wl-sign {{ font-family: 'DejaVu Sans', {SYMBOL_FONTS}; font-size: 11.5pt; color: {INK}; }}
.wl-planet {{ font-family: 'DejaVu Sans', {SYMBOL_FONTS}; font-size: 12.5pt; color: {t['deep']}; }}
.wl-house {{ font-family: 'DM Sans', sans-serif; font-size: 6.5pt; font-weight: 700; color: rgba(30,20,22,0.6); }}
.wl-angle {{ font-family: {D}; font-size: 7.5pt; letter-spacing: 0.5pt; color: {INK}; }}
.prepared {{ margin: 5mm 0 0; font-family: {D}; font-weight: 400; font-size: 25pt; line-height: 1; text-transform: uppercase; color: {INK}; }}
.prepared .it {{ color: {t['deep']}; }}
.meta {{
  display: inline-block; margin: 3mm 0 0; padding: 1.4mm 4mm; border: 0.5mm solid {INK}; border-radius: 10mm; background: {t['soft']};
  font-size: 8pt; font-weight: 700; color: {INK};
}}
.strip {{ margin: 5mm auto 0; width: 176mm; border-collapse: separate; border-spacing: 2mm 2mm; table-layout: fixed; }}
.strip td {{ padding: 2mm 1mm 1.8mm; text-align: center; background: #FFFFFF; border: 0.5mm solid {INK}; border-radius: 3mm; }}
.c-label {{ font-family: {D}; font-size: 6.5pt; letter-spacing: 0.1em; text-transform: uppercase; color: {t['deep']}; }}
.c-value {{ margin-top: 0.6mm; font-size: 9.5pt; font-weight: 700; color: {INK}; }}
.c-house {{ margin-top: 0.3mm; font-size: 6.5pt; color: rgba(30,20,22,0.58); }}

/* ── back cover ── */
.back {{ break-after: auto; break-before: page; background: {t['main']}; }}
.back-art {{
  margin: 62mm auto 0; width: 72mm; height: 72mm; overflow: hidden;
  border: 0.7mm solid {INK}; border-right-width: 2.4mm; border-bottom-width: 2.4mm; border-radius: 7mm; background: {t['soft']};
  transform: rotate(-4deg);
}}
.back-art img {{ width: 100%; height: 100%; display: block; }}
.back-foot {{ margin-top: 30mm; }}
.back .logo {{ width: 36mm; }}
.back .site {{ margin-top: 4mm; font-family: {D}; font-size: 11pt; letter-spacing: 0.16em; text-transform: uppercase; color: {INK}; }}
.back .note {{ margin-top: 2mm; font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 9pt; color: rgba(30,20,22,0.72); }}

/* ── the report pages ── */
.report {{ counter-reset: chap; }}
.report > h2 {{
  break-before: page; break-after: avoid;
  counter-increment: chap;
  margin: 4mm 0 8mm; font-family: {D}; font-weight: 400; font-size: 31pt; line-height: 1.02; text-transform: uppercase; color: {INK};
}}
.report > h2::before {{
  content: "Chapter " counter(chap, decimal-leading-zero);
  display: block; width: 27mm; text-align: center; margin-bottom: 5mm; padding: 1.3mm 0 1.1mm;
  border: 0.5mm solid {INK}; border-radius: 10mm; background: {t['main']};
  font-size: 8pt; letter-spacing: 0.1em; line-height: 1.2; color: {INK};
}}
.report > h2::after {{
  content: ""; display: block; margin-top: 6mm; width: 40mm; height: 0;
  border-top: 0.4mm solid {INK};
}}
.report > h2:first-child + p {{ font-family: 'Playfair Display', Georgia, serif; font-size: 14pt; line-height: 1.65; font-style: italic; color: {INK}; }}
.report h3 {{ break-after: avoid; margin: 8mm 0 2.6mm; font-family: {D}; font-weight: 400; font-size: 13pt; letter-spacing: 0.02em; text-transform: uppercase; color: {t['deep']}; }}
.report p {{ margin: 0 0 3.4mm; font-size: 10.5pt; line-height: 1.72; color: rgba(30,20,22,0.86); orphans: 3; widows: 3; }}
.report strong {{ color: {INK}; font-weight: 700; }}
.report em {{ font-family: 'Playfair Display', Georgia, serif; }}

/* the message from the chart: a coloured card, like the boxes on the website */
.message-callout {{
  break-before: page; break-inside: avoid;
  margin: 4mm 0 0; padding: 13mm 13mm 11mm; text-align: left;
  background: {t['main']}; border: 0.6mm solid {INK}; border-right-width: 2.2mm; border-bottom-width: 2.2mm; border-radius: 6mm;
}}
.message-callout h2 {{
  display: inline-block; margin: 0 0 7mm; padding: 1.6mm 4mm 1.3mm; border: 0.5mm solid {INK}; border-radius: 10mm; background: {CREAM};
  font-family: {D}; font-weight: 400; font-size: 10pt; letter-spacing: 0.1em; text-transform: uppercase; color: {INK};
}}
.message-callout h2::before {{ content: "✦  "; color: {t['deep']}; }}
.report .message-callout p {{ margin: 0 0 4mm; font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 13.5pt; line-height: 1.8; color: {INK}; }}
.report .message-callout strong, .report .message-callout h3 {{ color: {INK}; }}

/* steps and other closing sections: a white card */
.steps-section, .business-section {{
  break-before: page;
  margin: 4mm 0 0; padding: 11mm 12mm 7mm;
  background: #FFFFFF; border: 0.6mm solid {INK}; border-right-width: 2.2mm; border-bottom-width: 2.2mm; border-radius: 6mm;
}}
.steps-section h2, .business-section h2 {{ margin: 0 0 6mm; font-family: {D}; font-weight: 400; font-size: 25pt; line-height: 1.02; text-transform: uppercase; color: {INK}; }}
.steps-section h2::after, .business-section h2::after {{
  content: ""; display: block; margin-top: 5mm; width: 40mm; height: 0;
  border-top: 0.4mm solid {INK};
}}
.report .steps-section h3 {{ font-size: 11pt; letter-spacing: 0.06em; margin-top: 6mm; }}
.ornament {{ margin: 10mm 0 0; text-align: center; color: {t['deep']}; letter-spacing: 0.6em; font-size: 10pt; }}
</style>
</head>
<body>

<section class="full cover">
  {logo_html}
  <div class="hero">
    <span class="pill">A Celestial Blueprint Report</span>
    <h1 class="brand"><span class="l1">{esc(t['line1'])}</span> <span class="l2">{esc(t['line2'])}</span></h1>
    <p class="tagline">{esc(t['tagline'])}</p>
  </div>
  <div class="wheel-zone"><div class="wheel-wrap">{wheel}</div></div>
  <p class="prepared">{name_e}{poss} <span class="it">{esc(t['line1'].replace('The ', ''))} Blueprint</span></p>
  <p class="meta">{meta}</p>
  <table class="strip">{strip}</table>
</section>

<div class="report">
{report_body_html}
<p class="ornament">✦ ✦ ✦</p>
</div>

<section class="full back">
  {back_art}
  <div class="back-foot">
    {logo_html}
    <div class="site">Lunabylena.com</div>
    <div class="note">Whole Sign houses · Swiss Ephemeris</div>
  </div>
</section>

</body></html>"""
