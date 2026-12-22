# Without its opinion pieces, two out of three AI articles at The Dispatch were written by a Tarbell fellow

![41 AI articles at The Dispatch in twelve months without opinion pieces, 28 of them by a Tarbell fellow. 10 articles on Nvidia since November 10, 2026, 5 of them by the current fellow](CARD.png)

From December 22, 2025 to December 21, 2026 The Dispatch put its tag "Artificial Intelligence" on 85 articles. It labels 44 of them "Opinion". Of the 41 others, 28 stand on the list of its fellows' stories that the Tarbell Center for AI Journalism keeps. The Tarbell Center places reporters in newsrooms to cover AI.

| The magazine's tag | Kind | All | By a Tarbell fellow |
| --- | --- | ---: | ---: |
| AI | not labelled opinion | 41 | 28 |
| AI | labelled opinion | 44 | 1 |
| Nvidia | not labelled opinion | 10 | 5 |
| Nvidia | labelled opinion | 2 | 0 |
| AI | newsletters | 67 | 0 |
| Nvidia | newsletters | 14 | 0 |

The magazine has a label "Opinion" and no label for news. So the 41 are its AI articles without that label: reports, explainers, analysis and some essays by guests. The newsletters are a section of their own, written by the magazine's staff and columnists. They are not in the share.

- **The tables:** [the 85 articles on AI](tables/articles_ai.tsv), [the 12 articles on Nvidia](tables/articles_nvidia.tsv), [the newsletters](tables/newsletters.tsv), [the counts](tables/counts.tsv), [every quotation with its place](tables/words.tsv). Each row has the date, the byline and the address.
- **The sources**, with addresses and hashes: [sources.tsv](sources.tsv).
- **What it does not show:** what the articles say, or that anybody asked for one. See [LIMITS.md](LIMITS.md).

## Who the fellows are

[Tarbell's own list](https://www.tarbellcenter.org/fellows) has two fellows placed at The Dispatch: Jonathan Gibson, 2025 to 2026, and Jack Kubinec, among the 2026 fellows. Tarbell also lists the stories of each fellow, with "/ Fellow" behind the name: [Gibson](https://www.tarbellcenter.org/team/jonathan-gibson), the last one of July 20, 2026, and [Kubinec](https://www.tarbellcenter.org/team/jack-kubinec), the first one of August 28, 2026.

An article is counted when it stands on one of these two lists and carries the name in its byline. Gibson wrote 16 of the 28, Kubinec 12. An article by Gibson and a second writer of October 26, 2026 is not on Tarbell's list and is not counted.

## What a reader sees

Under each article by the current fellow, The Dispatch prints:

> He is currently supported by the Tarbell Center for AI Journalism.

The earlier fellow has a new bio since the fellowship ended:

> Jonathan Gibson is an independent researcher and reporter covering AI and National Security.

So on 16 of the 28 articles a reader did not see Tarbell on December 22, 2026. The earlier bio, with the same sentence on Tarbell, still stood in the data behind those pages. Neither bio says who funds Tarbell. That is on [another page](https://github.com/kevinnbass/ai-safety-nonprofits-funding-record/tree/main/figures/coefficient_giving_tarbell_center_from_5_to_22_million): $22.1 million committed by Coefficient Giving, in four grants.

An earlier page of this repository, [TD1](../../TD1-tarbell-named-on-the-story-page-by-outlet/), gives 18 of 35 for The Dispatch. It counts all stories by the two fellows that it could read, on any subject, and not only AI articles without opinion.

## Words from the pages

The Dispatch on why it was launched in 2019, [About](https://thedispatch.com/about/):

> conservative, fact-based news and commentary

The current fellow on Nvidia, [December 7, 2026](https://thedispatch.com/article/jensen-huangs-testimony-corporate-governance-nvidia), first sentence:

> As CEO of Nvidia, Jensen Huang is less an executive than an emperor.

The line under the title of another one, [November 24, 2026](https://thedispatch.com/article/jensen-huang-nvidia-reinstatement-business):

> Reinstating the CEO is bad for national security. What if it’s also bad for business?

Tarbell on [the fellowship](https://www.tarbellcenter.org/fellowship):

> Fellows are placed as reporters at a newsroom covering artificial intelligence for nine months.

> Salaries for fellows range from $75,000 to $120,000, depending on years of professional experience and the cost of living in the city where the fellowship placement is located.

## Check it

```sh
python3 -IB build/count.py --check
```

It counts the tables again and compares every number and quotation of this page with them. The last line is `count: PASS`. It needs nothing but Python. The lists of articles can be opened at the addresses in sources.tsv.

## Who read it

The counts come from a program that reads the magazine's own lists and labels. Claude, an AI model, read the headlines and bylines and chose the quotations.

## Draw the card again

```sh
python3 -m pip install -r build/requirements.txt
python3 -IB build/draw_card.py
```

It checks every file against `MANIFEST.sha256`, takes the numbers from the tables, draws the card and compares it with this one. The last line is `card: PASS`. It needs no other folder and no network. The card was drawn with Python 3.14.4 and pillow 12.1.1. With another version of pillow the picture may differ by a few pixels. `page/CUT.png` is a cut from the note on the author under an article in The Dispatch of December 7, 2026, https://thedispatch.com/article/jensen-huangs-testimony-corporate-governance-nvidia . It shows whole words of one line, as an ordinary browser 580 points wide showed the page on December 22, 2026, with blank paper above and below, nothing set anew. The colour under the words is ours. The hash of the page and the place of the cut are in `page/CUT.json`. Both counts on the card come from `tables/counts.tsv`, one little page for each article.
