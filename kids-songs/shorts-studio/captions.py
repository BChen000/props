"""shorts-studio captions: groups a shot's timed words into the short captions shown one at a time.

The words are split into phrases at . , ? ! ; and each phrase into the fewest even pieces that keep every piece within
MAX_WORDS words and MAX_CHARS characters. Boundaries move one word to avoid ending a piece on a function word ("the",
"his", "into"...), a lone word is glued onto a neighbour, and a trailing comma or semicolon is dropped.

  python captions.py work/aud/shots.json   -> re-chunks every shot's captions in place, without speaking again
"""
import json
import math
import re
import sys

# --------------------------------------------------------------------------- settings
MAX_WORDS, MAX_CHARS = 3, 17
FUNC = {'the', 'a', 'an', 'of', 'in', 'on', 'at', 'to', 'his', 'her', 'that', 'and', 'for', 'with', 'he', 'she', 'who',
        'was', 'had', 'as', 'is', 'by', 'from', 'into', 'they', 'their', 'its', 'but', 'so', 'then', 'if', 'you', 'this',
        'were', 'would', 'not', 'my', 'your', 'our', 'me', 'all', 'one'}


def n(w):
    return re.sub(r"[^a-z']", '', w.lower())


def chunk(words, maxw=MAX_WORDS, maxc=MAX_CHARS):
    """words: [[start, word], ...] -> captions [[start, text], ...]."""
    phrases, cur = [], []
    for tw in words:
        cur.append(tw)
        if re.search(r'[.,?!;]$', tw[1]):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    out = []
    for p in phrases:
        L = len(p)
        chars = len(' '.join(x[1] for x in p))
        k = max(math.ceil(L / maxw), math.ceil(chars / maxc))
        if k <= 1:
            out.append(p)
            continue
        bounds = [round(L * i / k) for i in range(1, k)]
        for bi, b in enumerate(bounds):
            for cand in (b, b + 1, b - 1):
                lo = bounds[bi - 1] if bi else 0
                hi = bounds[bi + 1] if bi + 1 < len(bounds) else L
                if lo < cand < hi and n(p[cand - 1][1]) not in FUNC:
                    bounds[bi] = cand
                    break
        idx = [0] + bounds + [L]
        gs = [p[idx[i]:idx[i + 1]] for i in range(len(idx) - 1)]
        j = 0
        while j < len(gs):
            g = gs[j]
            if len(g) == 1 and len(gs) > 1:
                if j == len(gs) - 1:
                    gs[j - 1] = gs[j - 1] + g
                    gs.pop(j)
                    continue
                if n(g[0][1]) in FUNC or j == 0:
                    gs[j + 1] = g + gs[j + 1]
                    gs.pop(j)
                    continue
                if len(gs[j - 1]) <= 3:
                    gs[j - 1] = gs[j - 1] + g
                    gs.pop(j)
                    continue
            j += 1
        out += gs
    return [[c[0][0], re.sub(r'[,;]$', '', ' '.join(x[1] for x in c))] for c in out if c]


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    p = sys.argv[1]
    d = json.load(open(p))
    for s in d:
        s['caps'] = chunk(s['words'])
    json.dump(d, open(p, 'w'), indent=1)
    for s in d:
        print(s['key'], ' | '.join(c[1] for c in s['caps']))
