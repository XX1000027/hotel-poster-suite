#!/usr/bin/env python3
"""Install a verified suite snapshot without overwriting existing skills."""
from pathlib import Path
import argparse, hashlib, json, shutil, sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.home()/'.agents')
    parser.add_argument('--check', action='store_true', help='Verify repository files only')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent
    manifest = json.loads((repo/'manifest.json').read_text())
    for item in manifest['files']:
        file = repo/item['path']
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != item['sha256']:
            sys.exit('Integrity check failed: '+item['path'])
    if args.check:
        print(f"Verified {len(manifest['files'])} files.")
        return
    root = args.root.expanduser().resolve()
    conflicts = [root/'skills'/name for name in manifest['skills'] if (root/'skills'/name).exists()]
    conflicts += [root/item['path'] for item in manifest['files'] if item['path'].startswith('hooks/') and (root/item['path']).exists()]
    if conflicts:
        sys.exit('Existing files will not be overwritten. Choose --root or back up existing installation:\n'+'\n'.join(map(str,conflicts)))
    text_types = {'.md','.py','.js','.cjs','.mjs','.json','.html','.css','.yaml','.yml','.txt','.svg','.sh'}
    for item in manifest['files']:
        src, dst = repo/item['path'], root/item['path']
        dst.parent.mkdir(parents=True,exist_ok=True)
        if src.suffix in text_types:
            text = src.read_text().replace('/__HOTEL_POSTER_SUITE__/agent',str(root)).replace('/__HOTEL_POSTER_SUITE__/home',str(Path.home()))
            dst.write_text(text)
        else:
            shutil.copy2(src,dst)
    print(f"Installed {len(manifest['skills'])} skills into {root}. See README.md for runtime setup.")

if __name__ == '__main__': main()
