#!/usr/bin/env python3
"""Rebuild index.html and version.json from comps.json."""

from __future__ import annotations

import json
from datetime import date, datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGE_URL = "https://kk544nmsbt-sudo.github.io/competitions/"
DATA_PATH = ROOT / "comps.json"
HTML_PATH = ROOT / "index.html"
VERSION_PATH = ROOT / "version.json"


def next_version() -> str:
    today = date.today().isoformat()
    existing = ""
    if VERSION_PATH.exists():
        try:
            existing = str(json.loads(VERSION_PATH.read_text(encoding="utf-8")).get("version") or "")
        except (json.JSONDecodeError, OSError):
            existing = ""
    if existing.startswith(today + "-"):
        try:
            n = int(existing.rsplit("-", 1)[-1]) + 1
        except ValueError:
            n = 1
        return f"{today}-{n}"
    return f"{today}-1"


def parse_iso(value: str | None) -> date | None:
    text = (value or "").strip()
    if not text:
        return None
    return datetime.strptime(text, "%Y-%m-%d").date()


def display_date(value: str | None) -> str:
    d = parse_iso(value)
    if not d:
        return "Not given"
    return f"{d.day} {d.strftime('%B')} {d.year}"


def sort_key(comp: dict) -> tuple:
    outcome = (comp.get("outcome") or "").strip()
    closes = parse_iso(comp.get("closes"))
    entered = parse_iso(comp.get("entered")) or date.max
    name = (comp.get("competition") or "").lower()
    if outcome == "Won":
        # Wins after still-open comps; soonest close first among wins.
        return (1, closes or date.max, entered, name)
    # Open / pending first, soonest closing date first; no date last.
    return (0, closes or date.max, entered, name)


def badge_class(outcome: str) -> str:
    if outcome == "Won":
        return "badge won"
    if outcome == "Pending":
        return "badge"
    return "badge unknown"


def render_item(comp: dict) -> str:
    name = escape(comp["competition"])
    prize = escape(comp["prize"])
    entered = escape(display_date(comp.get("entered")))
    closes = escape(display_date(comp.get("closes")))
    outcome = escape(comp.get("outcome") or "Pending")
    link = escape(comp.get("link") or "", quote=True)
    unconfirmed = bool(comp.get("unconfirmed"))
    marker = ""
    if unconfirmed:
        marker = '\n          <p class="marker">Entry not confirmed</p>'
    link_html = ""
    if comp.get("link"):
        link_html = (
            f'\n        <p class="comp-link"><a href="{link}" target="_blank" rel="noopener">'
            f"Open the competition page</a></p>"
        )
    return f"""      <article class="item">
        <div class="item-top">
          <h3>{name}</h3>
          <p class="prize">{prize}</p>{marker}
        </div>
        <ul class="facts">
          <li><span class="lbl">Entered</span><span class="val">{entered}</span></li>
          <li><span class="lbl">Closes</span><span class="val">{closes}</span></li>
          <li><span class="lbl">Outcome</span><span class="val"><span class="{badge_class(comp.get('outcome') or 'Pending')}">{outcome}</span></span></li>
        </ul>{link_html}
      </article>"""


def section(title: str, slug: str, comps: list[dict]) -> str:
    if not comps:
        return ""
    items = "\n\n".join(render_item(c) for c in comps)
    return f"""    <section class="panel" id="{escape(slug)}">
      <div class="panel-head">
        <h2>{escape(title)}</h2>
        <span class="count">{len(comps)}</span>
      </div>

{items}
    </section>
"""


def build_html(data: dict, version: str) -> str:
    comps = sorted(data.get("comps") or [], key=sort_key)
    open_comps = [c for c in comps if (c.get("outcome") or "") != "Won"]
    won_comps = [c for c in comps if (c.get("outcome") or "") == "Won"]
    open_n = len(open_comps)
    won_n = len(won_comps)
    entered_total = int(data.get("entered_total") or (open_n + won_n))
    updated = data.get("updated") or display_date(date.today().isoformat())

    open_section = section("Still open", "open", open_comps)
    won_section = section("Won", "won", won_comps)
    if not open_comps and not won_comps:
        open_section = """    <section class="panel">
      <p class="note">Nothing to show just now.</p>
    </section>
"""

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
  <meta http-equiv="Pragma" content="no-cache">
  <meta http-equiv="Expires" content="0">
  <meta name="description" content="Prize draws still open, plus any wins.">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-title" content="Competitions">
  <meta name="theme-color" content="#143528">
  <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <title>Competitions</title>
  <style>
    :root {{
      --ink: #1a241c;
      --muted: #5c665e;
      --bg: #f6efe4;
      --card: #fffaf3;
      --line: #e4d6c3;
      --green: #143528;
      --green-mid: #1f4d38;
      --green-deep: #0c2419;
      --gold: #c9a227;
      --gold-soft: #f6e7b8;
      --cream: #fff6d8;
      --warn: #9b1d1d;
      --ok: #0f6b57;
      --ok-bg: #e5f4ef;
      --won: #7a5a10;
      --won-bg: #f6e7b8;
      --shadow: 0 1px 3px rgba(20, 53, 40, 0.08);
      --radius: 16px;
      --serif: Georgia, "Palatino Linotype", Palatino, "Times New Roman", serif;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; }}
    body {{
      font-family: "Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif;
      background:
        radial-gradient(900px 320px at 50% -80px, rgba(201, 162, 39, 0.18) 0%, transparent 70%),
        var(--bg);
      color: var(--ink);
      line-height: 1.55;
      font-size: 1.05rem;
      min-height: 100vh;
      overflow-x: hidden;
    }}
    .page {{ max-width: 44rem; margin: 0 auto; padding: 1.15rem 0.95rem 2.4rem; }}
    h1, h2, h3 {{ font-family: var(--serif); line-height: 1.15; }}
    p, li, a {{ overflow-wrap: anywhere; }}
    p {{ margin: 0 0 0.7rem; }}
    p:last-child {{ margin-bottom: 0; }}

    header.hero {{
      position: relative;
      overflow: hidden;
      background: linear-gradient(165deg, var(--green-deep) 0%, var(--green) 55%, var(--green-mid) 100%);
      color: #fffaf3;
      padding: 1.4rem 1.15rem 1.25rem;
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      margin-bottom: 1.1rem;
      border-bottom: 6px solid var(--gold);
    }}
    header.hero::after {{
      content: "";
      position: absolute;
      right: -1.15rem;
      top: -1.15rem;
      width: 6.2rem;
      height: 6.2rem;
      border-radius: 50%;
      background: radial-gradient(circle at 35% 35%, #ffe8a3, var(--gold) 58%, #a67c12);
      box-shadow: 0 0 0 10px rgba(201, 162, 39, 0.18);
    }}
    header.hero h1,
    header.hero p,
    header.hero .stats {{
      position: relative;
      z-index: 1;
    }}
    header.hero h1 {{
      font-size: clamp(1.8rem, 8vw, 2.5rem);
      font-weight: 700;
      letter-spacing: 0.01em;
      margin: 0 0 0.45rem;
      padding-right: 4.2rem;
    }}
    header.hero .lede {{
      margin: 0;
      color: var(--gold-soft);
      font-size: 1.02rem;
      padding-right: 4.2rem;
      max-width: 34rem;
    }}
    .stats {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      margin: 0.9rem 0 0;
      padding: 0;
      list-style: none;
    }}
    .stats li {{
      background: rgba(255, 250, 243, 0.14);
      border: 1px solid rgba(255, 250, 243, 0.28);
      border-radius: 999px;
      padding: 0.18rem 0.75rem;
      font-size: 0.92rem;
      font-weight: 650;
    }}
    .stats li.total {{
      background: var(--gold);
      color: #2a1a00;
      border-color: var(--gold);
    }}

    section.panel {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 1.05rem 1.05rem 1.1rem;
      margin-bottom: 0.9rem;
    }}
    .panel-head {{ display: flex; align-items: baseline; gap: 0.6rem; margin: 0 0 0.85rem; }}
    .panel-head h2 {{ margin: 0; font-size: 1.4rem; color: var(--green-deep); }}
    .count {{
      margin-left: auto;
      background: var(--green);
      color: #fff;
      font-weight: 700;
      border-radius: 999px;
      padding: 0.05rem 0.65rem;
      font-size: 0.9rem;
      white-space: nowrap;
    }}
    .note {{ color: var(--muted); font-size: 0.98rem; margin: 0 0 0.85rem; }}

    article.item {{
      border-top: 1px solid var(--line);
      padding: 1rem 0 0.15rem;
    }}
    article.item:first-of-type {{ border-top: 0; padding-top: 0.1rem; }}
    .item-top {{ margin: 0 0 0.35rem; }}
    article.item h3 {{ font-size: 1.18rem; margin: 0 0 0.15rem; }}
    .prize {{ color: var(--muted); margin: 0 0 0.35rem; }}
    .marker {{
      margin: 0 0 0.5rem;
      font-size: 0.88rem;
      font-weight: 650;
      color: #5c4a2e;
    }}
    .facts {{ list-style: none; margin: 0 0 0.7rem; padding: 0; }}
    .facts li {{
      display: grid;
      grid-template-columns: 6.2rem minmax(0, 1fr);
      gap: 0.35rem 0.6rem;
      padding: 0.38rem 0;
      border-top: 1px solid var(--line);
      font-size: 0.95rem;
    }}
    .facts li:first-child {{ border-top: 0; }}
    .facts .lbl {{ color: var(--muted); }}
    .facts .val {{ font-weight: 650; }}
    .badge {{
      display: inline-block;
      border-radius: 999px;
      padding: 0.12rem 0.58rem;
      font-size: 0.82rem;
      font-weight: 700;
      background: var(--ok-bg);
      color: var(--ok);
      white-space: nowrap;
    }}
    .badge.won {{ background: var(--won-bg); color: var(--won); }}
    .badge.unknown {{ background: #efe4d4; color: #5c4a2e; }}
    .comp-link {{ margin: 0 0 0.35rem; }}
    .comp-link a {{
      color: var(--green-mid);
      font-weight: 700;
      text-decoration: none;
    }}
    .comp-link a:hover, .comp-link a:focus-visible {{ text-decoration: underline; }}

    footer {{ text-align: center; color: var(--muted); font-size: 0.95rem; padding: 0.5rem 0.5rem 0; }}
    footer p {{ margin: 0.35rem 0; }}
    .small-print {{ font-size: 0.82rem; }}
    .share-bar {{ margin: 0.8rem auto 0; }}
    .share-actions {{ display: flex; flex-wrap: wrap; gap: 0.5rem; justify-content: center; margin-top: 0.6rem; }}
    .share-btn, .open-browser {{
      font: inherit; font-weight: 700; font-size: 0.95rem;
      border-radius: 999px; padding: 0.5rem 1.1rem;
      border: 2px solid var(--green); text-decoration: none; cursor: pointer;
    }}
    .share-btn {{ background: var(--green); color: #fffaf3; }}
    .open-browser {{ background: transparent; color: var(--green-deep); }}
    .share-url {{ margin: 0.5rem 0 0; font-size: 0.78rem; word-break: break-all; }}
    .share-status {{ min-height: 1.2em; margin: 0.2rem 0 0; font-weight: 700; color: var(--ok); }}
    #open, #won {{ scroll-margin-top: 0.8rem; }}
  </style>
</head>
<body>
  <div class="page">
    <header class="hero">
      <h1>Competitions</h1>
      <p class="lede">Prize draws still open, plus any wins. Last updated {escape(updated)}.</p>
      <ul class="stats">
        <li>{open_n} open</li>
        <li>{won_n} won</li>
        <li class="total">{entered_total} entered so far</li>
      </ul>
    </header>

{open_section}{won_section}
    <footer>
      <p>Last updated {escape(updated)}</p>
      <div class="share-bar">
        <div class="share-actions">
          <button type="button" class="share-btn" data-share>Share this page</button>
          <a class="open-browser" href="{PAGE_URL}" target="_blank" rel="noopener">Open in browser</a>
        </div>
        <p class="share-url">{PAGE_URL}</p>
        <p class="share-status" data-share-status aria-live="polite"></p>
      </div>
      <p class="small-print">This page lists prize draws that are still open, and any wins. Closed draws with no win are not shown. It does not include personal details.</p>
    </footer>
  </div>

  <script>
  var SITE_VERSION = "{escape(version)}";
  var PAGE_URL = "{PAGE_URL}";
  (function () {{
    function checkSiteVersion() {{
      if (window.__vb) return;
      window.__vb = true;
      fetch("version.json?t=" + Date.now(), {{ cache: "no-store" }})
        .then(function (r) {{ return r.ok ? r.json() : Promise.reject(); }})
        .then(function (d) {{
          var v = d && d.version ? String(d.version) : "";
          if (!v || v === SITE_VERSION) return;
          var key = "site-reload-" + v;
          try {{ if (sessionStorage.getItem(key)) return; }} catch (e) {{}}
          var p = new URLSearchParams(location.search);
          if (p.get("v") === v) return;
          try {{ sessionStorage.setItem(key, "1"); }} catch (e) {{}}
          p.set("v", v);
          location.replace(location.pathname + "?" + p.toString() + location.hash);
        }})
        .catch(function () {{}})
        .then(function () {{ window.__vb = false; }});
    }}
    checkSiteVersion();
    document.addEventListener("visibilitychange", function () {{
      if (document.visibilityState === "visible") checkSiteVersion();
    }});
    window.addEventListener("pageshow", checkSiteVersion);

    function showCopied(el) {{
      if (!el) return;
      el.textContent = "Link copied";
      setTimeout(function () {{ el.textContent = ""; }}, 2000);
    }}
    function copyPageUrl(status) {{
      var ok = function () {{ showCopied(status); }};
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(PAGE_URL).then(ok).catch(function () {{
          try {{
            var t = document.createElement("textarea");
            t.value = PAGE_URL;
            t.setAttribute("readonly", "");
            t.style.position = "fixed";
            t.style.left = "-9999px";
            document.body.appendChild(t);
            t.select();
            document.execCommand("copy");
            document.body.removeChild(t);
            ok();
          }} catch (e) {{}}
        }});
      }} else {{
        try {{
          var t = document.createElement("textarea");
          t.value = PAGE_URL;
          t.setAttribute("readonly", "");
          t.style.position = "fixed";
          t.style.left = "-9999px";
          document.body.appendChild(t);
          t.select();
          document.execCommand("copy");
          document.body.removeChild(t);
          ok();
        }} catch (e) {{}}
      }}
    }}
    document.querySelectorAll("[data-share]").forEach(function (btn) {{
      btn.addEventListener("click", function () {{
        var bar = btn.closest(".share-bar");
        var status = bar && bar.querySelector("[data-share-status]");
        if (navigator.share) {{
          navigator.share({{ title: document.title, url: PAGE_URL }}).catch(function (err) {{
            if (err && err.name === "AbortError") return;
            copyPageUrl(status);
          }});
        }} else {{
          copyPageUrl(status);
        }}
      }});
    }});
  }})();
  </script>
</body>
</html>
"""


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    version = next_version()
    HTML_PATH.write_text(build_html(data, version), encoding="utf-8")
    VERSION_PATH.write_text(json.dumps({"version": version}, indent=2) + "\n", encoding="utf-8")
    comps = data.get("comps") or []
    open_n = sum(1 for c in comps if (c.get("outcome") or "") != "Won")
    won_n = sum(1 for c in comps if (c.get("outcome") or "") == "Won")
    print(f"Wrote {HTML_PATH.name} and {VERSION_PATH.name} as {version}")
    print(f"Open {open_n}, won {won_n}, entered so far {data.get('entered_total')}")


if __name__ == "__main__":
    main()
