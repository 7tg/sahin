#!/usr/bin/env python3
"""Fill the launcher's assets/bundle: what the app carries so it installs Blur on its own.

The bare prefix (tools/make-bare-prefix.py's zip) goes in as bare-prefix-sahin.zip. Every
source without a download address is carried as <sha256>.zip, which is how the launcher
finds it. These are made by this repo or fetched from the build-only release URLs below, and
must match the plan by hash and size. An unrecognized source without a URL is an error.
DXVK's d3d9.dll is not carried for the Amax client:
its d3d9.dll proxy hands off to system32's d3d9.dll, which in the prefix is DXVK already.
Anything else in assets/bundle is moved aside to <launcher>/.local/bundle.old.

  tools/make-bundle.py [--launcher launcher] [--release release] [--downloads downloads]
"""
import argparse, glob, hashlib, json, os, shutil, sys, tempfile, urllib.error, urllib.request, zipfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--launcher', default=os.path.join(R, 'launcher'))
ap.add_argument('--release', default=os.path.join(R, 'release'))
ap.add_argument('--downloads', default=os.path.join(R, 'downloads'))
args = ap.parse_args()
prefix = os.path.join(args.release, 'bare-prefix-sahin.zip')
# The sources this repo makes, by the plan's id: their file in release/.
MADE = {'playstation-prompts': 'playstation-prompts.zip'}
RELEASES = {
    'asi-loader': 'https://github.com/ThirteenAG/Ultimate-ASI-Loader/releases/download/v9.7.4/Ultimate-ASI-Loader.zip',
}


def file_info(path):
    digest = hashlib.sha256()
    size = 0
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def fetch_release(sid, source):
    os.makedirs(args.downloads, exist_ok=True)
    path = os.path.join(args.downloads, source['sha256'] + '.zip')
    expected = (source['sha256'], source['size'])
    if os.path.isfile(path) and file_info(path) == expected:
        return path
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=args.downloads, delete=False) as out:
            temporary = out.name
            with urllib.request.urlopen(RELEASES[sid], timeout=60) as response:
                if not response.geturl().startswith('https://'):
                    sys.exit(f'{sid}: download redirected away from HTTPS')
                size = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > source['size']:
                        sys.exit(f'{sid}: download exceeds the plan size')
                    out.write(chunk)
        if file_info(temporary) != expected:
            sys.exit(f'{sid}: download does not match the plan hash and size')
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
        temporary = None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        sys.exit(f'{sid}: download failed: {error}')
    finally:
        if temporary is not None:
            os.unlink(temporary)
    return path


missing, carried = [], {}
for plan_path in sorted(glob.glob(os.path.join(args.launcher, 'assets', 'plans', '*.json'))):
    for sid, s in sorted(json.load(open(plan_path)).get('sources', {}).items()):
        if s.get('url'):
            continue
        if sid in RELEASES:
            release = fetch_release(sid, s)
            carried[f"{s['sha256']}.zip"] = release
            continue
        if sid not in MADE:
            missing.append(f"{os.path.basename(plan_path)}: {sid} ({s['sha256']})")
            continue
        made = os.path.join(args.release, MADE[sid])
        if not os.path.isfile(made):
            sys.exit(f'no {made}: run tools/build.sh prompts')
        digest, size = file_info(made)
        if (digest, size) != (s['sha256'], s['size']):
            sys.exit(f"{made} is {digest} ({size} bytes) but {os.path.basename(plan_path)} pins "
                     f"{s['sha256']} ({s['size']}): update profile/blur/make-blur-plan.py and the plan")
        carried[f'{digest}.zip'] = made
if missing:
    sys.exit('unrecognized sources without a download address:\n  ' + '\n  '.join(missing))

if not os.path.isfile(prefix):
    sys.exit(f'no bare prefix at {prefix}: run tools/build.sh prefix')
z = zipfile.ZipFile(prefix)
if z.testzip() is not None or 'system.reg' not in z.namelist():
    sys.exit(f'{prefix} is not a bare prefix')
bundle = os.path.join(args.launcher, 'assets', 'bundle')
os.makedirs(bundle, exist_ok=True)
shutil.copyfile(prefix, os.path.join(bundle, 'bare-prefix-sahin.zip'))
print(f"{os.path.getsize(prefix):>12}  bare-prefix-sahin.zip <- {os.path.relpath(prefix, R)}")
for name, made in sorted(carried.items()):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=bundle, delete=False) as out:
            temporary = out.name
            with open(made, 'rb') as source:
                shutil.copyfileobj(source, out)
        os.chmod(temporary, 0o644)
        os.replace(temporary, os.path.join(bundle, name))
        temporary = None
    finally:
        if temporary is not None:
            os.unlink(temporary)
    print(f"{os.path.getsize(made):>12}  {name} <- {os.path.relpath(made, R)}")

aside = os.path.join(args.launcher, '.local', 'bundle.old')
for name in sorted(os.listdir(bundle)):
    if name != 'bare-prefix-sahin.zip' and name not in carried:
        os.makedirs(aside, exist_ok=True)
        os.replace(os.path.join(bundle, name), os.path.join(aside, name))
        print(f'moved aside: {name}')
