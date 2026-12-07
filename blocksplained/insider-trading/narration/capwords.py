"""Shared by narrate.py (draft voice) and place_read.py (GJ's read): turns the timed words of script.LINES into
words.json (every word with its time and line, which index.html finds its beats by) and caps.json (captions of
1-3 words, at most 16 characters, broken at punctuation and pauses)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
import script

FW = set('the a an of for to with and is at how then so now can his he it as just that this one by out in but you'.split())


def script_words():
    out = []
    for li, (text, cols, _) in enumerate(script.LINES):
        for w in text.split():
            key = re.sub(r"[^a-z0-9'-]", '', w.lower()).strip("'")
            core = re.sub(r"[^A-Za-z'-]", '', w)
            disp = w.replace(core, script.SHOW[core]) if core in script.SHOW else w
            out.append(dict(w=disp, key=key, c=cols.get(key, '#ffffff'), line=li))
    return out


def write(words):
    chunks = []
    for w in words:
        c = chunks[-1] if chunks else None
        if (c is None or c['line'] != w['line'] or len(c['words']) >= 3 or sum(len(x['w']) + 1 for x in c['words']) + len(w['w']) > 16
                or re.search(r'[,.!?:]$', c['words'][-1]['w']) or w['s'] - c['words'][-1]['e'] > 0.3):
            chunks.append(dict(line=w['line'], words=[w]))
        else:
            c['words'].append(w)
    for _ in range(3):
        for i in range(len(chunks) - 1):
            c, n = chunks[i], chunks[i + 1]; lw = c['words'][-1]['w']
            if (len(c['words']) >= 2 and lw.lower() in FW and n['line'] == c['line'] and len(n['words']) < 3
                    and sum(len(x['w']) + 1 for x in n['words']) + len(lw) <= 16):
                n['words'].insert(0, c['words'].pop())
    for i, c in enumerate(chunks):
        c['t0'] = round(c['words'][0]['s'] - 0.04, 3); last = c['words'][-1]['e']
        nx = chunks[i + 1]['words'][0]['s'] - 0.04 if i + 1 < len(chunks) else 999
        c['t1'] = round(min(nx, last + 0.45), 3)
    json.dump([dict(t0=c['t0'], t1=c['t1'], words=[dict(t=w['w'], c=w['c']) for w in c['words']]) for c in chunks],
              open(os.path.join(ROOT, 'caps.json'), 'w'), indent=0)
    json.dump([dict(w=w['w'], k=w['key'], s=w['s'], e=w['e'], line=w['line']) for w in words], open(os.path.join(ROOT, 'words.json'), 'w'), indent=0)
    return chunks
