#!/usr/bin/env python3
"""Rebuild the pinned PoP Java runtime, verify compatibility, then refresh metadata."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

UPSTREAM = 'https://github.com/zb3/freej2me-web.git'
REV = 'c19416e75cbc15f9a27f7e967ee81cb108761e30'
PATCH_NAME = 'pop-mobile-compat.patch'
ORIGINAL = '96x65 96x96 104x80 128x128 132x176 128x160 176x208 176x220 208x208 240x320 320x240 240x400 352x416 360x640 640x360 480x800 800x480'.split()
ADDED = '130x130 220x176 240x432 320x480 360x385 400x240 480x640'.split()


def run(*args, cwd, capture=False):
    return subprocess.run([str(x) for x in args], cwd=cwd, check=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def browser_presets(root):
    js = (root / 'assets/app.js').read_text(encoding='utf-8')
    match = re.search(r'  const SCREEN_PRESETS = Object.freeze\([\s\S]*?(?=  const jarLibrary)', js)
    if not match:
        raise ValueError('Could not locate browser SCREEN_PRESETS')
    result = [f'{w}x{h}' for w, h in re.findall(r'\[(\d+),(\d+)\]', match.group())]
    if len(result) != len(set(result)) or set(result) != set(ORIGINAL + ADDED):
        raise ValueError('Browser preset list differs from the existing 24 presets; review before rebuilding')
    return result


def apply(build, patch):
    args = ('git', '-c', 'core.whitespace=cr-at-eol', 'apply', '--ignore-space-change')
    run(*args, '--check', patch, cwd=build)
    run(*args, patch, cwd=build)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.repo.resolve()
    vendor = root / 'vendor/freej2me-web/web'
    patch_dir = vendor / 'source-patches'
    expected = {PATCH_NAME}
    actual = {p.name for p in patch_dir.glob('*.patch')}
    if actual != expected:
        raise ValueError(f'Source patch list changed: missing={expected-actual}, extra={actual-expected}. Review PATCH_NAME.')
    presets = browser_presets(root)
    metadata = root / 'tools/update_emulator_metadata.py'
    if not metadata.is_file():
        raise FileNotFoundError(metadata)
    with tempfile.TemporaryDirectory(prefix='pop-emulator-') as tmp:
        temp = Path(tmp)
        build = temp / 'upstream'
        run('git', 'clone', '--config', 'core.autocrlf=false', UPSTREAM, build, cwd=temp)
        run('git', 'checkout', '--detach', REV, cwd=build)
        print('Applying ' + PATCH_NAME + '...', flush=True)
        apply(build, patch_dir / PATCH_NAME)
        shutil.rmtree(build / 'build/classes', ignore_errors=True)
        jar = build / 'web/freej2me-web.jar'
        jar.unlink(missing_ok=True)
        run('ant', '-Dant.build.javac.source=1.8', cwd=build)
        verify = temp / 'verify'
        verify.mkdir()
        run('javac', '-cp', jar, '-d', verify, root / 'tests/DisplaySizesTest.java', cwd=build)
        result = run('java', '-Xverify:all', '-cp', os.pathsep.join(map(str, (verify, jar))),
                     'DisplaySizesTest', cwd=build, capture=True).decode().splitlines()
        if result != presets:
            raise ValueError(f'Native menu mismatch: {result!r} != {presets!r}')
        print(f'All {len(presets)} native resolutions verified.', flush=True)
        run(sys.executable, root / 'tests/nokia-ota/run.py', jar, cwd=build)
        # Do not publish a changed JAR until the build and regression checks succeed.
        targets = [vendor / 'freej2me-web.jar', root / 'docs/EMULATOR_SOURCE.md', root / 'sw-jar.js']
        backups = {p: p.read_bytes() for p in targets}
        try:
            shutil.copyfile(jar, targets[0])
            run(sys.executable, metadata, cwd=root)
        except BaseException:
            for path, data in backups.items():
                path.write_bytes(data)
            raise
    print('Emulator rebuilt and metadata updated. Run the full repository tests before committing.')


if __name__ == '__main__':
    main()
