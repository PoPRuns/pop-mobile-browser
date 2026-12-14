#!/usr/bin/env python3
"""Rebuild the pinned PoP Java runtime, verify native presets, then refresh metadata."""
import argparse
import difflib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

UPSTREAM = 'https://github.com/zb3/freej2me-web.git'
REV = 'c19416e75cbc15f9a27f7e967ee81cb108761e30'
PATCH_ORDER = ('pop-mobile-compat', 'sensor-lg-compat', 'rotated-pointer', 'display-size-presets')
CONFIG = 'src/org/recompile/freej2me/ConfigScreen.java'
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


def repair_display_patch(source, presets):
    # Match only the size array, regardless of indentation or LF/CRLF.
    pattern = rb'(?m)^([ \t]*)put\("size",\s*new\s+Item\s*\[\s*\]\s*\{[ \t]*\r?\n([\s\S]*?)(?=^[ \t]*\}\);)'
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError('Expected exactly one native size array; refusing to guess')
    match = matches[0]
    body = match[2]
    item = rb'new\s+Item\s*\(\s*"(\d+x\d+)"\s*\)'
    old = [x.decode('ascii') for x in re.findall(item, body)]
    if old != ORIGINAL or re.sub(item, b'', body).strip(b' \t\r\n,'):
        raise ValueError(f'Unexpected original native preset list: {old!r}')
    indent = re.match(rb'[ \t]*', body).group()
    if not indent:
        indent = match[1] + b'    '
    newline = b'\r\n' if b'\r\n' in body else b'\n'
    lines = []
    for i in range(0, len(presets), 4):
        group = presets[i:i+4]
        line = indent + b', '.join(b'new Item("' + x.encode('ascii') + b'")' for x in group)
        if i + len(group) < len(presets):
            line += b','
        lines.append(line + newline)
    modified = source[:match.start(2)] + b''.join(lines) + source[match.end(2):]
    path = CONFIG.encode('ascii')
    patch = b'diff --git a/' + path + b' b/' + path + b'\n' + b''.join(
        difflib.diff_bytes(difflib.unified_diff, source.splitlines(keepends=True),
                           modified.splitlines(keepends=True),
                           fromfile=b'a/' + path, tofile=b'b/' + path, n=3))
    return patch, modified


def apply(build, patch):
    args = ('git', '-c', 'core.whitespace=cr-at-eol', 'apply', '--ignore-space-change')
    run(*args, '--check', patch, cwd=build)
    run(*args, patch, cwd=build)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--repair-display-patch', action='store_true',
                        help='Regenerate the existing display patch against the pinned source')
    args = parser.parse_args()
    root = args.repo.resolve()
    vendor = root / 'vendor/freej2me-web/web'
    patch_dir = vendor / 'source-patches'
    expected = {name + '.patch' for name in PATCH_ORDER}
    actual = {p.name for p in patch_dir.glob('*.patch')}
    if actual != expected:
        raise ValueError(f'Source patch list changed: missing={expected-actual}, extra={actual-expected}. Review PATCH_ORDER.')
    presets = browser_presets(root)
    metadata = root / 'tools/update_emulator_metadata.py'
    if not metadata.is_file():
        raise FileNotFoundError(metadata)
    with tempfile.TemporaryDirectory(prefix='pop-emulator-') as tmp:
        temp = Path(tmp)
        build = temp / 'upstream'
        run('git', 'clone', '--config', 'core.autocrlf=false', UPSTREAM, build, cwd=temp)
        run('git', 'checkout', '--detach', REV, cwd=build)
        repaired = None
        for name in PATCH_ORDER:
            print('Applying ' + name + '...', flush=True)
            patch = patch_dir / (name + '.patch')
            if name == 'display-size-presets' and args.repair_display_patch:
                source = build / CONFIG
                repaired, desired_source = repair_display_patch(source.read_bytes(), presets)
                patch = temp / 'display-size-presets.patch'
                patch.write_bytes(repaired)
                apply(build, patch)
                if source.read_bytes() != desired_source:
                    raise ValueError('Generated patch did not produce the expected native source')
            else:
                apply(build, patch)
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
        # Do not publish a changed JAR or patch until the build and parity check succeed.
        targets = [vendor / 'freej2me-web.jar', root / 'docs/EMULATOR_SOURCE.md', root / 'sw-jar.js']
        if repaired is not None:
            targets.append(patch_dir / 'display-size-presets.patch')
        backups = {p: p.read_bytes() for p in targets}
        try:
            shutil.copyfile(jar, targets[0])
            if repaired is not None:
                targets[-1].write_bytes(repaired)
            run(sys.executable, metadata, cwd=root)
        except BaseException:
            for path, data in backups.items():
                path.write_bytes(data)
            raise
    print('Emulator rebuilt and metadata updated. Run the full repository tests before committing.')


if __name__ == '__main__':
    main()
