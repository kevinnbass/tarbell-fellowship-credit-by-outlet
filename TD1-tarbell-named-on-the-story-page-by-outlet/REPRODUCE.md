# Reproduce

Needs Python 3 with Pillow and Google Chrome (headless). From this folder:

1. `python3 -I build/build.py` reads record/words.json and the owner's table named there (record/owner_disclosure_by_outlet.tsv), keeps placement newsrooms with 25 or more stories read and a readable count, leaves out the outlets the owner says could not be seen in full, sorts from the highest share to the lowest, leaves out NBC News (record/words.json, held; the foot says why), writes record/card_rows.tsv and two versions: figure.html / figure.png (A: the headline, with the owner's title below it) and figure_owner_title.html / figure_owner_title.png (B: the owner's title alone), each 3000 px wide, rendered at scale 3 from a 1000 px page, with build/measure.json and build/measure_owner_title.json (every text and mark as the browser laid it out).
2. `python3 -I build/ladder.py --texts <folder holding claim.txt and claim_owner_title.txt>` runs the test ladder (CHECKS.md). Exit 0 means every level passed and every planted fault was caught.
3. `python3 -I build/tables.py` writes elements.tsv and MANIFEST.tsv / MANIFEST.sha256.

The share is on_page / read. The percentage is rounded half up to a whole number. A bar's length is its share of the common 0 to 100% track. The Verge's extension starts at the end of its bar and its length is one_click / read; it is not part of the share.
Fonts: Inter (build/fonts, SIL Open Font License), embedded in figure.html.
