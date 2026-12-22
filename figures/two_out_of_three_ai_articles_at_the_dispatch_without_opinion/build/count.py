"""Counts the tables of this page again and compares README and LIMITS with them. Last line: count: PASS"""
import csv,re,sys
from pathlib import Path
H=Path(__file__).resolve().parent.parent;L=lambda n:list(csv.DictReader(open(H/'tables'/(n+'.tsv'),encoding='utf-8'),delimiter='\t',quoting=csv.QUOTE_NONE))
A,N,E,C,W=L('articles_ai'),L('articles_nvidia'),L('newsletters'),L('counts'),L('words');t=(H/'README.md').read_text(encoding='utf-8');l=(H/'LIMITS.md').read_text(encoding='utf-8');e=[]
k='on_tarbells_list_of_its_fellows_stories';two=('Jonathan Gibson','Jack Kubinec');hit=lambda b:any(n in b.split('; ') for n in two)
def c(R,o):return str(sum(r['labelled_opinion']==o for r in R)),str(sum(r['labelled_opinion']==o and r[k]=='yes' for r in R))
def m(tag):R=[r for r in E if r['tag']==tag];return str(len(R)),str(sum(hit(r['byline']) for r in R))
want=[('AI','not labelled opinion',*c(A,'no')),('AI','labelled opinion',*c(A,'yes')),('Nvidia','not labelled opinion',*c(N,'no')),('Nvidia','labelled opinion',*c(N,'yes')),('AI','newsletters',*m('AI')),('Nvidia','newsletters',*m('Nvidia'))]
if [tuple(r.values()) for r in C]!=want:e.append('counts.tsv')
if [tuple(x.strip() for x in r.strip('|').split('|')) for r in t.split('\n') if r.startswith(('| AI ','| Nvidia '))]!=want:e.append('the table of the page')
F=[r for r in A if r['labelled_opinion']=='no' and r[k]=='yes'];n=len(F);a=len(A);no=int(want[0][2]);g=sum('Jonathan Gibson' in r['byline'] for r in F);un=sum(r['reader_sees_tarbell_on_dec_22_2026']=='no' for r in F)
for R in (A,N):
    if len({r['address'] for r in R})!=len(R):e.append('an address twice')
    for r in R:
        if r[k]=='yes' and not hit(r['byline']):e.append('a fellow without the name '+r['title'][:40])
        if not hit(r['byline']) and r['reader_sees_tarbell_on_dec_22_2026']:e.append('a credit without a fellow')
if any(not '2025-12-22'<=r['date']<='2026-12-21' for r in A+E):e.append('a day outside the twelve months')
if not 2/3<=n/no<.7:e.append('two out of three does not hold')
for w in (f'"Artificial Intelligence" on {a} articles',f'labels {want[1][2]} of them',f'Of the {no} others, {n} stand on the list',f'Gibson wrote {g} of the {n}, Kubinec {n-g}',f'on {un} of the {n} articles a reader did not see Tarbell',f'{no} AI articles at The Dispatch in twelve months without opinion pieces, {n} of them',f'{want[2][2]} articles on Nvidia since November 10, 2026, {want[2][3]} of them'):
    if w not in t:e.append('README lacks '+w)
for w in (f'sent {want[4][2]} newsletters',f'and {want[5][2]} with its Nvidia tag',f'the share is {n+int(want[1][3])} of {a}',f'Some of the {no} are',f"Without those five the share would be {n-sum('2026-06-01'<=r['date']<='2026-08-01' for r in F)} of {no}"):
    if w not in l:e.append('LIMITS lacks '+w)
if max(r['date'] for r in F if 'Jonathan Gibson' in r['byline'])!='2026-07-20' or min(r['date'] for r in N)!='2026-11-10':e.append('a day of the page')
q=[w['words'] for w in W]
for x in (x[2:] for x in t.split('\n') if x.startswith('> ')):
    if x not in q:e.append('no source for '+x[:50])
for x in q:
    if x not in t:e.append('not on the page '+x[:50])
print('count: PASS' if not e else 'count: FAIL '+'; '.join(e));sys.exit(bool(e))
