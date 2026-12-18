#!/usr/bin/env python3
"""Write elements.tsv (every text and mark on the card, bound to record/) and MANIFEST.tsv / MANIFEST.sha256.
Run after build.py:  python3 -I build/tables.py"""
import csv, hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC, BUILD = ROOT / "record", ROOT / "build"
W = json.loads((REC / "words.json").read_text())
SRC = W["source_table"]


def main():
  out = []
  for variant, mfile in (("A figure.png", "measure.json"), ("B figure_owner_title.png", "measure_owner_title.json")):
    meas = json.loads((BUILD / mfile).read_text())
    rows = list(csv.DictReader(open(REC / "card_rows.tsv"), delimiter="\t"))
    words_key = {"kicker": "kicker", "title": "title", "sub": "sub", "box_label": "box_label",
                 "caution": "red_caution"}
    foot_keys = ["foot_scope", "foot_counted", "foot_noread", "foot_notplaced"] + [f"held:{k}" for k in W.get("held", {})] + ["foot_n"]
    for e in meas["elements"]:
        el, i = e["el"], e["row"]
        if el in ("row", "track", "box", "axis"):
            continue
        text = (e["text"] or "").replace("\n", " ").strip()
        if el == "title" and variant.startswith("A"):
            bound = "record/words.json:headline (the owner's reader's words; numbers: owner table, TIME read/on_page, The Verge on_page/read)"
        elif el == "sub":
            bound = "record/words.json:title (the owner README's title)"
        elif el in words_key:
            bound = f"record/words.json:{words_key[el]}"
        elif el == "rownote":
            bound = f"record/words.json:row_notes ({rows[i]['table_outlet']}); record/{SRC}: outlet={rows[i]['table_outlet']}, where"
        elif el == "foot":
            bound = f"record/words.json:{foot_keys[i]}" + ("; record/card_rows.tsv (sum of read, count of rows)" if i == len(foot_keys) - 1 else "")
        elif el in ("box_num", "box_of"):
            bound = f"record/{SRC}: outlet=TIME, on_page / read"
        else:
            r = rows[i]
            col = {"name": "outlet", "count": "on_page, read (bar_label)", "pct": "on_page / read, rounded",
                   "bar": "length = on_page / read of the track", "ext": "starts at the bar's end; length = one_click / read",
                   "extlab": "one_click; words.json:one_click_label"}[el]
            bound = f"record/{SRC}: outlet={r['table_outlet']}, {col}"
            if el in ("bar", "ext"):
                text = f"[mark {e['w']:.2f} of {next(t for t in meas['elements'] if t['el']=='track' and t['row']==i)['w']:.2f} css px]"
        out.append([variant, el, "" if i is None else i, text, bound])
    with open(ROOT / "elements.tsv", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["version", "element", "row", "text_or_mark", "bound_to"])
        w.writerows(out)
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and not p.name.startswith("MANIFEST") and p.name != "_control.png")
    with open(ROOT / "MANIFEST.tsv", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["path", "bytes", "sha256"])
        for p in files:
            w.writerow([p.relative_to(ROOT), p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()])
    with open(ROOT / "MANIFEST.sha256", "w") as f:
        for p in files:
            f.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n")
    print(f"elements.tsv {len(out)} rows; MANIFEST {len(files)} files")


if __name__ == "__main__":
    main()
