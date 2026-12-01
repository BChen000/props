"""words: the reference's caption chunks. One word at a time; two only when one of them is a short word ("THE OLDEST",
"AND HE", "SO HARD", "LIES ON") or the pair goes by too fast to read apart ("EVERY CANNON", "FIGHTING THEM").
Counted on the cheese-and-pirates reference (Dec 1 2026): ~3.5 captions a second at ~210 words a minute.

  words.captions(tl, narration_wav)   adds tl['captions'] = [dict(text, start, end, until), ...], timed by the lines'
                                      'words' when the narrator gives them (voice.py), else by syllables
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-kit'))
import ballhead_kit as bk  # noqa: E402

# ---------------------------------------------------------------- settings
FUNC = {'a', 'an', 'the', 'to', 'in', 'of', 'and', 'he', 'so', 'as', 'on', 'it', 'his', 'its', 'at', 'by', 'for',
        'or', 'but', 'not', 'is', 'up', 'we', 'if', 'all', 'off', 'their', 'them', 'they', 'him'}   # ride along
FAST = 0.30          # two words spoken within this many seconds share a caption
MAX_CHARS = 13
HOLD = 0.35          # a caption stays up this long after its last word, unless the next one comes sooner


def _bare(w):
    return re.sub(r"[^A-Za-z0-9]", '', w)


def captions(tl, narration_wav):
    words, fallback = [], None
    for ln in tl['lines']:
        if ln.get('words'):                  # the narrator's own word times (voice.py: Kokoro's phoneme durations)
            words += [dict(text=w, start=s, end=e) for w, s, e in ln['words']]
            continue
        if fallback is None:                 # otherwise each phrase's time shared out by syllables
            fallback = bk.chunk_captions(tl, narration_wav, max_words=1, max_chars=99)
        words += [c for c in fallback if ln['start'] - 1e-3 <= c['start'] <= ln['end'] + 1e-3]
    out, i = [], 0
    while i < len(words):
        c = dict(words[i])
        if i + 1 < len(words):
            n = words[i + 1]
            a, b = _bare(c['text']), _bare(n['text'])
            joined = c['text'] + ' ' + n['text']
            if (not re.search(r'[,.!?;:]["\']?$', c['text']) and n['start'] - c['end'] < 0.2
                    and len(joined) <= MAX_CHARS and len(joined.split()) <= 2
                    and (a.lower() in FUNC or b.lower() in FUNC or n['end'] - c['start'] < FAST)):
                c = dict(text=joined, start=c['start'], end=n['end'])
                i += 1
        out.append(dict(text=c['text'], start=c['start'], end=c['end']))
        i += 1
    for k, cp in enumerate(out):
        nxt = out[k + 1]['start'] if k + 1 < len(out) else cp['end'] + HOLD
        cp['until'] = round(min(nxt, cp['end'] + HOLD), 3)
    tl['captions'] = out
    return out
