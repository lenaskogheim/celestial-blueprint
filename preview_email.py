"""Email the free preview reading to the visitor once it has finished writing on screen.

No extra AI cost: it reuses the text that was just streamed to the browser. Nothing is stored;
the text only lives in memory until the email is handed to Resend.
The button (/buy/<kind>/<encrypted details>) opens Stripe checkout with their details filled in. The details
are encrypted in the link and stored nowhere; the link works for 72 hours. If it can't be made, it links
back to the reading on the site instead.
"""
import html as _h
import json
import re
import threading

SITE = "https://www.lunabylena.com"
INK, CREAM = "#1E1416", "#F6EEE8"

THEMES = {
    "love":    {"main": "#F4A9C0", "soft": "#F9D6E1", "deep": "#AA3157", "title": ("THE LOVE", "BLUEPRINT"), "report": "Love Blueprint"},
    "purpose": {"main": "#F5B47A", "soft": "#FBE3C6", "deep": "#C04C2D", "title": ("THE PURPOSE", "BLUEPRINT"), "report": "Purpose Blueprint"},
    "shadow":  {"main": "#CDB6EC", "soft": "#EAE0FA", "deep": "#5B3FA8", "title": ("THE SHADOW", "BLUEPRINT"), "report": "Shadow Blueprint"},
}


def link(kind, data):
    """Back to where they read it: the quiz page or the report's own page. Only the report kind and the source tag go in the URL."""
    if (data or {}).get("from") == "reading":
        return f"{SITE}/reading?k={kind}&utm_source=preview-email"
    return f"{SITE}/{kind}?utm_source=preview-email"


def _inline(s):
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", _h.escape(s))


def _body(text, t):
    """Same structure as the on-screen preview: opening paragraphs, then one card per chapter teaser."""
    p = "margin:0 0 18px;"
    card = f"border:2px solid {INK};border-radius:18px;background:{t['soft']};padding:22px 22px 18px;margin:30px 0 0;"
    tag = (f"display:inline-block;padding:4px 11px;border:2px solid {INK};border-radius:999px;background:{t['main']};"
           "font-family:'Bricolage Grotesque',Impact,'Arial Narrow Bold',sans-serif;font-weight:800;font-size:11px;letter-spacing:0.05em;text-transform:uppercase;")
    head = f"font-family:'Bricolage Grotesque',Impact,'Arial Narrow Bold',sans-serif;font-weight:800;font-size:22px;line-height:1.1;text-transform:uppercase;margin:12px 0 10px;color:{INK};"
    out, para, state = [], [], {"card": False}

    def flush():
        if para:
            out.append(f'<p style="{p}">{_inline(" ".join(para))}</p>')
            para.clear()

    def close_card():
        out.append(f'<p style="margin:4px 0 0;font-family:\'DM Sans\',Helvetica,Arial,sans-serif;font-weight:700;font-size:14px;color:{t["deep"]};">&#128274; The full chapter is in your report</p></div>')

    for raw in text.split("\n"):
        line = raw.strip()
        if line.startswith("## "):
            flush()
            if state["card"]:
                close_card()
            out.append(f'<div style="{card}"><span style="{tag}">&#10022; From your full report</span>'
                       f'<div style="{head}">{_h.escape(line[3:].strip())}</div>')
            state["card"] = True
        elif not line:
            flush()
        else:
            para.append(re.sub(r"^#+\s*", "", line))
    flush()
    if state["card"]:
        close_card()
    return "".join(out)


def build_html(kind, name, text, url, price="€27"):
    t = THEMES[kind]
    first = _h.escape((name or "").strip().split(" ")[0])
    display = "font-family:'Bricolage Grotesque',Impact,'Arial Narrow Bold',sans-serif;font-weight:800;text-transform:uppercase;"
    box = f"border:2px solid {INK};border-right-width:6px;border-bottom-width:6px;border-radius:22px;"
    button = (f"display:inline-block;padding:16px 28px;border:2px solid {INK};border-right-width:5px;border-bottom-width:5px;border-radius:999px;"
              f"background:{CREAM};color:{INK};text-decoration:none;{display}font-size:16px;letter-spacing:0.03em;")
    return f"""<!DOCTYPE html>
<html><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75,800&family=DM+Sans:wght@400;700&family=Playfair+Display:ital@1&family=Mrs+Saint+Delafield&display=swap" rel="stylesheet">
</head>
<body style="margin:0;padding:0;background:{CREAM};font-family:'DM Sans',Helvetica,Arial,sans-serif;" bgcolor="{CREAM}">
<table width="100%" cellpadding="0" cellspacing="0" bgcolor="{CREAM}" style="background:{CREAM};padding:36px 14px 40px;">
<tr><td align="center">
  <table width="580" cellpadding="0" cellspacing="0" style="max-width:580px;width:100%;">

    <tr><td style="text-align:center;padding-bottom:22px;">
      <a href="{SITE}" style="text-decoration:none;"><img src="{SITE}/static/luna-logo.png" alt="Luna by Lena" width="86" style="width:86px;height:auto;border:0;"></a>
    </td></tr>

    <tr><td bgcolor="{t['main']}" style="background:{t['main']};{box}padding:30px 24px 30px;text-align:center;">
      <span style="display:inline-block;padding:5px 13px;border:2px solid {INK};border-radius:999px;background:{CREAM};{display}font-size:11px;letter-spacing:0.06em;color:{INK};">Your free reading</span>
      <div style="{display}font-size:46px;line-height:0.95;letter-spacing:-0.01em;color:{INK};margin-top:16px;">{t['title'][0]}</div>
      <div style="{display}font-size:46px;line-height:0.95;letter-spacing:-0.01em;color:{t['deep']};">{t['title'][1]}</div>
    </td></tr>

    <tr><td style="height:22px;line-height:22px;font-size:0;">&nbsp;</td></tr>

    <tr><td bgcolor="#FFFFFF" style="background:#FFFFFF;{box}padding:32px 30px 30px;font-family:'DM Sans',Helvetica,Arial,sans-serif;font-size:16px;line-height:1.75;color:{INK};text-align:left;">
      <p style="margin:0 0 18px;">Dear {first},</p>
      <p style="margin:0 0 26px;">Here is the free reading you just read on my site, so you can come back to it whenever you like.</p>
      <div style="font-family:'Playfair Display',Georgia,serif;font-size:17px;line-height:1.75;">{_body(text, t)}</div>
      <p style="margin:30px 0 2px;font-family:'Playfair Display',Georgia,serif;font-style:italic;">With warmth,</p>
      <p style="margin:0;font-family:'Mrs Saint Delafield',cursive;font-size:36px;color:{t['deep']};line-height:1.1;">Lena</p>
    </td></tr>

    <tr><td style="height:22px;line-height:22px;font-size:0;">&nbsp;</td></tr>

    <tr><td bgcolor="{t['main']}" style="background:{t['main']};{box}padding:28px 24px 26px;text-align:center;font-family:'DM Sans',Helvetica,Arial,sans-serif;color:{INK};">
      <div style="{display}font-size:26px;line-height:1.05;">Read the whole story</div>
      <p style="margin:12px auto 20px;max-width:430px;font-size:15px;line-height:1.6;">Your complete {t['report']} goes through every chapter of your chart, written for you, as a designed PDF you keep.</p>
      <a href="{url}" style="{button}">Get your full report &middot; {price}</a>
      <p style="margin:14px 0 0;font-size:12px;line-height:1.5;color:#4A3A3D;">Your details are already filled in. Secure payment with Stripe.<br>This button works for 72 hours after your reading.</p>
    </td></tr>

    <tr><td style="padding-top:30px;text-align:center;">
      <div style="{display}font-size:14px;letter-spacing:0.12em;color:{INK};">
        <a href="{SITE}" style="color:{INK};text-decoration:none;">Lunabylena.com</a>
      </div>
      <div style="font-family:'Playfair Display',Georgia,serif;font-style:italic;font-size:12px;color:#7A6A6D;margin-top:6px;">
        You get this email because you asked for a free reading. You are only on my newsletter if you ticked the box.
      </div>
    </td></tr>

  </table>
</td></tr>
</table>
</body></html>"""


def tee(events, kind, name, email, data, send, price="€27", buy_url=None, on_sent=None):
    """Pass the preview stream through unchanged; when it finishes, email the full text in the background."""
    parts = []
    for ev in events:
        if ev.startswith("data: "):
            try:
                msg = json.loads(ev[6:])
            except ValueError:
                msg = {}
            if msg.get("type") == "text":
                parts.append(msg.get("content", ""))
            elif msg.get("type") == "done" and "".join(parts).strip():
                text = "".join(parts)
                first = (name or "").strip().split(" ")[0]

                def go():
                    url = None
                    try:
                        url = buy_url() if buy_url else None   # straight to Stripe with their details filled in
                    except Exception as e:
                        print(f"Preview email: could not create checkout ({type(e).__name__}); linking to the reading instead")
                    url = url or link(kind, data)
                    try:
                        ok = send(email, name, build_html(kind, name, text, url, price), None,
                                  subject=f"Your free {THEMES[kind]['report']} reading ✦ {first}")
                        if ok and on_sent:
                            on_sent()
                    except Exception as e:
                        print(f"Preview email failed: {e}")
                threading.Thread(target=go, daemon=True).start()
        yield ev
