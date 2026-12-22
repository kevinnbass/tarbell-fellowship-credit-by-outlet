"""Cards that are one picture. "fields": two shares, each as one hundred little pages. "trapdoor": a walk of dated steps, a person on the last one taken, and the open step in the accent, over a cut from a page if there is one.
"switches": rows of one form, each a number, a measure, the names on it and a cut from its text.
"halves": two halves of one text, each a section, what it does in large words and marked cuts from its page. Or two papers, each with a label of its own from the table and at its own scale.
"pairs": two papers with their days, and row by row the words of the first over the words of the second.
"pages": a count as little pages, one a thing counted, over a second smaller count in the same pages, a cut and what it leaves out.
"pipe": stations on one pipe with a number at each, over a cut from the page where it ends.
Every count, date and word of a step comes from the tables."""
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

from art import STYLE, _DoesNotFit, _Text, _fonts
from claim import curl, need, rows
from claim_art import marked

SIZE, MARGIN = 3000, 130
SPAN = SIZE - 2 * MARGIN
PALE = "#d9d3c5"
BAR = {"accent": STYLE["accent"], "ink": STYLE["ink"]}
WORD = {"accent": "emphasis", "ink": "ink"}
WIDTHS = {5: (455, 520, 520, 560, 685)}


def spec(settings, tables, pictures):
    c, p = settings["card"], settings["picture"]
    need(bool(pictures) == ("cut" in c or p["kind"] in ("switches", "halves", "pairs")), "this card has no cut" if pictures else "the cut is missing")
    table = rows(tables[p["table"]])
    out = dict(kind=p["kind"], title=[curl(x) for x in c["title"]], under=curl(c.get("under", "")), foot=[curl(x) for x in c["foot"]])
    if p["kind"] == "fields":
        out["sides"] = []
        for s in p["sides"]:
            [r] = [r for r in table if all(r[k] == v for k, v in s["where"].items())]
            part, whole = int(r[p["part"]]), int(r[p["whole"]])
            need(0 < part < whole, "a share between nothing and everything")
            out["sides"].append(dict(name=curl(s["name"]), n=int((Decimal(100 * part) / whole).quantize(Decimal(1), ROUND_HALF_UP)), part=part, whole=whole, said=f"{part:,} of {whole:,} {p['things']}", tone=s["tone"]))
        need(len(out["sides"]) == 2, "two fields")
    elif p["kind"] == "trapdoor":
        out["steps"] = [dict(when=curl(r["said"]), number=r["number"], words=curl(f'"{r["words"]}"' if r["quoted"] == "yes" else r["words"]), who=curl(r["who"]), taken=r["taken"] == "yes") for r in table if r["on_the_card"] == "yes"]
        need([s["taken"] for s in out["steps"]] == [True] * (len(out["steps"]) - 1) + [False] and len(out["steps"]) in WIDTHS, "every step taken but the last one")
        days = [r["date"] for r in table if r["on_the_card"] == "yes"]
        need(days == sorted(days), "the steps stand by date")
    elif p["kind"] == "switches":
        people, out["rows"] = rows(tables[p["people"]]), []
        need([r["measure"] for r in p["rows"]] == [r["measure"] for r in table], "every measure of the table, in its order")
        for r, line in zip(p["rows"], table):
            names, cuts = [x["member"] for x in people if x["measure"] == r["measure"]], []
            need(len(names) == len(set(names)) == int(line[p["count"]]) > 0, "another number of names than the table says")
            for q in r["cuts"]:
                info = json.loads(pictures[q["cut"] + ".json"])
                need(q["says"] in re.sub(r"- \d+ ", "", info["words"]), "the cut does not say so")                # a word broken at the end of a numbered line
                cuts.append(dict(cut=q["cut"], page=info["page"], marks=info["marks"], pieces=info.get("rows", []), says=curl(q["says"])))
            name, kind = r["measure"].split(", ", 1)
            pages = [str(q["page"]) for q in cuts]
            out["rows"].append(dict(number=len(names), name=curl(name), kind=curl(f"{kind}, page{'s' * (len(pages) > 1)} {' and '.join(pages)}"), names=names, over=curl(line[p["over"]]), cuts=cuts))
    elif p["kind"] == "pairs":
        quoted = rows(tables[p["quoted"]])
        need([r["what"] for r in p["rows"]] == [r["what"] for r in table] == [r["what"] for r in quoted], "every row of the table, in its order")
        out.update(high=p["high"], days=[dict(day=curl(x["day"]), who=curl(x["who"])) for x in p["days"]], between=curl(p["between"]), rows=[])
        for r, line, q in zip(p["rows"], table, quoted):
            two = []
            for n, column in ((r["first"], p["first"]), (r["second"], p["second"])):
                if not n:
                    need(not q[column] and line["if_none"], "words in the table and no cut of them")
                    two.append(dict(cut="", says=curl(line["if_none"])))
                    continue
                info = json.loads(pictures[n + ".json"])
                need(info["marked_words"] in q[column], "the cut is not from the words of the table")
                two.append(dict(cut=n, marks=info["marks"], pieces=info.get("rows", []), says=curl(info["marked_words"])))
            out["rows"].append(dict(word=curl(line["large_word"]), two=two))
    elif p["kind"] == "pages":
        out.update(high=p["high"], row=p["row"], after=[curl(x) for x in p["after"]], groups=[])
        for g in p["groups"]:
            [r] = [r for r in table if all(r[k] == v for k, v in g["where"].items())]
            part, whole = int(r[p["part"]]), int(r[p["whole"]])
            need(0 < part < whole, "a share between nothing and everything")
            out["groups"].append(dict(part=part, whole=whole, name=curl(g.get("name", "")), said=[curl(x) for x in g.get("said", [])]))
        need(len(out["groups"]) == 2 and bool(out["groups"][0]["said"]) and bool(out["groups"][1]["name"]), "two counts, the second with its name")
        need(out["groups"][1]["whole"] <= p["row"], "the second count stands in one row")
        need("cut" in c, "this card shows what the page says")
    elif p["kind"] == "halves":
        out.update(high=p["high"], beside=p["beside"], halves=[], accent=curl(c.get("accent", "")), apart="label" in p)
        need([h["half"] for h in p["halves"]] == [r["half"] for r in table] and len(table) == 2, "both halves of the table, in their order")
        for h, line in zip(p["halves"], table):
            cuts = []
            for n in h["cuts"]:
                info = json.loads(pictures[n + ".json"])
                said = re.sub(r"(?<=[a-z])- (?=[a-z])", "", " ".join(info.get("row_words") or [info["words"]]))                       # the lines as they read, a broken word joined
                both = [k if k in said else said for k in line["words"].split(" [...] ") if k in said or said in k]          # the passage of the table that the cut shows, or the part of it
                need(len(both) == 1, "the cut is not from the words of the table")
                cuts.append(dict(cut=n, page=info.get("page"), marks=info["marks"], pieces=info.get("rows", []), says=curl(both[0])))
            pages = list(dict.fromkeys(str(q["page"]) for q in cuts))
            out["halves"].append(dict(size=h.get("size", 119), tone=h.get("tone", "ink"), section=curl(line[p["label"]]) if "label" in p else f"Section {line['section'].split('(')[0]}, page{'s' * (len(pages) > 1)} {' and '.join(pages)}", does=curl(line[p["over"]]), more=curl(line[p["more"]]), cuts=cuts))
    elif p["kind"] == "pipe":
        held, under = {r["number"]: r["value"] for r in table}, {r["number"]: r[p["words"]] for r in table}
        out["stations"] = []
        for s in p["stations"]:
            n = Decimal(held[s["number"]])
            text = f"${(n / 10**6).quantize(Decimal('.1'), ROUND_HALF_UP)} million" if s.get("show") == "$ million" else str(n) if s.get("show") == "year" else f"{n:,}"
            out["stations"].append(dict(number=text, name=curl(s["name"]), more=curl(under[s["number"]])))
            need(under[s["number"]], "a station without its words")
        need(4 <= len(out["stations"]) <= 5, "four or five stations")
        need("cut" in c, "the pipe ends in a cut")
    else:
        need(False, "unknown picture")
    if "cut" in c:
        info = json.loads(pictures["CUT.json"])
        need(c.get("reads", "") in info["words"], "the cut does not say so")
        out["cut"] = dict(caption=curl(c["cut"]), marks=info["marks"], rows=info.get("rows", []), reads=curl(c.get("reads", "")))
    return out


def alt(card):
    out = [" ".join(card["title"]) + (" " + card["under"] if card["under"] else "")]
    if card["kind"] == "fields":
        out += [f"{s['name']}: {s['n']} in 100, {s['said']}, drawn as one hundred little pages with {s['n']} in colour." for s in card["sides"]]
    elif card["kind"] == "switches":
        out += [f"{r['number']}: {r['name']}, {r['kind']}. {', '.join(r['names'])}. {r['over']} " + " ".join(f"“{q['says']}”" + "." * (not q["says"].endswith(".")) for q in r["cuts"]) for r in card["rows"]]
    elif card["kind"] == "pairs":
        a, b = card["days"]
        out += [f"{a['day']}, {a['who']}. {card['between']} later, {b['day']}, {b['who']}."] + [f"{r['word']}. {a['day']}: “{r['two'][0]['says']}”. {b['day']}: " + (f"“{r['two'][1]['says']}”." if r["two"][1]["cut"] else r["two"][1]["says"] + ".") for r in card["rows"]]
    elif card["kind"] == "pages":
        a, b = card["groups"]
        out += [f"{a['part']} of {a['whole']} {' '.join(a['said'])}, drawn as {a['whole']} little pages with {a['part']} in colour.", f"{b['name']}: {b['part']} of {b['whole']}, drawn the same way.", card["cut"]["caption"] + ": “" + card["cut"]["reads"] + "”", " ".join(card["after"])]
    elif card["kind"] == "halves":
        out += [f"{h['section']}: {h['does']}{', ' + h['more'] if h['more'] else ''}. " + " ".join((f"Page {q['page']}: " if not card["apart"] else "") + f"“{q['says']}”" for q in h["cuts"]) for h in card["halves"]] + ([card["accent"]] if card["accent"] else [])
    elif card["kind"] == "pipe":
        out += ["A pipe with " + str(len(card["stations"])) + " stations: " + ". ".join(f"{s['name']}: {s['number']}, {s['more']}" for s in card["stations"]) + ".", card["cut"]["caption"]]
    else:
        say = lambda s: ": ".join((s["when"], " ".join(x for x in (s["number"], s["words"]) if x))) + (f" ({s['who']})" if s["who"] else "")
        out += ["A walk of steps. " + ". ".join(say(s) for s in card["steps"][:-1]) + ". A person stands on the last of them.", "In front of the person a trapdoor hangs open. " + say(card["steps"][-1]) + "."]
        if "cut" in card:
            out += [card["cut"]["caption"] + ": “" + card["cut"]["reads"] + "”"]
    return "\n".join([*out, *card["foot"]]) + "\n"


def sheet(pen, x, y, w, color):
    """A little page with a folded corner and three lines of text."""
    h, c = w * 1.3, w * .28
    pen.polygon([(x, y), (x + w - c, y), (x + w, y + c), (x + w, y + h), (x, y + h)], fill=color)
    for i in range(3):
        top = y + h * (.42 + i * .17)
        pen.rectangle((x + w * .2, top, x + w * (.8 if i < 2 else .58), top + w * .055), fill=STYLE["paper"])


def person(pen, x, floor, h):
    r, w = h * .13, h * .17
    pen.ellipse((x - r, floor - h, x + r, floor - h + 2 * r), fill=STYLE["ink"])
    pen.rounded_rectangle((x - w, floor - h * .70, x + w, floor - h * .30), radius=w * .8, fill=STYLE["ink"])
    for s in (-1, 1):
        pen.rounded_rectangle((x + s * w * .52 - w * .42, floor - h * .42, x + s * w * .52 + w * .42, floor), radius=w * .3, fill=STYLE["ink"])
    return [round(x - w), round(floor - h), round(x + w), floor]


def cut_of(cut, data):
    """The marked cut, whole or in its pieces, all pieces at one scale: the page's pixels and the box of each on the card, counted from the first one's corner."""
    if not cut["rows"]:
        im = marked(data, cut["marks"], SPAN - 8, 500)
        return [(im, [0, 0, im.width + 7, im.height + 7])]
    whole, out, y, side, air, gap = marked(data, cut["marks"], *Image.open(BytesIO(data)).size), [], 0, 34, 20, 26
    k = min(1, (SPAN - 8 - 2 * side) / max(r[2] - r[0] for r in cut["rows"]))
    for r in cut["rows"]:
        piece = whole.crop(r)
        piece = piece.resize((round(piece.width * k), round(piece.height * k)), Image.Resampling.LANCZOS)
        im = Image.new("RGB", (piece.width + 2 * side, piece.height + 2 * air), whole.getpixel((0, 0)))           # the page's own paper
        im.paste(piece, (side, air))
        out.append((im, [0, y, im.width + 7, y + im.height + 7]))
        y += im.height + 8 + gap
    return out


def draw(card, fonts, pictures):
    font = _fonts(Path(fonts))
    sans, serif = lambda px, weight="regular": font("sans", px, STYLE[weight]), lambda px: font("serif", px, STYLE["display_weight"])
    HIGH = card.get("high", SIZE)
    image, lines, marks = Image.new("RGB", (SIZE, HIGH), STYLE["paper"]), [], []
    pen = ImageDraw.Draw(image)

    def put(words, face, left, top, color="ink", width=SPAN, limit=1):
        t = _Text(words, face, width, "text", limit)
        t.paint(pen, lines, left, top, color)
        return top + t.height

    y = 125
    for line in card["title"]:
        y = put(line, sans(140, "bold"), MARGIN, y) + 34
    if card["under"]:
        y = put(card["under"], sans(104), MARGIN, y + 14, "body")
    top = y
    y = HIGH - 115
    for line in reversed(card["foot"]):
        t = _Text(line, sans(72), SPAN, "foot")
        y -= t.height
        t.paint(pen, lines, MARGIN, y, "body")
        y -= 26
    low = y - 60
    for words in reversed(card.get("after", [])):                                              # what the cut leaves out: a label like the cut's own, and plain words
        t = _Text(words, sans(80, "bold") if words.endswith(":") else sans(92), SPAN, "after the cut")
        low -= t.height
        t.paint(pen, lines, MARGIN, low, "ink")
        low -= 26 if not words.endswith(":") else 60
    if "cut" in card:                                                                          # the page's own pixels, a thin line around them, the label over them
        pieces = cut_of(card["cut"], pictures["CUT.png"])
        y = low - pieces[-1][1][3] if card["foot"] or card.get("after") else HIGH - 116 - pieces[-1][1][3]
        for im, (l, a, r, b) in pieces:
            pen.rectangle((MARGIN + l, y + a, MARGIN + r, y + b), fill=STYLE["line"])
            image.paste(im, (MARGIN + l + 4, y + a + 4))
            marks.append(dict(name="the cut", box=[MARGIN + l, y + a, MARGIN + r, y + b]))
        cap = _Text(card["cut"]["caption"], sans(80, "bold"), SPAN, "caption", 2)
        cap.paint(pen, lines, MARGIN, y - 40 - cap.height, "ink")
        low = y - 40 - cap.height
    if card["kind"] == "fields":
        step, w, wide = 126, 82, 1260
        field = low - (9 * step + round(w * 1.3))
        for j, s in enumerate(card["sides"]):
            x = MARGIN + j * (SPAN - wide)
            said = _Text(s["said"], sans(86), wide, "count")
            said.paint(pen, lines, x, field - 56 - said.height, "body")
            big = _Text(str(s["n"]), serif(400), wide, "share", figures=True)
            base = field - 56 - said.height - 44 - big.height
            big.paint(pen, lines, x, base, WORD[s["tone"]])
            of = _Text("in 100", sans(124, "bold"), wide - big.width - 44, "of a hundred")
            of.paint(pen, lines, x + big.width + 44, base + big.first_baseline - of.first_baseline, WORD[s["tone"]])
            name = _Text(s["name"], sans(100, "bold"), wide, "name", 2)
            if base - 46 - name.height < top + 60:
                raise _DoesNotFit("the title and the names touch")
            name.paint(pen, lines, x, base - 46 - name.height, "ink")
            for k in range(100):
                sheet(pen, x + k % 10 * step, field + k // 10 * step, w, BAR[s["tone"]] if k < s["n"] else PALE)
            marks.append(dict(name=s["name"], box=[x, field, x + 9 * step + w, field + 9 * step + round(w * 1.3)], step=step, sheet=w, n=s["n"], tone=s["tone"]))
    elif card["kind"] == "switches":
        gutter, tall = 470, 124

        def row(r, y, paint):
            """One measure from y down. Gives back where it ends."""
            x = MARGIN + gutter
            name = _Text(r["name"], sans(116, "bold"), SPAN - gutter - 330, "a measure")
            kind = _Text(r["kind"], sans(60), SPAN - gutter - 330 - name.width - 40, "where it stands")
            names = _Text(", ".join(r["names"]), sans(74), SPAN - gutter, "names", 2)
            under = y + max(name.height, 140) + 14
            if paint:
                _Text(str(r["number"]), serif(470), gutter, "number", figures=True).paint(pen, lines, MARGIN, y, "emphasis")
                name.paint(pen, lines, x, y, "ink")
                kind.paint(pen, lines, x + name.width + 40, y + name.first_baseline - kind.first_baseline, "body")
                names.paint(pen, lines, x, under, "body")
                left, up = MARGIN + SPAN - 270, y + 4                                         # the switch, turned off
                pen.rounded_rectangle((left, up, left + 269, up + 135), radius=68, fill=STYLE["accent"])
                pen.ellipse((left + 14, up + 14, left + 121, up + 121), fill=STYLE["paper"])
                marks.append(dict(name="a switch", box=[left, up, left + 269, up + 135]))
            over = _Text(r["over"], sans(62, "medium"), SPAN - gutter, "words over the cut")
            if paint:
                over.paint(pen, lines, x, under + names.height + 30, "ink")
            a = under + names.height + 30 + over.height + 16
            for q in r["cuts"]:
                data = pictures[q["cut"] + ".png"]
                im = marked(data, q["marks"], *Image.open(BytesIO(data)).size)
                if q["pieces"]:                                                             # one box around the lines asked for: the page's own lines, without what stands beside them
                    im = im.crop((min(b[0] for b in q["pieces"]), min(b[1] for b in q["pieces"]), max(b[2] for b in q["pieces"]), max(b[3] for b in q["pieces"])))
                k = min((SPAN - gutter - 8 - 48) / im.width, tall / (q["marks"][0][3] - q["marks"][0][1]))
                w, h = round(im.width * k), round(im.height * k)
                if paint:
                    pen.rectangle((x, a, x + w + 55, a + h + 59), fill=STYLE["line"])
                    pen.rectangle((x + 4, a + 4, x + w + 51, a + h + 55), fill="white")
                    image.paste(im.resize((w, h), Image.Resampling.LANCZOS), (x + 28, a + 30))
                    marks.append(dict(name=q["cut"], box=[x, a, x + w + 55, a + h + 59]))
                a += h + 60 + 22
            return max(a - 22, y + 400)
        tops = top + 70
        high = [row(r, 0, False) for r in card["rows"]]
        gap = (low - tops - sum(high)) / len(high)
        if gap < 70:
            raise _DoesNotFit("the rows are too full")
        y = tops
        for i, (r, h) in enumerate(zip(card["rows"], high)):
            if i:
                pen.rectangle((MARGIN, round(y - gap / 2) - 2, MARGIN + SPAN - 1, round(y - gap / 2) + 1), fill=STYLE["line"])
            row(r, round(y), True)
            y += h + gap
    elif card["kind"] == "pairs":
        y, tones = top + 70, ("emphasis", "ink")
        blocks = [[_Text(d["day"], sans(104, "bold"), SPAN // 2, "a day"), _Text(d["who"], sans(70), SPAN // 2, "a paper")] for d in card["days"]]
        for i, (d, w) in enumerate(blocks):
            x = MARGIN if i == 0 else MARGIN + SPAN - max(d.width, w.width)
            d.paint(pen, lines, x, y, tones[i])
            w.paint(pen, lines, x, y + d.height + 26, "body")
        a, b, h = MARGIN + max(q.width for q in blocks[0]) + 70, MARGIN + SPAN - max(q.width for q in blocks[1]) - 70, y + 118
        word = _Text(card["between"], sans(78, "medium"), b - a, "the time between")
        if b - a < word.width + 120:
            raise _DoesNotFit("no room for the arrow")
        word.paint(pen, lines, (a + b - word.width) // 2, h - 30 - word.height, "ink")
        pen.rectangle((a, h - 5, b - 40, h + 5), fill=STYLE["ink"])
        pen.polygon([(b - 48, h - 34), (b, h), (b - 48, h + 34)], fill=STYLE["ink"])
        marks.extend([dict(name="the arrow", box=[a, h - 5, b - 49, h + 5]), dict(name="the arrow's head", box=[b - 48, h - 34, b, h + 34])])
        y += blocks[0][0].height + 26 + blocks[0][1].height
        side, tall, strip = 430, (122, 94), 178                                        # the web page's cut has more paper around its letters: both papers in letters of one size

        def row(r, y):
            _Text(r["word"], sans(112, "bold"), SPAN, "a row").paint(pen, lines, MARGIN, y, "ink")
            y += 112 + 44
            for i, q in enumerate(r["two"]):
                day = _Text(card["days"][i]["day"], sans(76, "bold"), side - 40, "a day beside its words")
                day.paint(pen, lines, MARGIN, y + (strip - day.height) // 2, tones[i])
                x = MARGIN + side
                if q["cut"]:
                    data = pictures[q["cut"] + ".png"]
                    im = marked(data, q["marks"], *Image.open(BytesIO(data)).size)
                    im = im.crop(tuple(q["pieces"][0])) if q["pieces"] else im
                    k = tall[i] / im.height
                    im = im.resize((round(im.width * k), tall[i]), Image.Resampling.LANCZOS)
                    if x + im.width + 64 > MARGIN + SPAN:
                        raise _DoesNotFit("a cut is too long")
                    pen.rectangle((x, y, x + im.width + 63, y + strip - 1), fill=STYLE["line"])
                    pen.rectangle((x + 4, y + 4, x + im.width + 59, y + strip - 5), fill="white")
                    image.paste(im, (x + 32, y + (strip - tall[i]) // 2))
                    marks.append(dict(name=q["cut"], box=[x, y, x + im.width + 63, y + strip - 1]))
                else:
                    none = _Text(q["says"], sans(76), SPAN - side, "nothing there")
                    none.paint(pen, lines, x + 32, y + (strip - none.height) // 2, "muted")
                y += strip + 22
            return y - 22
        high = 112 + 44 + 2 * strip + 22
        gap = (low - y - 3 * high) / 3
        if gap < 90:
            raise _DoesNotFit("the rows are too full")
        for r in card["rows"]:
            pen.rectangle((MARGIN, round(y + gap / 2) - 2, MARGIN + SPAN - 1, round(y + gap / 2) + 1), fill=STYLE["line"])
            y = row(r, round(y + gap))
    elif card["kind"] == "pages":
        a, b = card["groups"]
        step = (SPAN + 48) / card["row"]
        w = round(step - 48)
        down, many = round(w * 1.3) + 48, -(-a["whole"] // card["row"])

        def field(g, x, y):
            for k in range(g["whole"]):
                sheet(pen, x + round(k % card["row"] * step), y + k // card["row"] * down, w, STYLE["accent"] if k < g["part"] else PALE)
            marks.append(dict(name=g["name"] or "the count", box=[x, y, x + round((min(card["row"], g["whole"]) - 1) * step) + w, y + (-(-g["whole"] // card["row"]) - 1) * down + round(w * 1.3)], step=step, down=down, row=card["row"], sheet=w, part=g["part"], whole=g["whole"]))
        big = _Text(f"{a['part']} of {a['whole']}", serif(500), SPAN, "the count", figures=True)
        said = _Text(" ".join(a["said"]), sans(132, "bold"), SPAN, "what they are")
        small = _Text(f"{b['part']} of {b['whole']}", serif(200), SPAN, "the second count", figures=True)
        name = _Text(b["name"], sans(92, "bold"), SPAN, "its name")
        fields = [many * down - 48, round(w * 1.3)]
        gap = (low - top - big.height - 60 - said.height - 80 - fields[0] - name.height - 44 - max(small.height, fields[1])) / 3
        if gap < 90:
            raise _DoesNotFit(f"the counts are too full by {round(270 - 3 * gap)}")
        y = round(top + gap * .8)
        big.paint(pen, lines, MARGIN, y, "emphasis")
        said.paint(pen, lines, MARGIN, y + big.height + 60, "ink")
        y += big.height + 60 + said.height + 80
        field(a, MARGIN, y)
        y = round(y + fields[0] + gap)
        pen.rectangle((MARGIN, round(y - gap / 2) - 2, MARGIN + SPAN - 1, round(y - gap / 2) + 1), fill=STYLE["line"])
        name.paint(pen, lines, MARGIN, y, "ink")
        y += name.height + 44
        left = MARGIN + SPAN + 48 - round(b["whole"] * step)
        if small.width + 60 > left - MARGIN:
            raise _DoesNotFit("the second count and its pages touch")
        small.paint(pen, lines, MARGIN, y + fields[1] - 20 - small.first_baseline, "emphasis")
        field(b, left, y)
        y = round(y + fields[1] + gap * .6)
        pen.rectangle((MARGIN, y - 2, MARGIN + SPAN - 1, y + 1), fill=STYLE["line"])
    elif card["kind"] == "halves":
        if card["accent"]:
            px = 92
            while px > 78 and sans(px, "bold").getlength(card["accent"]) > SPAN - 4:
                px -= 1
            said = _Text(card["accent"], sans(px, "bold"), SPAN, "the line in the accent")
            low -= said.height
            said.paint(pen, lines, MARGIN, low, "emphasis")
            low -= 70
        wide = (SPAN - 120) // 2 if card["beside"] else SPAN

        def box(q):
            """What of the cut is shown: the lines asked for, or all of it."""
            size = Image.open(BytesIO(pictures[q["cut"] + ".png"])).size
            return (min(b[0] for b in q["pieces"]), min(b[1] for b in q["pieces"]), max(b[2] for b in q["pieces"]), max(b[3] for b in q["pieces"])) if q["pieces"] else (0, 0, *size)
        broad = [max(box(q)[2] - box(q)[0] for q in h["cuts"]) for h in card["halves"]]
        scale = [(wide - 8 - 56) / (b if card["apart"] else max(broad)) for b in broad]                 # one text at one scale, two papers each at its own

        def half(h, x, y, paint):
            """One half from y down. Gives back where it ends."""
            k = scale[card["halves"].index(h)]
            for words, face, color, limit, gap in ((h["section"], sans(76 if card["apart"] else 66, "medium"), "body", 1, 26), (h["does"], sans(104 if card["beside"] else h["size"], "bold"), h["tone"], 4 if card["beside"] else 1, 0), (h["more"], sans(78), "body", 3 if card["beside"] else 1, 0)):
                if not words:
                    continue
                y += 32 if words == h["more"] else 0
                b = _Text(words, face, wide, "a half", limit)
                if paint:
                    b.paint(pen, lines, x, y, color)
                y += b.height + gap
            y += 40
            for q in h["cuts"]:
                im = marked(pictures[q["cut"] + ".png"], q["marks"], *Image.open(BytesIO(pictures[q["cut"] + ".png"])).size)
                im = im.crop(box(q))
                w, high = round(im.width * k), round(im.height * k)
                if paint:
                    pen.rectangle((x, y, x + w + 63, y + high + 67), fill=STYLE["line"])
                    pen.rectangle((x + 4, y + 4, x + w + 59, y + high + 63), fill="white")
                    image.paste(im.resize((w, high), Image.Resampling.LANCZOS), (x + 32, y + 34))
                    marks.append(dict(name=q["cut"], box=[x, y, x + w + 63, y + high + 67]))
                y += high + 68 + 22
            return y - 22
        y = top + 60
        tall = [half(h, 0, 0, False) for h in card["halves"]]
        if card["beside"]:
            if y + max(tall) > low:
                raise _DoesNotFit("the halves are too full")
            for i, h in enumerate(card["halves"]):
                half(h, MARGIN + i * (wide + 120), y, True)
            pen.rectangle((MARGIN + wide + 58, y, MARGIN + wide + 61, y + max(tall)), fill=STYLE["line"])
        else:
            gap = (low - y - sum(tall)) / 2
            if gap < 90:
                raise _DoesNotFit(f"the halves are too full by {round(180 - 2 * gap)}")
            half(card["halves"][0], MARGIN, y, True)
            between = round(gap * 1.24)                                                       # more room between the halves than under them
            y = y + tall[0] + between
            pen.rectangle((MARGIN, y - between // 2 - 2, MARGIN + SPAN - 1, y - between // 2 + 1), fill=STYLE["line"])
            half(card["halves"][1], MARGIN, y, True)
    elif card["kind"] == "pipe":
        many, end = len(card["stations"]), low
        w, tops, bodies = SPAN // many, [], []
        size = 260
        while max(serif(size).getlength(part) for s in card["stations"] for part in s["number"].split()[:1]) > w - 46:
            size -= 2
        for s in card["stations"]:
            head, *tail = s["number"].split()
            tops.append([_Text(head, serif(size), w - 30, "number", figures=True)] + ([_Text(" ".join(tail), sans(100, "bold"), w - 30, "unit")] if tail else []))
            bodies.append([[_Text(q[0], face, w, "station") for q in _Text(words, face, w - 44, "station", limit).lines] for words, face, limit in ((s["name"], sans(84, "bold"), 2), (s["more"], sans(68), 5))])
        over = max(sum(t.height for t in b) + 24 * (len(b) - 1) for b in tops) + 60
        under = max(104 * len(a) + 88 * len(b) for a, b in bodies) + 80
        r, half = 124, 66
        free = end - top - over - under - 2 * r
        if free < 160:
            raise _DoesNotFit("the stations have too many words")
        axis = top + round(free * .55) + over + r
        pen.rounded_rectangle((MARGIN, axis - half, MARGIN + SPAN - 1, axis + half), radius=half, fill=STYLE["ink"])
        for i, (numbers, (name, more)) in enumerate(zip(tops, bodies)):
            x, here, tone = MARGIN + i * w + w // 2, axis - r - 60, i == many - 1
            pen.ellipse((x - r, axis - r, x + r, axis + r), fill=STYLE["paper"], outline=STYLE["accent"] if tone else STYLE["ink"], width=38)
            if tone:
                pen.ellipse((x - 58, axis - 58, x + 58, axis + 58), fill=STYLE["accent"])
            for t in reversed(numbers):
                here -= t.height
                t.paint(pen, lines, x - t.width // 2, here, "emphasis" if tone else "ink")
                here -= 24
            base = axis + r + 60 + 62                                                      # every line in the middle of its station, one step from line to line
            for t in name:
                t.paint(pen, lines, x - t.width // 2, base - t.first_baseline, "emphasis" if tone else "ink")
                base += 104
            for t in more:
                t.paint(pen, lines, x - t.width // 2, base - 8 - t.first_baseline, "body")
                base += 88
            marks.append(dict(name=card["stations"][i]["name"], box=[x - r, axis - r, x + r, axis + r]))
    else:
        widths, last = WIDTHS[len(card["steps"])], len(card["steps"]) - 1

        def column(i, x, w, y, paint):
            """The words of a step under its board: the day, the number as wide as there is room, the words, who said them. Gives back where they end."""
            s = card["steps"][i]
            left, room, ink, soft = (x + 134, w - 134, "emphasis", "emphasis") if i == last else (x + 2, w - 46, "ink", "body")
            px = 190
            while s["number"] and serif(px).getlength(s["number"]) > room:
                px -= 2
            large = 97 if i == last else 82
            while max(sans(large, "bold").getlength(q) for q in s["words"].split()) > room:          # the longest word sets the size
                large -= 1
            for words, face, color, limit, gap in ((s["when"], sans(64, "medium"), soft, 1, 0), (s["number"], serif(px), ink, 1, 24), (s["words"], sans(large, "bold"), ink, 5, 28), (s["who"], sans(66, "medium"), soft, 5, 28)):
                if words:
                    b = _Text(words, face, room, "a step", limit)
                    if paint:
                        b.paint(pen, lines, left, y + gap, color)
                    y += gap + b.height
            return y
        floor = min(1720, low - (90 if "cut" in card else 0) - 120 - max(column(i, 0, w, 0, False) for i, w in enumerate(widths)))
        if floor < top + (560 if "cut" in card else 900):
            raise _DoesNotFit("the steps have too many words")
        x = MARGIN
        for i, w in enumerate(widths):
            s = card["steps"][i]
            column(i, x, w, floor + 120, True)
            if i == last:
                pen.rectangle((x, floor, x + 89, low - 40), fill=STYLE["accent"])                    # the door hangs down, dashes show where the floor was
                for a in range(x + 122, x + w, 100):
                    pen.rectangle((a, floor + 33, min(a + 59, x + w - 1), floor + 56), fill=STYLE["accent"])
                marks.append(dict(name="the open door", box=[x, floor, x + 89, low - 40]))
            else:
                pen.rectangle((x, floor, x + w - 15, floor + 89), fill=STYLE["ink"])
                marks.append(dict(name=s["when"], box=[x, floor, x + w - 15, floor + 89]))
            if i == last - 1:
                marks.append(dict(name="the person", box=person(pen, x + w * .58, floor, floor - top - (90 if "cut" in card else 190))))
            x += w
    return image, dict(lines=lines, marks=marks, size=1)
