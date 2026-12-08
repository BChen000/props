#!/usr/bin/env python3
"""Autopilot: makes one Short for one channel and puts it in the review queue (draft releases of this repo, which only
people with write access can see). Three phases, so Claude never runs with a GitHub token in its environment:

  python autopilot/make.py prep   --channel marble-pop [--note TEXT] [--redo-of TAG]   GH_TOKEN: reads the queue
                                  [--spec JSON] [--batch TEXT]                         one Short of a plan.py batch
  python autopilot/make.py claude --channel marble-pop                                   ANTHROPIC_API_KEY only
  python autopilot/make.py post   --channel marble-pop                                   GH_TOKEN: adds the item

Files go to autopilot/out/<channel>/: prompt.md, run.json, transcript.jsonl and the Short itself in short/.
`--dry-run` on prep and post prints what would be read or written instead of calling GitHub.
"""
import argparse, datetime as dt, gzip, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = json.load(open(os.path.join(HERE, 'config.json')))
CFG['ytracker'] = os.environ.get('AP_YTRACKER') or CFG['ytracker']
TZ = ZoneInfo(CFG.get('timezone', 'America/New_York'))
REPO = os.environ.get('GITHUB_REPOSITORY', 'BChen000/props')
API = 'https://api.github.com'


def gh(method, path, body=None, raw=None, ctype=None, accept='application/vnd.github+json'):
    url = path if path.startswith('http') else API + path
    data = json.dumps(body).encode() if body is not None else raw
    hdr = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': accept, 'User-Agent': 'props-autopilot',
           'X-GitHub-Api-Version': '2022-11-28'}
    if data is not None:
        hdr['Content-Type'] = ctype or 'application/json'
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=hdr), timeout=600) as r:
                t = r.read()
                return json.loads(t) if t and accept.endswith('json') else t
        except urllib.error.HTTPError as e:
            if e.code < 500 or k == 3:
                raise SystemExit(f'GitHub {method} {path}: {e.code} {e.read()[:300]!r}')
        except urllib.error.URLError:
            if k == 3:
                raise
        time.sleep(2 + 3 * k)


def fetch_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'props-autopilot'}), timeout=60) as r:
        return json.loads(r.read())


def releases(limit=100):
    out, page = [], 1
    while len(out) < limit:
        got = gh('GET', f'/repos/{REPO}/releases?per_page=100&page={page}')
        out += got
        if len(got) < 100:
            break
        page += 1
    return out[:limit]


def meta_of(rel):
    b = rel.get('body') or ''
    m = re.search(r'<!--autopilot\s*(\{.*\})\s*-->', b, re.S)
    try:
        return json.loads(m.group(1)) if m else json.loads(b)
    except Exception:
        return None


def body_of(meta):
    """The release body: a readable summary for GitHub's page, then the machine-readable item in a comment."""
    lines = [f"**{meta.get('status', '').upper()}** · {meta.get('channel_name', '')} · {meta.get('summary', '')}", '',
             meta.get('description', ''), '']
    if meta.get('notes'):
        lines += ['**Notes:** ' + meta['notes'], '']
    return '\n'.join(lines) + '<!--autopilot\n' + json.dumps(meta, ensure_ascii=False, indent=1) + '\n-->'


def now():
    return dt.datetime.now(TZ)


def ago(ms):
    h = (time.time() - ms / 1000) / 3600
    return f'{h:.0f} h' if h < 48 else f'{h / 24:.0f} d'


def ytracker_context(ch):
    """Recent uploads and how they did, from the ytracker recorder (public data)."""
    base = CFG['ytracker'].rstrip('/') + '/'
    try:
        d = fetch_json(base + f"data/{ch['youtube_id']}.json")
    except Exception as e:
        return f'(ytracker data unavailable: {e})'
    vids = sorted(d.get('latest', {}).get('videos', []), key=lambda v: -(v[3] or 0))
    rows = []
    for v in vids[:25]:
        vid, title, _, pub, *_rest = v
        views = v[5] if len(v) > 5 else None
        age_h = max(1.0, (time.time() - (pub or 0) / 1000) / 3600)
        rows.append(f"- {title} ({ago(pub)} ago): {views:,} views, {views / age_h:,.0f}/h" if views is not None else f'- {title}')
    best = sorted(vids, key=lambda v: -(v[5] if len(v) > 5 and v[5] else 0))[:8]
    rows.append('\nAll-time best of the uploads above:')
    rows += [f"- {v[1]}: {v[5]:,} views" for v in best if len(v) > 5 and v[5]]
    return '\n'.join(rows)


def limits(ch, role):
    """max_turns and minutes for a channel, with the role's own limits from config.json if it has them."""
    r = ch.get('roles', {}).get(role or '', {})
    return r.get('max_turns', ch['max_turns']), r.get('minutes', ch['minutes'])


def prep(a):
    ch = CFG['channels'][a.channel]
    out = os.path.join(HERE, 'out', a.channel)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, 'short'))
    t = now()
    spec = json.loads(a.spec) if a.spec else {}
    item_id = t.strftime('%Y%m%d-%H%M') + '-' + a.channel + (f"-{spec['slot']}" if spec.get('slot') else '')
    ctx = ['### Recent uploads (newest first) and views', ytracker_context(ch)]
    idea, redo = a.idea or spec.get('idea', ''), None
    report_ideas = []
    if not a.dry_run:
        rels = releases(120)
        items = [(r, meta_of(r)) for r in rels if r.get('draft') and (r.get('tag_name') or '').startswith('ap-')]
        mine = [(r, m) for r, m in items if m and m.get('channel') == a.channel and m.get('kind') == 'short']
        if mine:
            ctx.append('\n### Earlier Autopilot items for this channel, and what the owners said')
            for r, m in mine[:12]:
                said = f" Owners' note: {m['review_note']}" if m.get('review_note') else ''
                ctx.append(f"- [{m.get('status')}] {m.get('title')} ({m.get('template')}): {m.get('summary', '')}{said}")
        used = {m.get('idea') for _, m in mine}
        reports = [(r, m) for r, m in items if m and m.get('kind') == 'report']
        report_ideas = reports[0][1].get('ideas', {}).get(a.channel, []) if reports else []
        if report_ideas and not idea and not spec.get('role'):
            ideas = [i for i in report_ideas if i not in used]
            if ideas:
                idea = ideas[0]
        if a.redo_of:
            redo = next(((r, m) for r, m in items if r.get('tag_name') == a.redo_of), None)
    if spec.get('text'):
        who = f"Short {spec['slot']} of {spec['of']} in this batch" if spec.get('slot') else 'a Short the owners asked for'
        ctx.append(f"\n### Your assignment: {who}\nThis comes first: it is what the owners set as the default for this "
                   f"channel.\n\n{spec['text']}")
        if a.batch and a.batch.strip('- '):
            ctx.append('\n### The whole batch (other runs are making the others at the same time; make only yours, and '
                       f'make it look clearly different from them)\n{a.batch}')
        if spec.get('role') in ('popular', 'learn') and report_ideas:
            ctx.append("\n### This morning's report's ideas\n" + '\n'.join(f'{k}. {i}' for k, i in enumerate(report_ideas, 1)))
    elif idea:
        ctx.append(f"\n### Today's idea from the morning report\n{idea}\nFollow it unless it can't be done well in the time; then say why in `notes`.")
    if redo:
        r, m = redo
        ctx.append(f"\n### This is a redo\nThe owners asked for a new version of \"{m.get('title')}\" ({m.get('template')}: "
                   f"{m.get('summary')}). Their note: {a.note or m.get('review_note') or '(none)'}\nKeep what they liked and fix what they asked.")
    elif a.note:
        ctx.append(f"\n### The owners' request for this one\n{a.note}")
    brief = open(os.path.join(HERE, 'brief', 'common.md')).read() + '\n' + open(os.path.join(HERE, ch['brief'])).read()
    work = os.path.join(HERE, 'work', item_id)
    sub = {'CHANNEL_NAME': ch['name'], 'HANDLE': ch['handle'], 'CORES': str(os.cpu_count()),
           'MINUTES': str(limits(ch, spec.get('role'))[1] - 15),
           'OUT': os.path.join(out, 'short'), 'WORK': work, 'CONTEXT': '\n'.join(ctx)}
    prompt = re.sub(r'\{([A-Z_]+)\}', lambda m: sub.get(m.group(1), m.group(0)), brief)
    open(os.path.join(out, 'prompt.md'), 'w').write(prompt)
    json.dump({'id': item_id, 'channel': a.channel, 'created': t.isoformat(timespec='minutes'), 'idea': idea,
               'redo_of': a.redo_of or '', 'note': a.note or '', 'work': work, 'slot': spec.get('slot', ''),
               'role': spec.get('role', ''), 'plan': spec.get('plan', {})}, open(os.path.join(out, 'run.json'), 'w'))
    print(f'prepared {item_id}: {len(prompt)} chars of prompt' + (f', idea: {idea[:80]}' if idea else ''))
    if a.dry_run:
        print(prompt)


def claude(a):
    ch = CFG['channels'][a.channel]
    out = os.path.join(HERE, 'out', a.channel)
    run = json.load(open(os.path.join(out, 'run.json')))
    os.makedirs(run['work'], exist_ok=True)
    model = os.environ.get('AP_MODEL') or ch.get('roles', {}).get(run.get('role') or '', {}).get('model') or ch.get('model') or CFG['models']['make']
    turns, minutes = limits(ch, run.get('role'))
    cmd = ['claude', '-p', open(os.path.join(out, 'prompt.md')).read(), '--model', model, '--max-turns', str(turns),
           '--output-format', 'stream-json', '--verbose', '--dangerously-skip-permissions',
           '--disallowedTools', 'WebFetch,WebSearch']
    env = {k: v for k, v in os.environ.items() if k not in ('GH_TOKEN', 'GITHUB_TOKEN', 'ACTIONS_RUNTIME_TOKEN')}
    env.update({'AP_OUT': os.path.join(out, 'short'), 'AP_WORK': run['work'], 'DISABLE_AUTOUPDATER': '1',
                'BASH_DEFAULT_TIMEOUT_MS': '600000', 'BASH_MAX_TIMEOUT_MS': '5400000', 'CI': '1'})
    t0 = time.time()
    res = {'model': model}
    with open(os.path.join(out, 'transcript.jsonl'), 'w') as log:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            p.wait(timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            p.kill()
            res['error'] = f"stopped after {minutes} minutes"
    res['minutes'] = round((time.time() - t0) / 60, 1)
    for line in open(os.path.join(out, 'transcript.jsonl'), errors='replace'):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get('type') == 'result':
            res.update({'cost_usd': round(ev.get('total_cost_usd') or 0, 2), 'turns': ev.get('num_turns'),
                        'result': (ev.get('result') or '')[-3000:], 'subtype': ev.get('subtype')})
            if ev.get('is_error') and 'error' not in res:
                res['error'] = ev.get('subtype') or 'error'
    json.dump(res, open(os.path.join(out, 'claude.json'), 'w'), indent=1)
    print(f"claude: {res.get('subtype')} in {res['minutes']} min, {res.get('turns')} turns, ${res.get('cost_usd')}" +
          (f" ({res['error']})" if res.get('error') else ''))


def probe(path):
    try:
        p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration',
                            '-of', 'json', path], capture_output=True, text=True, timeout=60)
        j = json.loads(p.stdout)
    except Exception:
        return None
    v = next((s for s in j.get('streams', []) if s.get('codec_type') == 'video'), {})
    n, d = (v.get('r_frame_rate') or '0/1').split('/')
    return {'width': v.get('width'), 'height': v.get('height'), 'fps': round(int(n) / max(1, int(d)), 2),
            'audio': any(s.get('codec_type') == 'audio' for s in j.get('streams', [])),
            'seconds': round(float(j.get('format', {}).get('duration') or 0), 2)}


def contact_sheet(video, seconds, dst):
    tmp = dst + '.d'
    os.makedirs(tmp, exist_ok=True)
    for k in range(6):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{seconds * (k + 0.5) / 6:.2f}', '-i', video, '-frames:v', '1',
                        '-vf', 'scale=270:480', os.path.join(tmp, f's{k}.jpg')], timeout=120)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(tmp, 's%d.jpg'), '-vf', 'tile=6x1', dst], timeout=120)
    shutil.rmtree(tmp, ignore_errors=True)
    return os.path.exists(dst)


def post(a):
    ch = CFG['channels'][a.channel]
    out = os.path.join(HERE, 'out', a.channel)
    run = json.load(open(os.path.join(out, 'run.json')))
    res = json.load(open(os.path.join(out, 'claude.json'))) if os.path.exists(os.path.join(out, 'claude.json')) else {'error': 'Claude did not run'}
    short = os.path.join(out, 'short')
    meta = {}
    try:
        meta = json.load(open(os.path.join(short, 'meta.json')))
    except Exception as e:
        res.setdefault('error', f'no meta.json ({e.__class__.__name__})')
    files, problems = [], []
    video = os.path.join(short, 'video.mp4')
    info = probe(video) if os.path.exists(video) else None
    if not info:
        problems.append('no playable video.mp4')
    else:
        if (info['width'], info['height']) != (1080, 1920):
            problems.append(f"video is {info['width']}x{info['height']}, not 1080x1920")
        if abs(info['fps'] - 30) > 0.5:
            problems.append(f"video is {info['fps']} fps")
        if not info['audio']:
            problems.append('video has no sound')
        if not 8 <= info['seconds'] <= 180:
            problems.append(f"video is {info['seconds']} s long")
        files.append(video)
        sheet = os.path.join(out, 'stills.png')
        if contact_sheet(video, info['seconds'], sheet):
            files.append(sheet)
    thumb = next((os.path.join(short, f) for f in ('thumb.png', 'thumb.jpg') if os.path.exists(os.path.join(short, f))), None)
    if thumb:
        files.append(thumb)
        small = os.path.join(out, 'thumb-small.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', thumb, '-vf', 'scale=540:-2', small], timeout=120)
        if os.path.exists(small):
            files.append(small)
    else:
        problems.append('no thumbnail')
    tr = os.path.join(out, 'transcript.jsonl')
    if os.path.exists(tr):
        with open(tr, 'rb') as f, gzip.open(tr + '.gz', 'wb') as g:
            shutil.copyfileobj(f, g)
        files.append(tr + '.gz')
    failed = bool(res.get('error')) or not info or not meta.get('title')
    item = {'autopilot': 1, 'kind': 'short', 'id': run['id'], 'channel': a.channel, 'channel_name': ch['name'],
            'youtube_channel': ch['youtube_id'],
            'status': 'failed' if failed else 'review', 'created': run['created'],
            'title': meta.get('title') or f"(failed) {ch['name']} {run['id']}", 'description': meta.get('description', ''),
            'tags': meta.get('tags', []), 'pinned_comment': meta.get('pinned_comment', ''), 'template': meta.get('template', ''),
            'summary': meta.get('summary', ''), 'idea': run.get('idea') or meta.get('idea', ''),
            'notes': '; '.join(x for x in [meta.get('notes', ''), *problems, res.get('error', '')] if x),
            'video': info or {}, 'model': res.get('model', ''), 'cost_usd': res.get('cost_usd'), 'turns': res.get('turns'),
            'minutes': res.get('minutes'), 'redo_of': run.get('redo_of', ''), 'request': run.get('note', ''),
            'review_note': '', 'youtube_id': '', 'history': [[run['created'], 'made']]}
    if run.get('role'):
        item.update({'role': run['role'], 'slot': run.get('slot', ''), 'plan': run.get('plan', {})})
    if failed and res.get('result'):
        item['notes'] += ' | Claude said: ' + res['result'][-800:]
    tag = 'ap-' + run['id']
    if a.dry_run:
        print(json.dumps(item, indent=1)[:3000], '\nfiles:', files)
        return
    rel = gh('POST', f'/repos/{REPO}/releases', {'tag_name': tag, 'name': item['title'][:120], 'body': body_of(item),
                                                 'draft': True, 'target_commitish': os.environ.get('GITHUB_SHA', 'main')})
    up = rel['upload_url'].split('{')[0]
    names = {video: 'video.mp4', thumb: 'thumb' + os.path.splitext(thumb or '.png')[1]}
    for f in files:
        name = names.get(f, os.path.basename(f))
        ctype = {'.mp4': 'video/mp4', '.png': 'image/png', '.jpg': 'image/jpeg', '.gz': 'application/gzip'}.get(os.path.splitext(f)[1], 'application/octet-stream')
        gh('POST', up + '?name=' + urllib.parse.quote(name), raw=open(f, 'rb').read(), ctype=ctype)
    if run.get('redo_of'):
        old = next((r for r in releases(120) if r.get('tag_name') == run['redo_of']), None)
        m = meta_of(old) if old else None
        if m:
            m['status'] = 'redone'
            m.setdefault('history', []).append([now().isoformat(timespec='minutes'), 'redone as ' + tag])
            gh('PATCH', f"/repos/{REPO}/releases/{old['id']}", {'body': body_of(m)})
    print(f"queued {tag}: [{item['status']}] {item['title']}" + (f" ({item['notes'][:200]})" if failed else ''))
    if failed:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('phase', choices=['prep', 'claude', 'post'])
    ap.add_argument('--channel', required=True, choices=sorted(CFG['channels']))
    ap.add_argument('--note', default=os.environ.get('AP_NOTE', ''))
    ap.add_argument('--idea', default=os.environ.get('AP_IDEA', ''))
    ap.add_argument('--redo-of', default=os.environ.get('AP_REDO_OF', ''))
    ap.add_argument('--spec', default=os.environ.get('AP_SPEC', ''), help="one entry of plan.py's matrix")
    ap.add_argument('--batch', default=os.environ.get('AP_BATCH', ''), help="plan.py's overview of the whole batch")
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    {'prep': prep, 'claude': claude, 'post': post}[a.phase](a)


if __name__ == '__main__':
    main()
