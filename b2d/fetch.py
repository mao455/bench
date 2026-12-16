"""Pinned, resumable public downloads. Plan first; --fetch transfers only the manifest."""
import argparse
import os
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import fcntl
import hashlib
import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TASKS = {
    '12': ('12_screwdriver_box_and_hammer', 'multi_ur5_rh56dfx_with_flange', 'act_active'),
    '27': ('27_ball_box_loading', 'multi_ur5_wuji_with_flange', 'act'),
    '34': ('34_fridge_wine_interhand_pour', 'multi_ur5_rh5dg2_with_flange', 'act_active'),
}
REPOS = {'assets': ('Bench2Dex/Assets', 'dataset', 'dex2bench_dataset'),
         'demo': ('Bench2Dex/teleopdata', 'dataset', 'teleopdata'),
         'weights': ('Bench2Dex/policy_ckpt', 'model', 'policy_ckpt')}


def selections(ids):
    for tid in ids:
        scene, robot, act = TASKS[tid]
        yield 'demo', f'dataset/{scene}/replay-generalization', None
        yield 'weights', f'{tid}/{robot}/{act}', ('policy_best.ckpt', 'dataset_stats.pkl')
        if tid == '12':
            yield 'weights', f'{tid}/{robot}/dp/checkpoints', ('bs512_ep300.ckpt',)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(path)


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def destination(root, local, rel):
    base = (root / local).resolve()
    dest = (base / rel).resolve()
    if not dest.is_relative_to(base) or Path(rel).is_absolute():
        raise ValueError(f'Unsafe repository path: {rel}')
    return dest


def retry(fn, attempts=4):
    for n in range(attempts):
        try:
            return fn()
        except Exception as exc:
            if n + 1 == attempts:
                raise
            print(f'Retry {n+1}/{attempts}: {type(exc).__name__}: {exc}', flush=True)
            time.sleep(min(2 ** n, 8))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--tasks', nargs='+', choices=TASKS, default=['12'])
    p.add_argument('--skip-assets', action='store_true')
    p.add_argument('--only', nargs='+', choices=REPOS)
    p.add_argument('--demo-limit', type=int, help='First N main episodes plus matching _1 files and metadata; infrastructure subset only')
    p.add_argument('--asset-prefix', action='append', default=[], help='Explicit staged asset prefix; not a complete Full evaluation asset set')
    p.add_argument('--manifest', type=Path, help='Fetch a previously probed immutable selection, without relisting')
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--reserve-gb', type=float, default=30)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--fetch', action='store_true')
    args = p.parse_args()
    if args.demo_limit is not None and args.demo_limit < 1:
        p.error('--demo-limit must be positive')
    plan = list(selections(dict.fromkeys(args.tasks)))
    if not args.skip_assets:
        plan.insert(0, ('assets', '', None))
    if args.only:
        plan = [x for x in plan if x[0] in args.only]
    for key, folder, whitelist in plan:
        print(REPOS[key][0], folder or '/', whitelist or 'all selected directory files', flush=True)
    if not (args.probe or args.fetch):
        return
    from huggingface_hub import HfApi, hf_hub_download
    # These are public repositories; avoid inherited expired machine credentials.
    api = HfApi(token=False)
    root = args.root.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    with (root / '.fetch.lock').open('a') as guard:
        fcntl.flock(guard, (fcntl.LOCK_SH if args.manifest else fcntl.LOCK_EX))
        lock = root / 'bench2dex_revisions.json'
        pins = json.loads(lock.read_text()) if lock.exists() else {}
        if args.manifest:
            manifest = args.manifest.resolve()
            data = json.loads(manifest.read_text())
            for repo, revision in data['revisions'].items():
                if repo in pins and pins[repo] != revision:
                    raise ValueError(f'Revision conflict for {repo}')
            pins.update(data['revisions'])
            queue = data['files']
        else:
            queue = []
            for key, folder, whitelist in plan:
                repo, kind, local = REPOS[key]
                if repo not in pins:
                    pins[repo] = retry(lambda: api.repo_info(repo_id=repo, repo_type=kind)).sha
                    write_json(lock, pins)
                rev = pins[repo]
                cache = root / 'manifests' / (hashlib.sha256(f'{repo}:{rev}:{folder}'.encode()).hexdigest() + '.json')
                if cache.exists():
                    entries = json.loads(cache.read_text())
                else:
                    listing = retry(lambda: list(api.list_repo_tree(repo_id=repo, repo_type=kind,
                        path_in_repo=folder or None, recursive=True, revision=rev)))
                    entries = []
                    for item in listing:
                        if hasattr(item, 'size'):
                            lfs = getattr(item, 'lfs', None)
                            digest = (lfs.get('sha256') if isinstance(lfs, dict) else getattr(lfs, 'sha256', None)) if lfs else None
                            entries.append({'path':item.path, 'size':item.size, 'sha256':digest})
                    write_json(cache, entries)
                selected = [x for x in entries if not whitelist or x['path'] in {f'{folder}/{n}' for n in whitelist}]
                if key == 'assets' and args.asset_prefix:
                    selected = [x for x in selected if any(x['path'].startswith(pre.rstrip('/')+'/') for pre in args.asset_prefix)]
                if key == 'demo' and args.demo_limit:
                    mains = sorted(x['path'] for x in selected if x['path'].endswith('.hdf5') and not x['path'].endswith('_1.hdf5'))[:args.demo_limit]
                    allowed = set(mains) | {x[:-5]+'_1.hdf5' for x in mains}
                    selected = [x for x in selected if not x['path'].endswith('.hdf5') or x['path'] in allowed]
                got = {Path(x['path']).name for x in selected}
                if not got or (whitelist and set(whitelist)-got) or (key == 'demo' and not any(n.endswith('.hdf5') for n in got)):
                    raise RuntimeError(f'Pinned upstream selection missing: {repo}/{folder}')
                for item in selected:
                    rel = item['path']
                    if folder and not rel.startswith(folder+'/'):
                        raise ValueError(f'Unexpected repo entry: {rel}')
                    destination(root,local,rel)
                    queue.append([repo,kind,local,rel,item['size'],item['sha256']])
                print(f'Listed {repo}/{folder}: {len(selected)} files', flush=True)
            suffix = '_'.join(args.tasks) + ('_'+'_'.join(args.only) if args.only else '') + (f'_sample{args.demo_limit}' if args.demo_limit else '') + ('_assets_subset' if args.asset_prefix else '')
            manifest = root / f'selection_{suffix}.json'
            write_json(manifest, {'revisions':pins, 'files':queue, 'demo_limit':args.demo_limit,'asset_prefix':args.asset_prefix})
        if not args.manifest:
            write_json(lock,pins)
        queue = [row + [None] if len(row)==5 else row for row in queue]
        needed = sum(n for _,_,local,rel,n,_ in queue if not destination(root,local,rel).is_file() or destination(root,local,rel).stat().st_size != n)
        free = shutil.disk_usage(root).free
        print(f'Selected {len(queue)} files, {needed/1e9:.3f} GB missing; {free/1e9:.1f} GB free; manifest={manifest}',flush=True)
        if not args.fetch:
            return
        if needed + args.reserve_gb*1e9 > free:
            raise RuntimeError('Insufficient storage including reserve; stage fewer files without deleting old experiments')
        ledger = root / 'downloads.jsonl'
        def transfer(row):
            repo,kind,local,rel,size,expected = row
            f = destination(root,local,rel)
            valid = f.is_file() and f.stat().st_size == size
            if valid and expected:
                valid = sha256(f) == expected
            if not valid:
                path = retry(lambda: hf_hub_download(repo_id=repo,repo_type=kind,filename=rel,
                    revision=pins[repo],local_dir=root/local,token=False,force_download=f.is_file()))
                f = Path(path)
            if f.stat().st_size != size:
                raise IOError(f'Size mismatch: {rel}')
            digest = sha256(f)
            if expected and digest != expected:
                raise IOError(f'SHA256 mismatch: {rel}')
            return {'repo':repo,'revision':pins[repo],'path':rel,'bytes':size,'sha256':digest}
        if not 1 <= args.workers <= 16:
            raise ValueError('Use 1..16 download workers')
        with ThreadPoolExecutor(max_workers=args.workers) as pool, ledger.open('a') as out:
            for result in pool.map(transfer, queue):
                out.write(json.dumps(result)+'\n');out.flush()
                print(f"VERIFIED {result['path']} ({result['bytes']} bytes)",flush=True)
        print(f'Downloaded and verified {manifest}',flush=True)


if __name__ == '__main__':
    main()
