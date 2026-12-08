"""Downloads the Minecraft client jar, its asset index and the sound files from Mojang's own servers, the way the
launcher does, so the Bricksplained Shorts can be made on a machine that doesn't have GJ's game files (GitHub Actions).
Nothing it downloads is committed: everything goes to --out.

  python get_minecraft.py [--version 26.3] [--out DIR]

Writes DIR/client.jar, DIR/index.json and DIR/objects/<hh>/<hash> (every sound except music and records), then prints
MC_JAR=..., MC_INDEX=... and MC_OBJECTS=... lines (append them to $GITHUB_ENV). Each Short's get_assets.py takes them:
  python get_assets.py --jar "$MC_JAR" --index "$MC_INDEX" --objects "$MC_OBJECTS"
"""
import argparse, concurrent.futures as cf, hashlib, json, os, sys, time, urllib.request

MANIFEST = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
OBJECTS = 'https://resources.download.minecraft.net/'
SKIP = ('minecraft/sounds/music/', 'minecraft/sounds/records/')


def fetch(url, tries=5):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'props-autopilot'}), timeout=60) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(1 + 2 * k)


def save(url, path, sha1=None):
    if os.path.exists(path) and (not sha1 or hashlib.sha1(open(path, 'rb').read()).hexdigest() == sha1):
        return False
    data = fetch(url)
    if sha1 and hashlib.sha1(data).hexdigest() != sha1:
        raise SystemExit(f'sha1 mismatch for {url}')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path + '.part', 'wb').write(data)
    os.replace(path + '.part', path)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', default=os.environ.get('MC_VERSION', '26.3'), help='a release id, or "latest"')
    ap.add_argument('--out', default=os.path.join(os.environ.get('RUNNER_TEMP', os.path.dirname(os.path.abspath(__file__))), 'mc'))
    a = ap.parse_args()
    man = json.loads(fetch(MANIFEST))
    want = man['latest']['release'] if a.version == 'latest' else a.version
    entry = next((v for v in man['versions'] if v['id'] == want), None)
    if entry is None:
        print(f'version {want} not on Mojang\'s list; using the latest release {man["latest"]["release"]}', file=sys.stderr)
        entry = next(v for v in man['versions'] if v['id'] == man['latest']['release'])
    ver = json.loads(fetch(entry['url']))
    out = os.path.abspath(a.out)
    jar, index, objects = os.path.join(out, 'client.jar'), os.path.join(out, 'index.json'), os.path.join(out, 'objects')
    save(ver['downloads']['client']['url'], jar, ver['downloads']['client']['sha1'])
    save(ver['assetIndex']['url'], index, ver['assetIndex']['sha1'])
    objs = json.load(open(index))['objects']
    todo = [(k, v['hash']) for k, v in objs.items() if k.startswith('minecraft/sounds/') and not k.startswith(SKIP)]
    t0 = time.time()
    with cf.ThreadPoolExecutor(24) as ex:
        list(ex.map(lambda kv: save(OBJECTS + kv[1][:2] + '/' + kv[1], os.path.join(objects, kv[1][:2], kv[1]), kv[1]), todo))
    print(f'Minecraft {ver["id"]}: client.jar, asset index {ver["assetIndex"]["id"]}, {len(todo)} sounds in {time.time() - t0:.0f} s',
          file=sys.stderr)
    print(f'MC_JAR={jar}\nMC_INDEX={index}\nMC_OBJECTS={objects}\nMC_VERSION_USED={ver["id"]}')


if __name__ == '__main__':
    main()
