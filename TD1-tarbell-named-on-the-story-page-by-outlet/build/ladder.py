#!/usr/bin/env python3
"""Test ladder for the card. One command:  python3 -I build/ladder.py [--texts DIR]

Levels, bottom up; each has planted-fault controls that must FAIL:
  L0 static    files present, owner table hash, no machine paths, straight quotes
  L1 record    card_rows.tsv equals the owner's table: counts, order, exclusions
  L2 read-back every text and mark measured in the rendered page against the record
  L3 pixels    bar lengths and colours measured in figure.png itself
  L4 texts     the post text says nothing the card lacks (when --texts is given)
Exit 0 only if every level passes and every control fails.
"""
import copy, csv, hashlib, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC, BUILD = ROOT / "record", ROOT / "build"
sys.dont_write_bytecode = True
sys.path.insert(0, str(BUILD))
import build  # noqa: E402

TOL_CSS = 0.75     # css px tolerance for a bar end
TOL_PX = 4         # image px tolerance for a bar end (3000 wide)
MIN_CSS_FONT = 9 * 1000 / 390   # 9 px at 390 wide


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------- L0 ----------
BANNED = [r"/" + "home/", r"/" + "mnt/", r"\bclaude\b", r"\bcodex\b", r"\bopus\b", r"\bsession\b", r"\bgrok\b"]


def l0(texts):
    errs = []
    w = build.load_words()
    src = build.source_table(w)
    if not src.exists():
        errs.append(f"missing owner table {src.name}")
    else:
        lines = (REC / "SOURCE.sha256").read_text().splitlines() if (REC / "SOURCE.sha256").exists() else []
        rec = {ln.split()[1]: ln.split()[0] for ln in lines if ln.strip()}
        for f in (src.name, "owner_README.md"):
            if rec.get(f) != sha(REC / f):
                errs.append(f"{f}: hash differs from record/SOURCE.sha256")
    for name, t in texts.items():
        for pat in BANNED:
            if re.search(pat, t, re.I):
                errs.append(f"{name}: banned word or path {pat}")
        if re.search("[\u2018\u2019\u201c\u201d]", t):
            errs.append(f"{name}: curly quote")
    return errs


# Wording the owner struck, and the file the owner asked to leave out. Built from parts, so that this
# file itself does not hold the struck words.
STRUCK = [" ".join(["TIME: none of 358 stories by Tarbell fellows", "names Tarbell on the story", "page"]),
          " ".join(["naming Tarbell", "on the story", "page"]),
          " ".join(["its count is", "being corrected"])]
LEFT_OUT = "provisional_reply" + "_rows.tsv"


def flat(t):
    return re.sub(r"\s+", " ", html.unescape(t))


def held_count():
    """The held outlet's bare count, as the owner's table prints it."""
    w = build.load_words()
    t = {r["outlet"].strip(): r for r in csv.DictReader(open(build.source_table(w)), delimiter="\t")}
    return {k: t[k]["bar_label"].strip() for k in w["held"]}


def l0_owner(all_texts, names):
    """The owner's corrections: struck words nowhere, the held count only inside the owner's line, the file gone."""
    errs = []
    w = build.load_words()
    for name, t in all_texts.items():
        f = flat(t)
        for s in STRUCK:
            if s.lower() in f.lower():
                errs.append(f"{name}: struck wording: {s}")
        if Path(name).name.startswith("owner_"):
            continue  # the owner's own files, copied unchanged, print their rows
        for k, label in held_count().items():
            if label in f.replace(flat(w["held"][k]), ""):
                errs.append(f"{name}: {k} count {label} outside the owner's line")
    if any(Path(n).name == LEFT_OUT for n in names):
        errs.append(f"{LEFT_OUT} is in the entry")
    return errs


def all_entry_texts():
    """Every text file of the entry, code and owner files included."""
    out = {}
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and p.suffix in (".md", ".tsv", ".txt", ".json", ".html", ".py", ".sha256"):
            out[str(p.relative_to(ROOT))] = re.sub(r"base64,[A-Za-z0-9+/=]+", "", p.read_text(errors="replace"))
    return out


def entry_names():
    return [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file()]


def entry_texts():
    out = {}
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and p.suffix in (".md", ".tsv", ".txt", ".json", ".html") and p.name not in ("measure.json",):
            if p.parent.name == "fonts" or p.name.startswith("owner_") or p == build.source_table(build.load_words()):
                continue  # the owner's own files are copied unchanged
            t = p.read_text(errors="replace")
            if p.suffix == ".html":
                t = re.sub(r"base64,[A-Za-z0-9+/=]+", "", t)
            out[str(p.relative_to(ROOT))] = t
    return out


# ---------- L1 ----------
def read_card_rows():
    return list(csv.DictReader(open(REC / "card_rows.tsv"), delimiter="\t"))


def l1(card_rows):
    errs = []
    w = build.load_words()
    table = {r["outlet"].strip(): r for r in csv.DictReader(open(build.source_table(w)), delimiter="\t")}
    shares = []
    for r in card_rows:
        t = table.get(r["table_outlet"])
        if t is None:
            errs.append(f"{r['outlet']}: not in the owner's table"); continue
        if r["table_outlet"] in w.get("held", {}):
            errs.append(f"{r['outlet']}: an outlet the owner holds is drawn")
            continue
        if r["table_outlet"] in w["no_bar"]:
            errs.append(f"{r['outlet']}: an outlet the owner says could not be read is drawn")
            continue
        if build.as_int(t["on_page"]) is None or build.as_int(t["read"]) is None:
            errs.append(f"{r['outlet']}: the table gives no readable count"); continue
        on, read = int(r["on_page"]), int(r["read"])
        if on != int(t["on_page"]) or read != int(t["read"]):
            errs.append(f"{r['outlet']}: {on} of {read} is not the table's {t['on_page']} of {t['read']}")
        if int(r["one_click"]) != int(t.get("one_click") or 0):
            errs.append(f"{r['outlet']}: one_click differs from the table")
        if r["label"] != f"{t['on_page']} of {t['read']}":
            errs.append(f"{r['outlet']}: label {r['label']!r} is not the table's count")
        if t.get("bar_label") and r["label"] != t["bar_label"].strip():
            errs.append(f"{r['outlet']}: label differs from the table's bar_label {t['bar_label']!r}")
        if abs(float(r["share"]) - int(t["on_page"]) / int(t["read"])) > 1e-6:
            errs.append(f"{r['outlet']}: share is not on_page / read")
        if r["pct"] != build.pct_text(int(t["on_page"]), int(t["read"])):
            errs.append(f"{r['outlet']}: percentage text wrong")
        if read < w["min_stories"]:
            errs.append(f"{r['outlet']}: fewer stories than the minimum for a bar")
        shares.append(float(r["share"]))
    if shares != sorted(shares, reverse=True):
        errs.append("rows are not sorted from the highest share to the lowest")
    drawn = {r["table_outlet"] for r in card_rows}
    for name, t in table.items():
        ok = (name not in w["no_bar"] and name not in w.get("held", {}) and build.as_int(t["read"]) is not None and build.as_int(t["on_page"]) is not None
              and int(t["read"]) >= w["min_stories"]
              and ("placement" not in t or t["placement"].strip().lower().startswith("yes")))
        if ok and name not in drawn:
            errs.append(f"{name}: qualifies for a bar but is not drawn")
    return errs


# ---------- L2 ----------
def l2(meas, card_rows):
    errs = []
    w = build.load_words()
    els = meas["elements"]
    if not meas.get("fontsOK"):
        errs.append("Inter did not load")
    by = lambda el: {e["row"]: e for e in els if e["el"] == el}
    rows, names, bars, tracks, exts = by("row"), by("name"), by("bar"), by("track"), by("ext")
    counts, pcts = by("count"), by("pct")
    if len(rows) != len(card_rows):
        errs.append(f"{len(rows)} rows drawn, {len(card_rows)} in the record")
    ys = [rows[i]["y"] for i in sorted(rows)]
    order = [rows[i]["outlet"] for i in sorted(rows, key=lambda i: rows[i]["y"])]
    if order != [r["table_outlet"] for r in card_rows]:
        errs.append("drawn order is not the record's order")
    for i, r in enumerate(card_rows):
        if i not in rows:
            continue
        if rows[i]["outlet"] in w["no_bar"] or rows[i]["outlet"] in w.get("held", {}):
            errs.append(f"{rows[i]['outlet']}: unreadable outlet drawn")
        if names[i]["text"].strip() != r["outlet"]:
            errs.append(f"row {i}: name {names[i]['text']!r} != {r['outlet']!r}")
        if counts[i]["text"].strip() != r["label"]:
            errs.append(f"row {i}: count {counts[i]['text']!r} != {r['label']!r}")
        if pcts[i]["text"].strip() != r["pct"]:
            errs.append(f"row {i}: pct {pcts[i]['text']!r} != {r['pct']!r}")
        tw = tracks[i]["w"]
        want = float(r["share"]) * tw
        if abs(bars[i]["w"] - want) > TOL_CSS:
            errs.append(f"{r['outlet']}: bar {bars[i]['w']:.2f} px, share needs {want:.2f}")
        oc = int(r["one_click"])
        if oc:
            if i not in exts:
                errs.append(f"{r['outlet']}: one-click extension missing")
            else:
                x = exts[i]
                if abs((x["x"] - tracks[i]["x"]) - bars[i]["w"]) > TOL_CSS:
                    errs.append(f"{r['outlet']}: extension does not start at the bar's end")
                if abs(x["w"] - oc / int(r["read"]) * tw) > TOL_CSS:
                    errs.append(f"{r['outlet']}: extension length is not one_click / read")
        elif i in exts:
            errs.append(f"{r['outlet']}: extension drawn without one-click stories")
    rows_b, noread_b, notplaced_b = build.select_rows(w)
    want_foot = [w["foot_scope"], w["foot_counted"], w["foot_noread"].format(noread=build.and_list(noread_b)),
                 w["foot_notplaced"].format(notplaced=build.and_list(notplaced_b))] + [w["held"][k] for k in w.get("held", {})] + [
                 w["foot_n"].format(stories=f"{sum(int(r['read']) for r in card_rows):,}", outlets=len(card_rows))]
    got_foot = [e["text"].replace("\n", " ").strip() for e in sorted((e for e in els if e["el"] == "foot"), key=lambda e: e["row"])]
    if got_foot != want_foot:
        errs.append("foot text differs from the record (counts of the outlets without a bar, or the total)")
    one = lambda el: [flat(e["text"]).strip() for e in els if e["el"] == el]
    if one("caution") != [w["red_caution"]]:
        errs.append("TIME's caution line is missing or not the owner's words")
    if one("box_label") != [w["box_label"]]:
        errs.append("box label differs from words.json")
    notes = {e["row"]: flat(e["text"]).strip() for e in els if e["el"] == "rownote"}
    if notes != {i: w["row_notes"][r["table_outlet"]] for i, r in enumerate(card_rows) if r["table_outlet"] in w["row_notes"]}:
        errs.append("a line under a bar (Platformer) is missing, misplaced or not the owner's words")
    labs = {e["row"]: flat(e["text"]).strip() for e in els if e["el"] == "extlab"}
    if labs != {i: w["one_click_label"].format(n=r["one_click"]) for i, r in enumerate(card_rows) if r["one_click"] != "0"}:
        errs.append("The Verge's line under its bar differs from the record")
    tr = next((r for r in card_rows if r["table_outlet"] == w["red_outlet"]), None)
    if tr and (one("box_num"), one("box_of")) != ([tr["on_page"]], [f"of {tr['read']}"]):
        errs.append("box number differs from the record")
    variant = meas.get("variant", "A")
    titles = [e for e in els if e["el"] == "title"]
    subs = [e["text"].replace("\n", " ").strip() for e in els if e["el"] == "sub"]
    want_title = w["headline"] if variant == "A" else w["title"]
    if not titles or titles[0]["text"].replace("\n", " ").strip() != want_title:
        errs.append(f"version {variant}: title text differs from words.json")
    if subs != ([w["title"]] if variant == "A" else []):
        errs.append(f"version {variant}: the owner's title line is wrong or missing")
    key = [i for i, r in enumerate(card_rows) if r["table_outlet"] == w["red_outlet"]]
    if key:
        k = key[0]
        if counts[k]["color"] != "rgb(200, 16, 46)":
            errs.append("TIME count is not red")
        if rows[k]["bg"] != "rgb(246, 222, 222)":
            errs.append("TIME row is not pale pink")
        if bars[k]["w"] > TOL_CSS and int(card_rows[k]["on_page"]) == 0:
            errs.append("TIME bar is not empty")
    for e in els:
        if e["text"] and e["text"].strip() and e["el"] not in ("row", "track", "box") and e["size"] < MIN_CSS_FONT:
            errs.append(f"{e['el']} text {e['size']}px is under 9 px at 390 wide")
    return errs


# ---------- L3 ----------
def ink_run(img, y, x0, x1):
    """Length of the dark run starting at x0 along row y."""
    px = img.load()
    n = 0
    for x in range(x0, x1):
        r, g, b = px[x, y][:3]
        if r < 60 and g < 60 and b < 60:
            n += 1
        else:
            break
    return n


def l3(png_path, meas, card_rows):
    from PIL import Image
    errs = []
    img = Image.open(png_path).convert("RGB")
    S = build.SCALE
    if img.size[0] != 3000:
        errs.append(f"width {img.size[0]} != 3000")
    if abs(img.size[1] - meas["height"] * S) > S:
        errs.append("image height differs from the page")
    tracks = {e["row"]: e for e in meas["elements"] if e["el"] == "track"}
    counts = {e["row"]: e for e in meas["elements"] if e["el"] == "count"}
    for i, r in enumerate(card_rows):
        t = tracks[i]
        y = round((t["y"] + t["h"] / 2) * S)
        x0, x1 = round(t["x"] * S), round((t["x"] + t["w"]) * S)
        run = ink_run(img, y, x0, x1 + 1)
        want = float(r["share"]) * t["w"] * S
        if abs(run - want) > TOL_PX:
            errs.append(f"{r['outlet']}: painted bar {run} px, share needs {want:.1f}")
        if r["table_outlet"] == build.load_words()["red_outlet"]:
            c = counts[i]
            box = img.crop((round(c["x"] * S), round(c["y"] * S), round((c["x"] + c["w"]) * S), round((c["y"] + c["h"]) * S)))
            bx = box.load()
            red = sum(1 for xx in range(box.size[0]) for yy in range(box.size[1])
                      if bx[xx, yy][0] > 170 and bx[xx, yy][1] < 60 and bx[xx, yy][2] < 80)
            if red < 500:
                errs.append("TIME count is not painted red")
    return errs


# ---------- L4 ----------
def l4(texts_dir, meas, fname="claim.txt", opener_key="headline"):
    errs = []
    w = build.load_words()
    card_text = " ".join(e["text"] for e in meas["elements"] if e["text"])
    card_nums = set(re.findall(r"\d[\d,]*", card_text))
    claim = (texts_dir / fname).read_text().strip()
    if len(claim) > 280:
        errs.append(f"claim.txt is {len(claim)} characters")
    if not claim.startswith(w[opener_key]):
        errs.append(f"{fname} does not open with the card's title")
    if "where a reader sees it" in claim and "story page" not in claim:
        errs.append(f"{fname}: 'where a reader sees it' alone in the opening")
    for n in re.findall(r"\d[\d,]*", claim):
        if n.rstrip(",") not in card_nums:
            errs.append(f"claim.txt number {n} is not on the card")
    if re.search(r"\btoday\b|\bnow\b|\bthis week\b", claim, re.I) and not (texts_dir / "claim_dated.txt").exists():
        errs.append("claim.txt uses a dated word and has no claim_dated.txt")
    if re.search("[\u2018\u2019\u201c\u201d]", claim):
        errs.append("claim.txt has a curly quote")
    return errs


# ---------- controls ----------
def controls(card_rows, meas, png, texts_dir):
    """Each planted fault must make its level fail. Returns list of (name, failed?)."""
    out = []
    w = build.load_words()
    # L0: a machine path in an entry text
    out.append(("L0 machine path planted", bool(l0({"README.md": "see /" + "home/someone/x"}))))
    out.append(("L0 curly quote planted", bool(l0({"README.md": "\u201cquoted\u201d"}))))
    # the owner's corrections, round 2
    ok_t, ok_n = all_entry_texts(), entry_names()
    out.append(("L0 struck headline planted", bool(l0_owner(dict(ok_t, **{"README.md": ok_t["README.md"] + "\n" + STRUCK[0] + "."}), ok_n))))
    for hk0, lab0 in held_count().items():
        out.append((f"L0 bare {hk0} count planted", bool(l0_owner(dict(ok_t, **{"LIMITS.md": ok_t["LIMITS.md"] + f"\n{hk0}: {lab0}."}), ok_n))))
    out.append(("L0 left-out provisional file planted", bool(l0_owner(ok_t, ok_n + ["record/" + LEFT_OUT]))))
    # L1 faults
    def mut1(f):
        rows = copy.deepcopy(card_rows); f(rows); return bool(l1(rows))
    v = next(i for i, r in enumerate(card_rows) if r["one_click"] != "0")
    out.append(("L1 count not the table's", mut1(lambda rs: rs[0].update(on_page=str(int(rs[0]["on_page"]) - 1), label=f"{int(rs[0]['on_page'])-1} of {rs[0]['read']}"))))
    out.append(("L1 rows out of order", mut1(lambda rs: rs.insert(0, rs.pop(-1)))))
    out.append(("L1 pop-up counted into Verge share", mut1(lambda rs: rs[v].update(
        on_page=str(int(rs[v]["on_page"]) + int(rs[v]["one_click"])),
        share=str((int(rs[v]["on_page"]) + int(rs[v]["one_click"])) / int(rs[v]["read"]))))))
    nb = next(iter(w["no_bar"]))
    out.append(("L1 unreadable outlet drawn as zero bar", mut1(lambda rs: rs.append(dict(
        order="99", outlet=nb, table_outlet=nb, read="86", on_page="0", one_click="0", share="0.000000", pct="0%", label="0 of 86")))))
    out.append(("L1 qualifying row dropped", mut1(lambda rs: rs.pop(3))))
    hk = next(iter(w.get("held", {})), None)
    if hk:
        out.append(("L1 held outlet drawn", mut1(lambda rs: rs.append(dict(
            order="99", outlet=hk, table_outlet=hk, read="109", on_page="3", one_click="0", share="0.027523", pct="3%", label=held_count()[hk])))))
    # L2 faults
    def mut2(f):
        m = copy.deepcopy(meas); rows = copy.deepcopy(card_rows); f(m, rows); return bool(l2(m, rows))
    def el(m, kind, row):
        return next(e for e in m["elements"] if e["el"] == kind and e["row"] == row)
    out.append(("L2 bar length not its share", mut2(lambda m, rs: el(m, "bar", 3).update(w=el(m, "bar", 3)["w"] * 0.9))))
    out.append(("L2 pop-up drawn into Verge bar", mut2(lambda m, rs: el(m, "bar", v).update(
        w=(int(rs[v]["on_page"]) + int(rs[v]["one_click"])) / int(rs[v]["read"]) * el(m, "track", v)["w"]))))
    out.append(("L2 count text not the table's", mut2(lambda m, rs: el(m, "count", 0).update(text="31 of 32"))))
    def swap(m, rs):
        a, b = el(m, "row", 0), el(m, "row", 5); a["y"], b["y"] = b["y"], a["y"]
    out.append(("L2 rows out of order on the page", mut2(swap)))
    def add_nb(m, rs):
        m["elements"].append(dict(el="row", row=len(rs), outlet=nb, text="", x=0, y=99999, w=0, h=0, color="", bg="", font="", size=28))
    out.append(("L2 unreadable outlet drawn", mut2(add_nb)))
    def add_held(m, rs):
        h = next(iter(w["held"]))
        m["elements"].append(dict(el="row", row=len(rs), outlet=h, text="", x=0, y=99999, w=0, h=0, color="", bg="", font="", size=28))
        for k, t in (("name", h), ("count", held_count()[h]), ("pct", "3%")):
            m["elements"].append(dict(el=k, row=len(rs), outlet=None, text=t, x=0, y=99999, w=0, h=0, color="", bg="", font="", size=28))
        tk = dict(el(m, "track", 0)); tk["row"] = len(rs); b = dict(tk, el="bar", w=tk["w"] * 3 / 109)
        m["elements"] += [tk, b]
        rs.append(dict(order="14", outlet=h, table_outlet=h, read="109", on_page="3", one_click="0", share=str(3 / 109), pct="3%", label=held_count()[h]))
    out.append(("L2 NBC News bar drawn", mut2(add_held)))
    out.append(("L2 TIME caution line missing", mut2(lambda m, rs: m.update(elements=[e for e in m["elements"] if e["el"] != "caution"]))))
    out.append(("L2 Platformer line missing", mut2(lambda m, rs: m.update(elements=[e for e in m["elements"] if e["el"] != "rownote"]))))
    out.append(("L2 round 1 box label", mut2(lambda m, rs: el(m, "box_label", None).update(text="TIME stories " + STRUCK[1]))))
    out.append(("L2 foot count not the table's", mut2(lambda m, rs: el(m, "foot", 3).update(text=el(m, "foot", 3)["text"].replace("26 of 28", "25 of 28")))))
    out.append(("L2 version A shows the owner's title as headline", mut2(lambda m, rs: el(m, "title", None).update(text=w["title"]))))
    out.append(("L2 tiny text", mut2(lambda m, rs: m["elements"].append(dict(el="foot", row=9, outlet=None, text="x", x=0, y=0, w=1, h=1, color="", bg="", font="", size=14)))))
    # L3: paint over half of the first bar
    from PIL import Image, ImageDraw
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="card_ladder_")) / "control.png"
    img = Image.open(png).convert("RGB"); d = ImageDraw.Draw(img)
    t = el(meas, "track", 0); S = build.SCALE
    d.rectangle([round((t["x"] + t["w"] / 2) * S), round(t["y"] * S), round((t["x"] + t["w"]) * S), round((t["y"] + t["h"]) * S)], fill=(246, 243, 236))
    img.save(tmp)
    out.append(("L3 painted bar shortened", bool(l3(tmp, meas, card_rows))))
    if texts_dir:
        import shutil, tempfile
        td = Path(tempfile.mkdtemp(prefix="card_ladder_"))
        (td / "claim.txt").write_text(w["headline"] + " TIME ran 999 stories.")
        out.append(("L4 number not on the card", bool(l4(td, meas))))
        (td / "claim.txt").write_text("Something else first. " + w["headline"])
        out.append(("L4 claim does not open with the title", bool(l4(td, meas))))
        (td / "claim.txt").write_text("TIME: none of 358 stories names Tarbell where a reader sees it.")
        out.append(("L4 'where a reader sees it' alone", bool(l4(td, meas))))
    return out


def main():
    texts_dir = None
    if "--texts" in sys.argv:
        texts_dir = Path(sys.argv[sys.argv.index("--texts") + 1])
    meas = json.loads((BUILD / "measure.json").read_text())
    measb = json.loads((BUILD / "measure_owner_title.json").read_text())
    rows = read_card_rows()
    png, pngb = ROOT / "figure.png", ROOT / "figure_owner_title.png"
    for f in ("figure.png", "figure.html", "figure_owner_title.png", "figure_owner_title.html"):
        print(f"{f} sha256 {sha(ROOT / f)}")
    levels = [("L0 static", lambda: l0(entry_texts())),
              ("L0 owner's corrections", lambda: l0_owner(all_entry_texts(), entry_names())), ("L1 record", lambda: l1(rows)),
              ("L2 read-back, version A", lambda: l2(meas, rows)), ("L3 pixels, version A", lambda: l3(png, meas, rows)),
              ("L2 read-back, version B", lambda: l2(measb, rows)), ("L3 pixels, version B", lambda: l3(pngb, measb, rows))]
    if texts_dir:
        levels.append(("L4 texts, claim.txt", lambda: l4(texts_dir, meas)))
        levels.append(("L4 texts, claim_owner_title.txt", lambda: l4(texts_dir, measb, "claim_owner_title.txt", "title")))
    bad = 0
    for name, f in levels:
        errs = f()
        print(f"{name}: {'PASS' if not errs else 'FAIL'}")
        for e in errs:
            print(f"   {e}")
        bad += bool(errs)
    for name, failed in controls(rows, meas, png, texts_dir):
        print(f"control {name}: {'fails as it must' if failed else 'DID NOT FAIL'}")
        bad += not failed
    print("LADDER: PASS" if not bad else f"LADDER: FAIL ({bad})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
