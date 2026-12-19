"""Anonymous visitor funnel: counts the steps visitors take, and the owner dashboard at /admin/funnel.

No cookies or device storage for visitors, no names, emails or IP addresses. A "visit" is a random id
that only lives while the page is open. Off unless the FUNNEL_KEY environment variable is set.
The same key opens the dashboard. Database setup: sql/funnel_setup.sql
"""
import os, re, json, hmac, hashlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
from flask import Blueprint, request, render_template, redirect, make_response

# Public values (the anon key is visible in any browser using the Identity Recode app); FUNNEL_KEY is the secret.
SUPABASE_URL = os.environ.get("FUNNEL_SUPABASE_URL", "https://nbeoszmgepjfibyeusqr.supabase.co").rstrip("/")
SUPABASE_ANON = os.environ.get("FUNNEL_SUPABASE_ANON_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5iZW9zem1nZXBqZmlieWV1c3FyIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODAyMzA4MTYsImV4cCI6MjA5NTgwNjgxNn0.sd81C-b1IrwsX48F3ayOGYrhP4wGt7ppVle1wYkuvAc")

KINDS = {"love": "Love", "purpose": "Purpose", "shadow": "Shadow", "reading": "Quiz"}
FUNNEL = [
    ("visit", "Opened the page"),
    ("form_view", "Reached the form"),
    ("form_start", "Started filling it in"),
    ("submit", "Asked for the preview"),
    ("preview_shown", "Saw the preview"),
    ("paywall_seen", "Reached the buy button"),
    ("unlock", "Clicked buy"),
    ("paid", "Paid"),
]
SCROLL = [("example", "Real example"), ("inside", "What's inside"), ("price", "Price"),
          ("faq", "Questions"), ("form_view", "Form")]
TROUBLE = [("cancelled", "Came back from Stripe without paying"), ("returned", "Came back later to a saved preview"),
           ("form_error", "Got an error message in the form"), ("preview_error", "Preview failed to load"),
           ("checkout_error", "Checkout failed to open")]
# The quiz at /reading has its own journey: three questions before the birth details
QUIZ_FUNNEL = [
    ("visit", "Opened the quiz"),
    ("q_focus", "Chose Love, Purpose or Shadow"),
    ("q_situation", "Picked their situation"),
    ("q_details", "Reached the birth details"),
    ("form_start", "Started filling them in"),
    ("submit", "Asked for the preview"),
    ("preview_shown", "Saw the preview"),
    ("paywall_seen", "Reached the buy button"),
    ("unlock", "Clicked buy"),
    ("paid", "Paid"),
]
QUIZ_CHOICES = [("q_love", "Chose Love"), ("q_purpose", "Chose Purpose"), ("q_shadow", "Chose Shadow"),
                ("q_wrote", "Wrote in their own words"),
                ("inside", "After the preview: read what's inside"), ("price", "After the preview: reached the price"),
                ("faq", "After the preview: reached the questions"),
                ("back_to_quiz", "Went back to the quiz after the preview")]
CLIENT_STEPS = {s for s, _ in FUNNEL + SCROLL + TROUBLE + QUIZ_FUNNEL + QUIZ_CHOICES} - {"paid"}
BOTS = re.compile(r"bot|crawl|spider|slurp|preview|headless|lighthouse|facebookexternalhit|monitor", re.I)
COOKIE = "funnel_owner"
KIT_TAGS = {"love": "love-blueprint", "purpose": "purpose-blueprint", "shadow": "shadow-blueprint"}
_kit_cache = {}

bp = Blueprint("funnel", __name__)
_pool = ThreadPoolExecutor(max_workers=2)


def _key():
    return os.environ.get("FUNNEL_KEY", "").strip()


def _rpc(fn, payload):
    r = requests.post(f"{SUPABASE_URL}/rest/v1/rpc/{fn}", json={"p_key": _key(), **payload}, timeout=10,
                      headers={"apikey": SUPABASE_ANON, "Authorization": f"Bearer {SUPABASE_ANON}"})
    r.raise_for_status()
    return r.json() if r.content else None


def _store(visit, kind, step, device, source):
    try:
        _rpc("funnel_track", {"p_visit": visit, "p_kind": kind, "p_step": step, "p_device": device, "p_source": source})
    except Exception as e:
        print(f"[funnel] could not save {step}: {type(e).__name__}")


def _owner_token():
    return hmac.new(_key().encode(), b"funnel-owner-v1", hashlib.sha256).hexdigest()


def _is_owner():
    return bool(_key()) and hmac.compare_digest(request.cookies.get(COOKIE, "").encode(), _owner_token().encode())


def _clean(visit, device, source):
    """Validated (visit, device, source), or None if the visit id is not one of ours."""
    if not re.fullmatch(r"[a-f0-9]{24}", str(visit or "")):
        return None
    source = re.sub(r"[^a-z0-9._ -]", "", str(source or "").lower())[:40]
    return visit, device if device in ("phone", "computer") else "", source


def checkout_tag(data):
    """Value for the Stripe metadata, so a payment is counted on the same visit that clicked buy."""
    c = _clean(*(str((data or {}).get("funnel", "")).split("|") + ["", "", ""])[:3])
    return "|".join(c) if c else ""


def cancel_suffix(data):
    tag = checkout_tag(data)
    return "&fv=" + tag.split("|")[0] if tag else ""


def track_paid(kind, session):
    """Count a verified payment. Reloading the thank-you page does not count it twice. Never raises."""
    try:
        if not _key() or _is_owner() or not session.livemode:
            return
        meta = session.metadata.to_dict()
        if meta.get("src") == "reading":
            kind = "reading"
        c = _clean(*(meta.get("funnel", "").split("|") + ["", "", ""])[:3])
        if not c:
            c = (hashlib.sha256(session.id.encode()).hexdigest()[:24], "", "")
        _pool.submit(_store, c[0], kind, "paid", c[1], c[2])
    except Exception as e:
        print(f"[funnel] could not count payment: {type(e).__name__}")


@bp.route("/t", methods=["POST"])
def track():
    if _key() and not _is_owner() and (request.content_length or 0) < 600 \
            and not BOTS.search(request.headers.get("User-Agent", "bot")):
        d = request.get_json(force=True, silent=True)
        if isinstance(d, dict) and d.get("k") in KINDS and d.get("s") in CLIENT_STEPS:
            c = _clean(d.get("v"), d.get("d"), d.get("r"))
            if c:
                _pool.submit(_store, c[0], d["k"], d["s"], c[1], c[2])
    return "", 204


def build_report(rows, days, kind, today):
    """Turn the grouped rows from the database into everything the dashboard shows."""
    def steps(rs):
        out = defaultdict(int)
        for r in rs:
            out[r["step"]] += r["n"]
        return out

    def rate(a, b):
        return None if not b else round(100 * a / b, 1 if a and 100 * a / b < 10 else None)

    shown = [r for r in rows if kind == "all" or r["kind"] == kind]
    t = steps(shown)
    steps_shown = QUIZ_FUNNEL if kind == "reading" else FUNNEL
    top = max([t[s] for s, _ in steps_shown] + [1])
    funnel, prev, worst = [], None, None
    for s, label in steps_shown:
        n = t[s]
        lost = max(prev["n"] - n, 0) if prev else 0
        row = {"label": label, "n": n, "width": 100 * n / top, "lost": lost,
               "keep": min(rate(n, prev["n"]) or 0, 100) if prev and prev["n"] else None}
        # Only call out a drop when enough people reached the step before it
        if prev and prev["n"] >= 20 and (worst is None or row["keep"] < worst["keep"]):
            worst = {"from": prev["label"], "to": label, "keep": row["keep"], "lost": lost, "of": prev["n"], "row": row}
        funnel.append(row)
        prev = row
    if worst:
        worst["row"]["worst"] = True

    dates = [(today - timedelta(days=i)) for i in range(days - 1, -1, -1)]
    daily = defaultdict(lambda: defaultdict(int))
    for r in shown:
        daily[r["day"]][r["step"]] += r["n"]
    charts = []
    for s, label in (("visit", "Visits"), ("preview_shown", "Previews"), ("paid", "Sales")):
        vals = [daily[d.isoformat()][s] for d in dates]
        hi = max(vals + [1])
        charts.append({"label": label, "max": max(vals), "total": sum(vals), "bars": [
            {"day": f"{d.day} {d:%b}", "n": v, "h": 100 * v / hi} for d, v in zip(dates, vals)]})

    def line(label, rs):
        x = steps(rs)
        return {"label": label, "visit": x["visit"], "preview": x["preview_shown"], "unlock": x["unlock"], "paid": x["paid"],
                "preview_rate": rate(x["preview_shown"], x["visit"]), "paid_rate": rate(x["paid"], x["preview_shown"])}

    by_source = defaultdict(list)
    for r in shown:
        by_source[r["source"] or "Direct or unknown"].append(r)
    sources = sorted((line(k, v) for k, v in by_source.items()), key=lambda x: (-x["visit"], x["label"]))
    return {
        "funnel": funnel, "worst": worst, "charts": charts, "visits": t["visit"],
        "tiles": [("Visits", t["visit"], ""), ("Previews", t["preview_shown"], ""), ("Sales", t["paid"], ""),
                  ("Previews that become sales", rate(t["paid"], t["preview_shown"]), "%")],
        "read_no_buy": max(t["preview_shown"] - t["paid"], 0),
        "scroll": [{"label": l, "n": t[s], "pct": min(rate(t[s], t["visit"]) or 0, 100)} for s, l in (QUIZ_CHOICES if kind == "reading" else SCROLL)],
        "scroll_title": "What quiz visitors chose and read" if kind == "reading" else "How far down the page they read",
        "scroll_sub": "Share of quiz visits. People who went back and changed their mind count for each choice."
                      if kind == "reading" else "Share of visits that spent at least a second on each section.",
        "trouble": [(l, t[s]) for s, l in TROUBLE],
        "pages": [line(v, [r for r in rows if r["kind"] == k]) for k, v in KINDS.items()],
        "devices": [line(l, [r for r in shown if r["device"] == d]) for d, l in (("phone", "Phone"), ("computer", "Computer or tablet"))],
        "sources": sources[:12],
        "first_day": f"{dates[0].day} {dates[0]:%b}", "last_day": f"{today.day} {today:%b}",
    }


def _kit_get(path, params):
    r = requests.get(f"https://api.kit.com/v4{path}", params=params, timeout=12,
                     headers={"X-Kit-Api-Key": os.environ.get("KIT_API_KEY", ""), "Accept": "application/json"})
    r.raise_for_status()
    return r.json()


def _kit_tag_count(tag_id, since):
    """How many people got this tag on or after `since` (any status, so later unsubscribes still count)."""
    params = {"status": "all", "tagged_after": since.isoformat(), "per_page": 1000, "slim": "true"}
    first = _kit_get(f"/tags/{tag_id}/subscribers", {**params, "per_page": 1, "include_total_count": "true"})
    total = first.get("total_count", (first.get("pagination") or {}).get("total_count"))
    if isinstance(total, int):
        return total
    # No total in the answer: count page by page instead
    n, after = 0, None
    for _ in range(20):
        page = _kit_get(f"/tags/{tag_id}/subscribers", {**params, **({"after": after} if after else {})})
        n += len(page.get("subscribers", []))
        pg = page.get("pagination") or {}
        if not pg.get("has_next_page"):
            return n
        after = pg.get("end_cursor")
    return n


def kit_report(days, today):
    """Newsletter sign-ups per report page from Kit: new in the period, and on the list now. Counts only.
    Cached for 10 minutes. Returns None when Kit can't be asked."""
    if not os.environ.get("KIT_API_KEY"):
        return None
    hit = _kit_cache.get(days)
    if hit and (datetime.now() - hit[0]).total_seconds() < 600:
        return hit[1]
    try:
        tags = {t["name"]: t for t in _kit_get("/tags", {"per_page": 1000, "include": "subscriber_count"}).get("tags", [])}
        since = today - timedelta(days=days - 1)
        out = {}
        for kind, name in KIT_TAGS.items():
            t = tags.get(name)
            out[kind] = {"new": _kit_tag_count(t["id"], since), "now": t.get("subscriber_count")} if t else {"new": 0, "now": 0}
        _kit_cache[days] = (datetime.now(), out)
        return out
    except Exception as e:
        print(f"[funnel] Kit counts failed: {type(e).__name__}: {str(e)[:200]}")
        return None


def add_kit(report, kit, kind):
    """Put the Kit numbers next to the visitor numbers."""
    report["kit"] = kit
    if not kit:
        return
    for row, k in zip(report["pages"], KINDS):
        if k in kit:
            row["kit_new"], row["kit_now"] = kit[k]["new"], kit[k]["now"]
    picked = [kit[k] for k in kit if kind in ("all", k)]
    report["kit_new"] = sum(x["new"] for x in picked)
    report["kit_now"] = sum(x["now"] or 0 for x in picked)


@bp.route("/admin/funnel", methods=["GET", "POST"])
def dashboard():
    if not _key():
        return "Not found", 404
    if request.method == "POST":
        if hmac.compare_digest(request.form.get("key", "").strip().encode(), _key().encode()):
            resp = redirect("/admin/funnel")
            resp.set_cookie(COOKIE, _owner_token(), max_age=180 * 86400, httponly=True, samesite="Lax",
                            secure=request.host.split(":")[0] not in ("localhost", "127.0.0.1"))
            return resp
        return render_template("funnel.html", login=True, wrong=True), 403
    if not _is_owner():
        return render_template("funnel.html", login=True, wrong=False)
    days = request.args.get("days", "30")
    days = int(days) if days in ("7", "30", "90") else 30
    kind = request.args.get("page", "all")
    kind = kind if kind in KINDS else "all"
    ctx = {"days": days, "kind": kind, "kinds": KINDS}
    try:
        rows = _rpc("funnel_report", {"p_days": days}) or []
        today = datetime.now(ZoneInfo("Europe/Madrid")).date()
        ctx["r"] = build_report(rows, days, kind, today)
        add_kit(ctx["r"], kit_report(days, today), kind)
    except Exception as e:
        print(f"[funnel] report failed: {type(e).__name__}: {e}")
        ctx["failed"] = True
    resp = make_response(render_template("funnel.html", login=False, **ctx))
    resp.headers["Cache-Control"] = "no-store"
    return resp
