#!/usr/bin/env python3
"""Autopilot's morning report: yesterday's numbers for each channel from the ytracker recorder, what did well, and
ideas for the next Shorts (the make job follows the first unused idea). Saved as a draft release `ap-report-<date>`,
which only people with write access to this repo can see.

  python autopilot/report.py              GH_TOKEN (writes the report), ANTHROPIC_API_KEY (the ideas; numbers only without it)
  python autopilot/report.py --dry-run    prints the report instead of saving it
"""
import argparse, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import CFG, REPO, fetch_json, gh, meta_of, now, queue, releases

HERE = os.path.dirname(os.path.abspath(__file__))


def interp(points, x):
    """points: [[secs_since_publish, views], ...] sorted; views at x seconds after publishing."""
    if not points or x <= points[0][0]:
        return points[0][1] if points else 0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)
    return points[-1][1]


def channel_stats(key, ch):
    base = CFG['ytracker'].rstrip('/') + '/'
    d = fetch_json(base + f"data/{ch['youtube_id']}.json")
    lst = next((c for c in fetch_json(base + 'channels.json')['channels'] if c['id'] == ch['youtube_id']), {})
    st = lst.get('stats', {})
    t_now = d.get('latest', {}).get('t') or int(time.time() * 1000)
    views, subs = st.get('views') or d['latest'].get('total'), st.get('subs') or d['latest'].get('subs')
    b, p = st.get('base') or [], st.get('prev') or []
    day = views - b[1] if len(b) > 1 else None
    day_before = b[1] - p[1] if len(b) > 1 and len(p) > 1 else None
    subs_day = subs - b[2] if len(b) > 2 and subs is not None else None
    vids = []
    for v in d['latest'].get('videos', []):
        vid, title, _, pub = v[:4]
        total = v[5] if len(v) > 5 else None
        if total is None or not pub:
            continue
        age = (t_now - pub) / 1000
        hist = d.get('vh', {}).get(vid)
        gain = total - interp(hist, age - 86400) if hist and age > 86400 else (total if age <= 86400 else None)
        vids.append({'title': title, 'age_h': round(age / 3600, 1), 'views': total, 'views_24h': round(gain) if gain is not None else None})
    recent = sorted(vids, key=lambda v: v['age_h'])[:12]
    hot = sorted([v for v in vids if v['views_24h']], key=lambda v: -v['views_24h'])[:6]
    return {'channel': ch['name'], 'views': views, 'subs': subs, 'views_24h': day, 'views_day_before': day_before,
            'subs_24h': subs_day, 'top_24h': hot, 'recent': recent}


def numbers_md(s):
    def n(x):
        return '–' if x is None else f'{x:,}'
    lines = [f"### {s['channel']}",
             f"**{n(s['views_24h'])} views** in the last 24 h (day before: {n(s['views_day_before'])}) · "
             f"**{'+' if (s['subs_24h'] or 0) >= 0 else ''}{n(s['subs_24h'])} subs** · {n(s['views'])} views, {n(s['subs'])} subs in all", '',
             '| Best in the last 24 h | 24 h | total | age |', '|---|---:|---:|---:|']
    lines += [f"| {v['title']} | {n(v['views_24h'])} | {n(v['views'])} | {v['age_h']:.0f} h |" for v in s['top_24h']]
    return '\n'.join(lines)


def ask_claude(stats, recent_items):
    key = os.environ.get('ANTHROPIC_API_KEY')
    if not key:
        return None, 'no ANTHROPIC_API_KEY secret, so numbers only'
    briefs = {k: open(os.path.join(HERE, c['brief'])).read() for k, c in CFG['channels'].items()}
    prompt = (
        "You run two YouTube Shorts channels for their two owners. Here are yesterday's numbers (JSON), the channels' "
        "briefs (what each channel makes and its rules), and what Autopilot made recently with the owners' verdicts.\n\n"
        f"NUMBERS:\n{json.dumps(stats, ensure_ascii=False)}\n\nBRIEFS:\n" +
        '\n\n'.join(f'[{k}]\n{b}' for k, b in briefs.items()) +
        f"\n\nRECENT AUTOPILOT ITEMS:\n{json.dumps(recent_items, ensure_ascii=False)}\n\n"
        "Write the morning report in Markdown, short and plain, with no greeting:\n"
        "1. '## What worked': 2-4 bullets on what drove views, citing titles and numbers.\n"
        "2. '## Ideas': for each channel, 5 concrete ideas for the next Shorts, best first. Each is one line naming the "
        "template or format and what is new about it, buildable with the channel's templates and rules, and different "
        "from the recent uploads.\n"
        "Then, last, a fenced ```json block: {\"ideas\": {\"marble-pop\": [...], \"bricksplained\": [...]}} with the same "
        "ideas as plain strings.")
    body = {'model': os.environ.get('AP_REPORT_MODEL') or CFG['models']['report'], 'max_tokens': 3000,
            'messages': [{'role': 'user', 'content': prompt}]}
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=json.dumps(body).encode(), method='POST',
                                 headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as e:
        return None, f'Claude API {e.code}: {e.read()[:200]!r}'
    text = ''.join(b.get('text', '') for b in out.get('content', []) if b.get('type') == 'text')
    return text, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    date = now().strftime('%Y-%m-%d')
    stats, errs = {}, []
    for k, ch in CFG['channels'].items():
        try:
            stats[k] = channel_stats(k, ch)
        except Exception as e:
            errs.append(f"{ch['name']}: ytracker data unavailable ({e})")
    recent, rels = [], []
    if not a.dry_run:
        rels = releases(120)
        for r in rels:
            m = meta_of(r) if r.get('draft') else None
            if m and m.get('kind') == 'short':
                recent.append({k: m.get(k) for k in ('channel', 'status', 'title', 'template', 'summary', 'review_note')})
    text, err = ask_claude(stats, recent[:16]) if stats else (None, 'no numbers')
    ideas = {}
    if text:
        m = re.search(r'```json\s*(\{.*?\})\s*```', text, re.S)
        if m:
            try:
                ideas = json.loads(m.group(1)).get('ideas', {})
            except Exception:
                pass
            text = text[:m.start()].rstrip()
    md = [f'# Morning report, {date}', ''] + [numbers_md(s) + '\n' for s in stats.values()]
    md += [text] if text else []
    md += [f'_{e}_' for e in errs + ([err] if err else [])]
    report = '\n'.join(md)
    meta = {'autopilot': 1, 'kind': 'report', 'id': 'report-' + date, 'status': 'report', 'created': now().isoformat(timespec='minutes'),
            'title': f'Morning report {date}', 'summary': ', '.join(f"{s['channel']}: {s['views_24h'] or 0:,} views in 24 h" for s in stats.values()),
            'ideas': ideas, 'stats': stats}
    if a.dry_run:
        print(report, '\n\nideas:', json.dumps(ideas, indent=1))
        return
    body = report + '\n\n<!--autopilot\n' + json.dumps(meta, ensure_ascii=False) + '\n-->'
    old = next((r for r, m in queue(rels) if m.get('kind') == 'report' and m.get('id') == 'report-' + date), None)
    if old:
        gh('PATCH', f"/repos/{REPO}/releases/{old['id']}", {'tag_name': 'ap-report-' + date, 'body': body})
    else:
        gh('POST', f'/repos/{REPO}/releases', {'tag_name': 'ap-report-' + date, 'name': meta['title'], 'body': body, 'draft': True,
                                               'target_commitish': os.environ.get('GITHUB_SHA', 'main')})
    print(f"report {date} saved: {meta['summary']}; {sum(len(v) for v in ideas.values())} ideas" + (f' ({err})' if err else ''))


if __name__ == '__main__':
    main()
