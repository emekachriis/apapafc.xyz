"""Make a full-time graphic (1080x1350 PNG) for a played fixture.

Usage, from the repo root:
    python3 tools/full_time_graphic.py 2026-12-20 full-time.png

Reads the fixture with that date from _data/fixtures.yml: opponent, home, venue,
score (Kings first), crest, goals and opp_goals. Needs Python with PyYAML and
Node with Playwright (both are on Claude's cloud machines).
"""
import html, json, subprocess, sys, tempfile
from datetime import date
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent

def team_block(name, crest, is_kings):
    if is_kings:
        return f'<div class="team"><img class="kc" src="{(ROOT/"images/crest-512.webp").as_uri()}"><p>Apapa Kings</p></div>'
    if crest:
        inner = f'<img src="{(ROOT/crest).as_uri()}">'
    else:
        initials = "".join(w[0] for w in name.split()[:2]).upper()
        inner = f'<span class="ini">{html.escape(initials)}</span>'
    return f'<div class="team"><div class="tile">{inner}</div><p>{html.escape(name)}</p></div>'

def goals_list(goals, cls):
    items = []
    for g in goals or []:
        g = str(g)
        # split "Name 21' (P)" into minute and name
        parts = g.split()
        mins = [p for p in parts if "'" in p]
        minute = mins[0] if mins else ""
        name = " ".join(p for p in parts if p != minute)
        items.append(f"<li><b>{html.escape(minute)}</b>{html.escape(name)}</li>")
    return f'<ul class="{cls}">{"".join(items)}</ul>'

def main(fixture_date, out):
    fx = [f for f in yaml.safe_load((ROOT/"_data/fixtures.yml").read_text())
          if str(f["date"]) == fixture_date]
    if not fx or not fx[0].get("score"):
        sys.exit(f"No played fixture dated {fixture_date} in _data/fixtures.yml")
    f = fx[0]
    gf, ga = (int(x) for x in str(f["score"]).split("-"))
    home = f.get("home", True)
    kings = team_block("Apapa Kings", None, True)
    opp = team_block(f["opponent"], f.get("crest"), False)
    kg = goals_list(f.get("goals"), "ours")
    og = goals_list(f.get("opp_goals"), "theirs")
    if not f.get("opp_goals") and ga == 0:
        og = '<p class="cs">Clean sheet</p>'
    left, right = (kings, opp) if home else (opp, kings)
    lnum, rnum = (gf, ga) if home else (ga, gf)
    lcls, rcls = ("k", "") if home else ("", "k")
    lg, rg = (kg, og) if home else (og, kg)
    d = f["date"] if isinstance(f["date"], date) else date.fromisoformat(str(f["date"]))
    when = d.strftime("%a %-d %b %Y")
    page = TEMPLATE.format(
        font_anton=(ROOT/"assets/fonts/anton-latin.woff2").as_uri(),
        font_archivo=(ROOT/"assets/fonts/archivo-latin.woff2").as_uri(),
        photo=(ROOT/"images/photos/match3.jpg").as_uri(),
        kind=html.escape(f.get("type", "Friendly")),
        left=left, right=right, lnum=lnum, rnum=rnum, lcls=lcls, rcls=rcls,
        lg=lg, rg=rg, when=when, venue=html.escape(f.get("venue", "")))
    with tempfile.TemporaryDirectory() as tmp:
        page_path = Path(tmp, "ft.html"); page_path.write_text(page)
        js = Path(tmp, "shot.js")
        js.write_text(
            "const { chromium } = require('playwright');(async()=>{const b=await chromium.launch();"
            "const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:1});"
            f"await p.goto({json.dumps(page_path.as_uri())});await p.waitForTimeout(800);"
            f"await p.screenshot({{path:{json.dumps(str(Path(out).resolve()))}}});await b.close();}})();")
        subprocess.run(["node", str(js)], check=True)
    print(f"Saved {out}")

TEMPLATE = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Anton;src:url({font_anton})}}
@font-face{{font-family:Archivo;src:url({font_archivo});font-weight:400 800;font-stretch:62% 125%}}
:root{{--o:#ff5a1a;--ink:#141210}}
*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;overflow:hidden;background:var(--ink);color:#fff;font-family:Archivo;position:relative}}
.photo{{position:absolute;left:0;right:0;bottom:0;height:620px;background:url({photo}) center 40%/cover;filter:grayscale(1) contrast(1.3);opacity:.55;-webkit-mask-image:linear-gradient(180deg,transparent 0%,#000 45%,#000 100%)}}
.grain{{position:absolute;inset:0;opacity:.18;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .9 -.35'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}}
.band{{position:absolute;left:-60px;right:-60px;top:378px;height:18px;background:var(--o);transform:rotate(-3deg)}}
.wrap{{position:relative;z-index:2;padding:64px 72px;height:100%;display:flex;flex-direction:column}}
.top{{display:flex;justify-content:space-between;align-items:center;font-stretch:75%;font-weight:800;letter-spacing:.22em;text-transform:uppercase;font-size:26px;color:#b3aa9c}}
.top b{{color:var(--ink);background:var(--o);padding:8px 16px 6px;letter-spacing:.16em;transform:rotate(-2deg);display:inline-block}}
h1{{font-family:Anton;font-weight:400;font-size:220px;line-height:.86;text-transform:uppercase;margin-top:36px}}
h1 span{{color:transparent;-webkit-text-stroke:4px var(--o)}}
.score{{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;margin-top:96px;text-align:center}}
.team .kc{{width:236px;height:236px;object-fit:contain;margin:-13px auto;display:block}}
.tile{{width:210px;height:210px;background:#fff;border-radius:26px;display:grid;place-items:center;margin:0 auto;padding:14px}}
.tile img{{width:100%;height:100%;object-fit:contain}}
.ini{{font-family:Anton;font-size:110px;color:var(--ink)}}
.team p{{font-family:Anton;font-size:44px;text-transform:uppercase;margin-top:18px;line-height:1}}
.nums{{font-family:Anton;font-size:250px;line-height:.8;display:flex;gap:26px;align-items:center;padding:0 10px}}
.nums .k{{color:var(--o)}} .nums i{{font-style:normal;font-size:120px;color:#6b655c}}
.scorers{{display:grid;grid-template-columns:1fr 1fr;gap:40px;margin-top:56px}}
.scorers ul{{list-style:none;padding:0;font-family:Anton;text-transform:uppercase;font-size:42px;line-height:1.3}}
.scorers ul + *, .scorers > :last-child{{text-align:right}}
.scorers b{{font-weight:400;color:var(--o);display:inline-block;min-width:130px}}
.scorers .theirs b{{color:#b3aa9c}}
.scorers > :last-child b{{min-width:0;margin-right:18px}}
.cs{{color:#b3aa9c;font-weight:700;font-size:30px;padding-top:12px}}
.foot{{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end}}
.meta{{font-stretch:75%;font-weight:800;letter-spacing:.16em;text-transform:uppercase;font-size:26px;color:#e8e0d3;line-height:1.5}}
.motto{{font-family:Anton;font-size:64px;line-height:.9;text-transform:uppercase;text-align:right}}
.motto span{{color:var(--o)}}
</style></head><body>
<div class="photo"></div><div class="grain"></div><div class="band"></div>
<div class="wrap">
  <div class="top"><span>Apapa Kings FC</span><b>{kind}</b></div>
  <h1>Full <span>time</span></h1>
  <div class="score">{left}<div class="nums"><span class="{lcls}">{lnum}</span><i>–</i><span class="{rcls}">{rnum}</span></div>{right}</div>
  <div class="scorers">{lg}{rg}</div>
  <div class="foot"><p class="meta">{when}<br>{venue}</p><p class="motto">Kings<br><span>never</span> settle</p></div>
</div></body></html>"""

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
