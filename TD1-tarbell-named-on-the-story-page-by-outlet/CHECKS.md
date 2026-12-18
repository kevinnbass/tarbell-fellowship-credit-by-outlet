# Checks

`python3 -I build/ladder.py --texts <folder with claim.txt>` runs these levels from the bottom; each level has planted faults that must make it fail, and the ladder passes only if every level passes and every planted fault is caught.

| Level | What it checks | Planted faults that must fail |
|---|---|---|
| L0 static | the owner's table and README match record/SOURCE.sha256; no machine paths or tool names in the entry's own files; straight quotes only | a machine path; a curly quote |
| L0 owner's corrections | in every text file of the entry: no wording the owner struck; the NBC News count only inside the owner's full line (the owner's own files excepted); the provisional table the owner asked to leave out is absent | the struck headline; the bare NBC News count; the provisional table |
| L1 record | record/card_rows.tsv against the owner's table: every on_page, read, one_click, label, share and percentage; sorted from the highest share; every qualifying newsroom drawn; no outlet the owner says could not be seen in full and no outlet the owner holds (NBC News) | a count that is not the table's; rows out of order; the pop-up stories counted into The Verge's share; an unreadable outlet drawn as a zero bar; a qualifying row dropped; the held NBC News row drawn |
| L2 read-back | for each version (build/measure.json, build/measure_owner_title.json), every text and mark as the browser laid it out: the headline (A) or the owner's title (B), the owner's title line under A's headline, the box, TIME's caution line, the lines under The Verge's and Platformer's bars, every foot line rebuilt from the record, name, count, percentage, bar length = share of the track (0.75 css px), The Verge's extension starting at its bar's end with length one_click / read, drawn order, title, TIME's red count and pink row, no text under 9 px at 390 wide, Inter loaded | an NBC News bar; TIME's caution line missing; Platformer's line missing; round 1's box label; version A showing the owner's title as its headline; a foot count not the table's; a bar whose length is not its share; the pop-up stories drawn into The Verge's bar; a count text that is not the table's; rows out of order on the page; an unreadable outlet drawn; a too-small text |
| L3 pixels | in each picture itself: width 3000, height = page, each painted bar's length = share (4 px), TIME's count painted red | a bar painted short |
| L4 texts | claim.txt (opens with version A's headline) and claim_owner_title.txt (opens with the owner's title): at most 280 characters, no "where a reader sees it" without "story page", every number in it is on the card, no dated word without claim_dated.txt, straight quotes | a number not on the card; a claim that does not open with the title; "where a reader sees it" alone |

Results of the three runs on the final bytes: see the round's LADDER_RUNS.txt (figure.png sha256 is printed at the top of each run).

No person is named in the entry, the texts or on the card: checked by script against the owner's list of fellows and the fellows of the stories counted (51 full names, 47 surnames), with a planted name as control; the names are not written here.
