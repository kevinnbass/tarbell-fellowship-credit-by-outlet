#!/usr/bin/env python3
"""Build the card: record/ -> record/card_rows.tsv -> figure.html -> figure.png.

Run from anywhere:  python3 -I build/build.py
Needs Google Chrome (headless) and Pillow. All paths are relative to the entry folder.
"""
import base64, csv, html, json, os, shutil, subprocess, sys, tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC = ROOT / "record"
BUILD = ROOT / "build"
CSS_W = 1000          # CSS pixels; rendered at scale 3 -> 3000 px wide
SCALE = 3

PAPER, INK, RED, PINK = "#f6f3ec", "#1c1d1b", "#c8102e", "#f6dede"
GREY = "#6b6a64"
RULE = "#d9d4c7"


def load_words():
    return json.loads((REC / "words.json").read_text())


def source_table(words):
    return REC / words["source_table"]


def as_int(v):
    try:
        return int(str(v).replace(",", "").strip())
    except ValueError:
        return None


def pct_text(on, read):
    p = (Decimal(on) * 100 / Decimal(read)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return f"{p}%"


def select_rows(words):
    """Rows the card draws, sorted from the highest share to the lowest."""
    rows = list(csv.DictReader(open(source_table(words), newline=""), delimiter="\t"))
    no_bar = set(words["no_bar"])
    keep, noread, notplaced = [], [], []
    for r in rows:
        name = r["outlet"].strip()
        if name in no_bar or name in words.get("held", {}):
            noread.append(r)
            continue
        if "placement" in r and not r["placement"].strip().lower().startswith("yes"):
            if (as_int(r["read"]) or 0) >= words["min_stories"]:
                notplaced.append(f"{name} ({r['on_page']} of {r['read']})")
            continue
        read, on = as_int(r["read"]), as_int(r["on_page"])
        if read is None or on is None or read < words["min_stories"]:
            continue
        oc = as_int(r.get("one_click", "0")) or 0
        keep.append(dict(outlet=words.get("display_names", {}).get(name, name),
                         table_outlet=name, read=read, on_page=on, one_click=oc,
                         share=on / read, pct=pct_text(on, read),
                         label=f"{on} of {read}",
                         table_bar_label=r.get("bar_label", "").strip()))
    keep.sort(key=lambda d: (-d["share"], -d["read"], d["outlet"]))
    nr = [words["no_bar"][n] for n in words["no_bar"]]
    return keep, nr, notplaced


def and_list(xs):
    return ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else "".join(xs)


def write_rows(rows):
    p = REC / "card_rows.tsv"
    with open(p, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["order", "outlet", "table_outlet", "read", "on_page", "one_click", "share", "pct", "label"])
        for i, r in enumerate(rows, 1):
            w.writerow([i, r["outlet"], r["table_outlet"], r["read"], r["on_page"], r["one_click"],
                        f"{r['share']:.6f}", r["pct"], r["label"]])
    return p


def font_faces():
    out = []
    for wt, name in [(400, "Regular"), (600, "SemiBold"), (700, "Bold"), (800, "ExtraBold")]:
        b = base64.b64encode((BUILD / "fonts" / f"Inter-{name}.otf").read_bytes()).decode()
        out.append(f'@font-face{{font-family:"Card Inter";font-weight:{wt};'
                   f'src:url(data:font/otf;base64,{b}) format("opentype");}}')
    return "\n".join(out)


def e(s):
    return html.escape(s, quote=True)


def make_html(words, rows, noread, notplaced, variant="A"):
    key = words["red_outlet"]
    red = next(r for r in rows if r["table_outlet"] == key)
    total = sum(r["read"] for r in rows)
    body = []
    for i, r in enumerate(rows):
        cls = ["row"]
        if r["table_outlet"] == key:
            cls.append("key")
        elif r["share"] < 0.10:
            cls.append("low")
        if r["table_outlet"] == words.get("pair_outlet"):
            cls.append("pair")
        bar = f'<div class="bar" data-el="bar" data-row="{i}" style="width:{r["share"]*100:.4f}%"></div>'
        ext = ""
        extlab = ""
        if r["one_click"]:
            ext = (f'<div class="ext" data-el="ext" data-row="{i}" style="left:{r["share"]*100:.4f}%;'
                   f'width:{r["one_click"]/r["read"]*100:.4f}%"></div>')
            extlab = (f'<div class="extlab" data-el="extlab" data-row="{i}">'
                      f'{e(words["one_click_label"].format(n=r["one_click"]))}</div>')
        note = words.get("row_notes", {}).get(r["table_outlet"])
        notelab = f'<div class="extlab" data-el="rownote" data-row="{i}">{e(note)}</div>' if note else ""
        body.append(
            f'<div class="{" ".join(cls)}" data-el="row" data-row="{i}" data-outlet="{e(r["table_outlet"])}">'
            f'<div class="name" data-el="name" data-row="{i}">{e(r["outlet"])}</div>'
            f'<div class="track" data-el="track" data-row="{i}">{bar}{ext}</div>'
            f'<div class="pct" data-el="pct" data-row="{i}">{e(r["pct"])}</div>'
            f'<div class="cnt" data-el="count" data-row="{i}">{e(r["label"])}</div>'
            f'{extlab}{notelab}</div>')
    nr_text = and_list(noread)
    foot = [words["foot_scope"],
            words["foot_counted"],
            words["foot_noread"].format(noread=nr_text),
            words["foot_notplaced"].format(notplaced=and_list(notplaced)),
            ] + [words["held"][k] for k in words.get("held", {})] + [
            words["foot_n"].format(stories=f"{total:,}", outlets=len(rows))]
    foot_html = "".join(f'<p data-el="foot" data-row="{i}">{e(t)}</p>' for i, t in enumerate(foot))
    css = f"""
{font_faces()}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:{PAPER}}}
body{{width:{CSS_W}px;font-family:"Card Inter",sans-serif;color:{INK};-webkit-font-smoothing:antialiased}}
.card{{padding:40px 44px 36px}}
.kick{{color:{RED};font-weight:700;font-size:24px;letter-spacing:.02em;text-transform:uppercase}}
.head{{display:grid;grid-template-columns:1fr 230px;gap:28px;margin-top:20px;align-items:stretch}}
h1{{font-weight:800;font-size:46px;line-height:1.08;text-wrap:balance;letter-spacing:-.015em}}
.box{{background:{PINK};display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:16px}}
.box .big{{color:{RED};font-weight:800;font-size:132px;line-height:.95;letter-spacing:-.03em}}
.box .of{{font-weight:700;font-size:30px;margin-top:6px}}
.box .lab{{font-weight:600;font-size:24px;line-height:1.2;margin-top:6px}}
.sub{{font-weight:600;font-size:30px;line-height:1.22;margin-top:24px}}
.cols{{display:grid;grid-template-columns:310px 1fr 84px 180px;gap:0 14px;border-top:3px solid {INK};margin-top:22px;padding-top:10px;color:{GREY};font-weight:600;font-size:24px}}
.cols div:nth-child(3),.cols div:nth-child(4){{text-align:right}}
.row{{display:grid;grid-template-columns:310px 1fr 84px 180px;gap:0 14px;align-items:center;min-height:62px;border-bottom:1.5px solid {RULE};padding:6px 0}}
.name{{font-weight:700;font-size:28px;line-height:1.1}}
.track{{position:relative;height:26px;background:linear-gradient({RULE},{RULE}) left center/100% 2px no-repeat}}
.bar{{position:absolute;left:0;top:0;height:26px;background:{INK}}}
.ext{{position:absolute;top:0;height:26px;background:#ebe6da;border:2.5px dashed {INK}}}
.pct{{font-weight:800;font-size:30px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.cnt{{font-weight:600;font-size:28px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.extlab{{grid-column:2 / 5;font-weight:600;font-size:24px;line-height:1.2;margin-top:4px}}
.row.pair .name{{font-size:32px;font-weight:800}}
.row.low .name,.row.low .pct,.row.low .cnt{{color:{GREY};font-weight:600}}
.row.low .extlab{{color:{GREY}}}
.caution{{background:{PINK};font-weight:600;font-size:27px;line-height:1.28;padding:14px 16px;margin-top:14px}}
.row.key{{background:{PINK}}}
.row.key .name{{color:{RED};font-weight:800;font-size:32px;padding-left:8px}}
.row.key .pct{{color:{RED}}}
.row.key .cnt{{color:{RED};font-weight:800;font-size:36px;padding-right:8px}}
.axis{{display:grid;grid-template-columns:310px 1fr 84px 180px;gap:0 14px;border-top:3px solid {INK};padding-top:6px;color:{GREY};font-size:24px;font-weight:600}}
.axis .ticks{{position:relative;height:28px}}
.axis .ticks span{{position:absolute;top:0;transform:translateX(-50%)}}
.axis .ticks span:first-child{{transform:none}}
.axis .ticks span:last-child{{transform:translateX(-100%)}}
.foot{{margin-top:18px;color:{GREY};font-size:24px;line-height:1.28;font-weight:400}}
.foot p+p{{margin-top:6px}}
.foot p:first-child{{color:{INK};font-weight:600;font-size:26px}}
"""
    js = """
document.fonts.ready.then(()=>{
  const out=[];
  document.querySelectorAll('[data-el]').forEach(n=>{const b=n.getBoundingClientRect();
    out.push({el:n.dataset.el,row:n.dataset.row===undefined?null:+n.dataset.row,
      outlet:n.dataset.outlet||null,text:n.innerText,x:b.x,y:b.y,w:b.width,h:b.height,
      color:getComputedStyle(n).color,bg:getComputedStyle(n).backgroundColor,
      font:getComputedStyle(n).fontFamily,size:parseFloat(getComputedStyle(n).fontSize)});});
  const fontsOK=document.fonts.check('700 28px "Card Inter"');
  const m=document.createElement('script');m.type='application/json';m.id='measure';
  m.textContent=JSON.stringify({height:Math.ceil(document.querySelector('.card').getBoundingClientRect().height),
    fontsOK:fontsOK,elements:out});
  document.body.appendChild(m);
});
"""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{e(words['title'])}</title><style>{css}</style></head><body><div class="card">
<div class="kick" data-el="kicker">{e(words['kicker'])}</div>
<div class="head"><h1 data-el="title">{e(words['headline'] if variant == "A" else words['title'])}</h1>
<div class="box" data-el="box"><div class="big" data-el="box_num">{red['on_page']}</div>
<div class="of" data-el="box_of">of {red['read']}</div><div class="lab" data-el="box_label">{e(words['box_label'])}</div></div></div>
{f'<div class="sub" data-el="sub">{e(words["title"])}</div>' if variant == "A" else ''}
<div class="cols"><div>{e(words['col_outlet'])}</div><div>{e(words['col_bar'])}</div><div></div><div>{e(words['col_count'])}</div></div>
{''.join(body)}
<div class="axis"><div></div><div class="ticks" data-el="axis"><span>0%</span><span style="left:50%">50%</span><span style="left:100%">100%</span></div><div></div><div></div></div>
<div class="caution" data-el="caution">{e(words['red_caution'])}</div>
<div class="foot">{foot_html}</div>
</div><script>{js}</script></body></html>"""


def chrome(args, profile):
    exe = shutil.which("google-chrome") or shutil.which("chromium")
    cmd = [exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
           "--disable-crash-reporter", "--disable-breakpad",
           f"--user-data-dir={profile}", "--virtual-time-budget=8000"] + args
    env = dict(os.environ, HOME=str(profile))
    return subprocess.run(cmd, capture_output=True, text=True, timeout=180, env=env)


def render(html_path, png_path, profile):
    r = chrome(["--dump-dom", html_path.as_uri()], profile)
    if r.returncode != 0:
        sys.exit(f"chrome dump-dom failed: {r.stderr[-500:]}")
    import re
    m = re.search(r'<script type="application/json" id="measure">(.*?)</script>', r.stdout, re.S)
    if not m:
        sys.exit("no measurement from the page")
    meas = json.loads(html.unescape(m.group(1)))
    h = meas["height"]
    r = chrome([f"--window-size={CSS_W},{h}", f"--force-device-scale-factor={SCALE}",
                f"--screenshot={png_path}", html_path.as_uri()], profile)
    if r.returncode != 0 or not png_path.exists():
        sys.exit(f"chrome screenshot failed: {r.stderr[-500:]}")
    return meas


VARIANTS = {"A": ("figure.html", "figure.png", "measure.json"),
            "B": ("figure_owner_title.html", "figure_owner_title.png", "measure_owner_title.json")}


def main():
    words = load_words()
    rows, noread, notplaced = select_rows(words)
    write_rows(rows)
    profile = os.environ.get("CARD_CHROME_PROFILE") or tempfile.mkdtemp(prefix="card_chrome_")
    from PIL import Image
    for v, (h, p, m) in VARIANTS.items():
        out_html = ROOT / h
        out_html.write_text(make_html(words, rows, noread, notplaced, v))
        meas = render(out_html, ROOT / p, profile)
        meas["variant"] = v
        (BUILD / m).write_text(json.dumps(meas, indent=1))
        im = Image.open(ROOT / p)
        print(f"built {p} {im.size[0]}x{im.size[1]}, {len(rows)} rows, fonts loaded: {meas['fontsOK']}")


if __name__ == "__main__":
    main()
