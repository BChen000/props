#!/usr/bin/env python3
"""Plans one Autopilot run: which Shorts to make, and for Marble Pop's batches what each Short changes.

Morning (6:07 am New York): a batch of Marble Pop Shorts and one Bricksplained Short. Evening (6:07 pm): a batch of
Marble Pop Shorts. The batch's mix (staircase variations, repeats of popular formats, a new explainer) and the
settings each staircase Short varies are in config.json under the channel's "batch", "popular", "learn" and "stairs".
A click on Make in Nova makes one Short: a staircase variation for Marble Pop, or the channel's usual free choice.

  python autopilot/plan.py             GH_TOKEN: reads the queue, saves the plan's history, tidies old items
  python autopilot/plan.py --dry-run   prints the plan without writing anything

Writes `matrix` (the make jobs), `count` and `batch` (a short overview every job sees) to $GITHUB_OUTPUT.
"""
import argparse, collections, json, os, random, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import CFG, REPO, gh, meta_of, now, queue, releases, save_item, tag_of

HISTORY_TAG = 'ap-history'
KNOBS = ['song', 'tiles', 'tile_size', 'tile_shape', 'tile_color', 'orientation', 'camera', 'marbles']


def pick(values, used, k, rng, prefer=()):
    """k different values, the least used first; among equally used ones `prefer` first, then at random."""
    pool = list(values)
    rng.shuffle(pool)
    pool.sort(key=lambda v: (used.get(str(v), 0), v not in prefer))
    out = pool[:k]
    while len(out) < k:
        out.append(rng.choice(values))
    return out


def stairs_specs(n, hist, rng, month, st):
    used = {k: collections.Counter(str(h.get(k)) for h in hist if h.get('role') == 'stairs') for k in KNOBS}
    xmas = st.get('christmas_songs', []) if month in (11, 12) else []
    cols = {}
    for k in KNOBS:
        vals = xmas + st['songs'] if k == 'song' else st[k]
        cols[k] = pick(list(dict.fromkeys(vals)), used[k], n, rng, prefer=set(xmas) if k == 'song' else ())
    return [{k: cols[k][i] for k in KNOBS} for i in range(n)]


def stairs_text(s):
    return '\n'.join([
        'Make a **staircase marble music Short** with this mix. Every one of these settings is the owners\' choice for this '
        'Short, and the other staircase Shorts in this batch each have a different value for every one of them:',
        f"- Song: **{s['song']}** (public domain; one note per tile hit, melody first, then harmony as the rounds grow)",
        f"- Number of tiles: **{s['tiles']}**",
        f"- Tile size: **{s['tile_size']}**",
        f"- Tile shape: **{s['tile_shape']}**",
        f"- Tile colour: **{s['tile_color']}**",
        f"- Orientation: **{s['orientation']}**",
        f"- Camera angle: **{s['camera']}**",
        f"- Marbles: **{s['marbles']}**",
        'Build it from the closest staircase template: `marble-stair-designs` (a new design is one module in its `designs/`, '
        'which is the easiest place for a new tile shape, size, count or layout), `marble-twin-stairs`, `marble-triple-stairs` '
        'or `marble-stairs-song`. Copy the template into your work folder and change it there. Every setting above has to be '
        'visible in the finished Short: a new song on an existing staircase is a copy, and the owners reject copies. '
        'It must still look great on a phone: the stairs fill most of the frame, you can see each step\'s drop and the '
        'marbles hopping down it, the marbles are big and easy to follow (at least about 40 px across in the 1080-wide '
        'frame, the size of the earlier staircase Shorts), and the tiles stand out boldly from the background. If a '
        'setting fights that, keep it but frame or size it so the video still reads, and say so in `notes`. If one truly can\'t be done well in the time, get as close as you can, keep the rest '
        'exact, and say which one and why in `notes`.'])


def popular_specs(n, hist, rng, ch):
    recent = [h.get('template') for h in hist if h.get('role') == 'popular'][-2 * n:]
    used = collections.Counter(h.get('template') for h in hist if h.get('role') == 'popular')
    order = sorted(ch['popular'], key=lambda t: (t in recent, used.get(t, 0) // 3, ch['popular'].index(t)))
    return [{'template': t} for t in order[:n]]


def popular_text(s, idea_no):
    return '\n'.join([
        f"Make a new Short in the format of **`{s['template']}`**, one of the channel's formats that has done well. Viewers "
        'liked it, so keep the game, but it must not look like a copy of an earlier one: change at least two things a '
        'viewer sees at a glance (the set\'s colours and materials, its layout, the number of marbles, the camera), on top '
        'of a new seed or song. Check the earlier items in the context and the template\'s preview, and don\'t repeat one.',
        f"If idea {idea_no} in the morning report's list below fits this format, use it." if idea_no else ''])


def learn_specs(n, hist, rng, ch):
    used = collections.Counter(h.get('topic') for h in hist if h.get('role') == 'learn')
    return [{'topic': t} for t in pick(ch['learn']['topics'], used, n, rng)]


def learn_text(s):
    return '\n'.join([
        f"Make a **new educational explainer with no words**: **{s['topic']}**, shown with marbles.",
        'Start from the closest explainer: ' + ', '.join(f'`{t}`' for t in CFG['channels']['marble-pop']['learn']['templates']) +
        ' (counting and shapes, physics, music). Copy it into your work folder and build the new topic there; the '
        'repo already has those three topics, so this one must be new. The idea has to be obvious from the picture '
        'alone: marbles that move into place, glows, colours and sound do the explaining (no words, numbers or symbols on '
        'screen). Use real physics where it applies. 25–60 s. Give it a title a curious kid would click.'])


def label(e):
    return f"{e['channel']} {e['slot']}/{e['of']} {e['role']}".strip() if e.get('of') else f"{e['channel']} {e['role'] or 'one'}"


def load_history(dry):
    rels = releases(200)
    items = queue(rels)
    hists = sorted([(r, m) for r, m in items if m.get('kind') == 'history'], key=lambda x: x[0]['id'])
    hist_rel = hists[-1][0] if hists else None
    hist, seen = [], set()
    for r, m in hists:          # older copies (made while tags were being lost) are merged in, then tidied away
        for h in m.get('plans', []):
            if (h.get('batch'), h.get('slot')) not in seen:
                seen.add((h.get('batch'), h.get('slot')))
                hist.append(h)
    for r, m in items:
        p = m.get('plan') if m.get('kind') == 'short' else None
        if p and (p.get('batch'), p.get('slot')) not in seen:
            seen.add((p.get('batch'), p.get('slot')))
            hist.append(p)
    hist.sort(key=lambda h: (h.get('batch', ''), h.get('slot', '')))
    return rels, items, hist_rel, hist


def age_h(stamp):
    try:
        t = time.mktime(time.strptime(stamp[:16].replace(' ', 'T'), '%Y-%m-%dT%H:%M'))
        return (time.time() - t) / 3600
    except Exception:
        return 0


def tidy(rels, items, hist_rel, dry):
    """Keeps the queue healthy. Old finished items go (uploaded, rejected, redone, failed and removed ones after 4
    days, reports after 7); only the newest settings and history entries stay; items whose tag GitHub lost get it
    back; and an upload that never finished (its Mac went away mid-upload) goes back to review after 3 hours. Items
    waiting for review are never deleted."""
    cutoff_item, cutoff_report = time.time() - 4 * 86400, time.time() - 7 * 86400
    gone, kept = [], []
    for kind in ('settings', 'history'):
        same = sorted([r for r, m in items if m.get('kind') == kind], key=lambda r: r['id'])
        gone += [(r, f'extra {kind}') for r in same[:-1]]
    for r, m in items:
        t = time.mktime(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ')) - time.timezone
        if m.get('kind') == 'short' and m.get('status') not in ('review', 'uploading') and t < cutoff_item:
            gone.append((r, m.get('status')))
        elif m.get('kind') == 'report' and t < cutoff_report:
            gone.append((r, 'old report'))
        else:
            kept.append((r, m))
    for r, why in gone:
        print(f"tidy: delete {r['tag_name']} ({why})" + (' [dry run]' if dry else ''))
        if not dry:
            gh('DELETE', f"/repos/{REPO}/releases/{r['id']}")
    gone_ids = {r['id'] for r, _ in gone}
    for r, m in kept:
        if r['id'] in gone_ids:
            continue
        fix = []
        if r.get('tag_name') != tag_of(m):
            fix.append(f"tag {r.get('tag_name')} -> {tag_of(m)}")
        last = (m.get('history') or [['', '']])[-1][0]
        if m.get('kind') == 'short' and m.get('status') == 'uploading' and age_h(last) > float(os.environ.get('AP_STUCK_H', 3)):
            m['status'] = 'review'
            m.pop('claim', None)
            m.setdefault('history', []).append([now().isoformat(timespec='minutes'), "the upload didn't finish; back to review"])
            fix.append('stuck upload back to review')
        if fix:
            print(f"tidy: {m.get('id')}: " + '; '.join(fix) + (' [dry run]' if dry else ''))
            if not dry:
                save_item(r, m)


def making(items):
    """The owners' "Make on schedule" switches (Nova: Autopilot > Settings > Making Shorts), from the newest settings
    entry. A channel switched off gets no scheduled Shorts; Make, Redo and ideas from Nova still make one."""
    st = sorted([(r, m) for r, m in items if m.get('kind') == 'settings'], key=lambda x: x[0]['id'])
    on = st[-1][1].get('making') if st else None
    on = on if isinstance(on, dict) else {}
    return {ch: on.get(ch) is not False for ch in CFG['channels']}


def save_history(hist_rel, hist, new, dry):
    plans = (hist + new)[-250:]   # a release body holds at most 125,000 characters
    body = ("Autopilot's plan history: what each batch Short changed, so the next batches vary.\n\n<!--autopilot\n" +
            json.dumps({'autopilot': 1, 'kind': 'history', 'plans': plans}, ensure_ascii=False) + '\n-->')
    if dry:
        print(f'history: {len(plans)} plans [dry run]')
    elif hist_rel:
        gh('PATCH', f"/repos/{REPO}/releases/{hist_rel['id']}", {'tag_name': HISTORY_TAG, 'body': body})
    else:
        gh('POST', f'/repos/{REPO}/releases', {'tag_name': HISTORY_TAG, 'name': 'Autopilot plan history', 'draft': True, 'body': body})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--event', default=os.environ.get('AP_EVENT', 'workflow_dispatch'))
    ap.add_argument('--job', default=os.environ.get('AP_JOB', ''), help='the workflow input: all, report or a channel')
    ap.add_argument('--when', default=os.environ.get('AP_WHEN', ''), help='morning or evening (default: the hour in New York)')
    ap.add_argument('--tidy-only', action='store_true', help='only tidy the queue')
    a = ap.parse_args()
    note, idea, redo = (os.environ.get(k, '') for k in ('AP_NOTE', 'AP_IDEA', 'AP_REDO_OF'))
    t = now()
    when = a.when or ('morning' if t.hour < 12 else 'evening')
    batch_id = t.strftime('%Y%m%d-%H%M')
    rng = random.Random(batch_id)
    rels, items, hist_rel, hist = load_history(a.dry_run)
    if a.tidy_only:
        save_history(hist_rel, hist, [], a.dry_run)
        return tidy(rels, items, hist_rel, a.dry_run)
    mp = CFG['channels']['marble-pop']
    songs = mp['stairs'].get('christmas_songs', []) + mp['stairs']['songs']
    for r, m in items:   # Shorts made before plans existed still count against their song
        if m.get('kind') == 'short' and m.get('channel') == 'marble-pop' and not m.get('plan'):
            t_ = re.sub(r'[^a-z ]', '', (m.get('title') or '').lower())
            hit = next((x for x in songs if re.sub(r'[^a-z ]', '', x.lower()) in t_), None)
            if hit:
                hist.append({'role': 'stairs', 'song': hit})

    entries = []
    sched, mk = a.event == 'schedule', making(items)
    for ch, on in mk.items():
        if sched and not on:
            print(f'{ch}: switched off in Nova (Making Shorts), so nothing is made for it on the schedule')
    if sched or a.job in ('all', ''):
        if not sched or mk['marble-pop']:
            roles = [r for r, n in mp['batch'] for _ in range(n)]
            specs = {'stairs': iter(stairs_specs(roles.count('stairs'), hist, rng, t.month, mp['stairs'])),
                     'popular': iter(popular_specs(roles.count('popular'), hist, rng, mp)),
                     'learn': iter(learn_specs(roles.count('learn'), hist, rng, mp))}
            idea_no = 0
            for i, role in enumerate(roles, 1):
                s = dict(next(specs[role]), role=role, batch=batch_id, slot=str(i))
                if role == 'stairs':
                    text, one = stairs_text(s), f"{s['song']} · {s['tiles']} {s['tile_shape']} tiles · {s['orientation']} · {s['camera']}"
                elif role == 'popular':
                    idea_no += 1
                    text, one = popular_text(s, idea_no), f"repeat of {s['template']}"
                else:
                    idea_no += 1
                    text, one = learn_text(s), f"explainer: {s['topic']}"
                entries.append({'channel': 'marble-pop', 'slot': str(i), 'of': str(len(roles)), 'role': role, 'idea': one,
                                'text': text, 'plan': s})
        if (sched and when == 'morning' and mk['bricksplained']) or a.job == 'all':
            entries.append({'channel': 'bricksplained', 'slot': '', 'of': '', 'role': '', 'idea': '', 'text': '', 'plan': {}})
    elif a.job == 'marble-pop' and not (note or idea or redo):
        s = dict(stairs_specs(1, hist, rng, t.month, mp['stairs'])[0], role='stairs', batch=batch_id, slot='')
        entries.append({'channel': 'marble-pop', 'slot': '', 'of': '', 'role': 'stairs', 'text': stairs_text(s), 'plan': s,
                        'idea': f"{s['song']} · {s['tiles']} {s['tile_shape']} tiles · {s['orientation']} · {s['camera']}"})
    elif a.job in CFG['channels']:
        entries.append({'channel': a.job, 'slot': '', 'of': '', 'role': '', 'idea': '', 'text': '', 'plan': {}})

    overview = '\n'.join(f"- Short {e['slot']}: {e['idea']}" for e in entries if e['channel'] == 'marble-pop' and e['slot'])
    matrix = {'include': [{'key': f"{e['channel']}-{e['slot'] or 'one'}", 'label': label(e), 'channel': e['channel'],
                           'spec': json.dumps({k: e[k] for k in ('slot', 'of', 'role', 'idea', 'text', 'plan')}, ensure_ascii=False)}
                          for e in entries]}
    if not entries:   # a matrix can't be empty; the make job is skipped anyway (count is 0)
        matrix = {'include': [{'key': 'none', 'label': 'nothing to make', 'channel': 'none', 'spec': '{}'}]}
    new = [e['plan'] for e in entries if e['plan']]
    print(f"{when} plan {batch_id}: {len(entries)} Short{'' if len(entries) == 1 else 's'}")
    for e in entries:
        print(f"  {label(e)}: {e['idea'] or '(free choice)'}")
    if a.dry_run:
        print('\n' + (entries[0]['text'] if entries and entries[0]['text'] else ''))
    tidy(rels, items, hist_rel, a.dry_run)
    if new:
        save_history(hist_rel, hist, new, a.dry_run)
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as f:
            f.write(f"matrix={json.dumps(matrix, ensure_ascii=False)}\ncount={len(entries)}\n")
            f.write('batch<<AP_EOF\n' + (overview or '-') + '\nAP_EOF\n')


if __name__ == '__main__':
    main()
