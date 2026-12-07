"""GJ's own sounds in one place: the struggle effects, his groan, the butter crackles and his ElevenLabs narration reads,
plus pointers to the Fedora Fables narrations that live with their props. index.json lists every sound with its kind,
length, where it came from and where it was used.
  python sounds.py                 list them
  python sounds.py --index         rebuild index.json (lengths from ffprobe)
  import sounds; sounds.path('gj_groan2'); a, sr = sounds.load('gj_moan', sr=48000)
  sounds.names('struggle')         every struggle sound (kinds: struggle, groan, butter, read, fedora-read)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NOTES = {
    'gj_creak': ('struggle', 'a strained creak while wedged in; fence-two-sum, tax-evasion, monty-hall'),
    'gj_grunt': ('struggle', 'a short push or effort grunt; the wrong-door clunks in monty-hall'),
    'gj_moan': ('struggle', 'a stuck moan; hooks and the piston in tax-evasion and monty-hall'),
    'gj_shout': ('struggle', 'a sharp yelp when the piston hits; tax-evasion, monty-hall'),
    'gj_groan_original': ('groan', 'the low blocky groan exactly as GJ sent it (ElevenLabs sound effect, Dec 6 2026): two groans'),
    'gj_groan1': ('groan', 'its first groan (0.85 s); after the wrong-door slam in monty-hall'),
    'gj_groan2': ('groan', 'its second, longer groan (1.75 s); after "he gets the piston" in monty-hall'),
    'gj_groan': ('groan', 'both groans, as .ogg'),
    'generate_me_butter_s': ('butter', 'a ~1.5 s wax crack (Dec 5 2026); butter-squishy'),
    'generate_me_more_but': ('butter', 'a ~3 s crackle texture (Dec 5 2026); butter-squishy'),
}
READS = {
    'linked-list': 'Reverse a Linked List in Minecraft (anvil-linked-list), Dec 6 2026',
    'tax-fraud': 'Tax Fraud in Minecraft (tax-evasion), Dec 6 2026',
    'insider-trading': 'Insider Trading in Minecraft (insider-trading), Dec 6 2026; the gj-voice default reference',
    'monty-hall': 'The Monty Hall Problem in Minecraft (monty-hall), Dec 6 2026, "cold, menacing"',
}


def _dur(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                         capture_output=True, text=True).stdout.strip()
    return round(float(out), 2) if out else None


def build():
    items = []
    for sub in ('sfx', 'sfx/butter', 'reads'):
        d = os.path.join(HERE, sub)
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if not os.path.isfile(p):
                continue
            name = os.path.splitext(f)[0]
            if sub == 'reads':
                kind, note = 'read', 'GJ\'s ElevenLabs narration of ' + READS.get(name, name)
            else:
                key = next((k for k in sorted(NOTES, key=len, reverse=True) if name.startswith(k)), None)
                kind, note = NOTES.get(key, ('other', ''))
            items.append(dict(name=name, kind=kind, file=os.path.relpath(p, HERE), seconds=_dur(p), note=note))
    for d in sorted(os.listdir(os.path.join(ROOT, 'stickman-stories'))):
        p = os.path.join(ROOT, 'stickman-stories', d, 'narration.mp3')
        if os.path.exists(p):
            items.append(dict(name='fedora-' + d, kind='fedora-read', file=os.path.relpath(p, HERE), seconds=_dur(p),
                              note=f'GJ\'s ElevenLabs narration of the Fedora Fables Short {d} (kept with its prop)'))
    json.dump(items, open(os.path.join(HERE, 'index.json'), 'w'), indent=1)
    return items


def index():
    return json.load(open(os.path.join(HERE, 'index.json')))


def names(kind=None):
    return [i['name'] for i in index() if kind is None or i['kind'] == kind]


def path(name):
    for i in index():
        if i['name'] == name:
            return os.path.normpath(os.path.join(HERE, i['file']))
    raise KeyError(name)


def load(name, sr=None):
    """(mono float32 samples, sample rate); sr resamples with ffmpeg."""
    import numpy as np
    p = path(name)
    rate = sr or 48000
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(rate), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy(), rate


if __name__ == '__main__':
    items = build() if '--index' in sys.argv else index()
    for i in items:
        print(f"{i['kind']:12s} {i['name']:28s} {i['seconds']:7.2f}s  {i['note']}")
