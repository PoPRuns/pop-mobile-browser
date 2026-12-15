#!/usr/bin/env python3
"""Run the OTA regression against a compiled FreeJ2ME-Web JAR (no game files needed)."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jar', type=Path)
    parser.add_argument('--renderer', type=Path,
                        help='Also render synthetic MIDI with this libmidi directory (requires Node.js)')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    jar = args.jar.resolve(strict=True)
    javac = shutil.which('javac')
    if not javac:
        raise SystemExit('JDK required')
    java = Path(javac).resolve().with_name('java')
    with tempfile.TemporaryDirectory(prefix='nokia-ota-test-') as tmp:
        tmp = Path(tmp)
        classes = tmp / 'classes'
        classes.mkdir()
        fixture = tmp / 'synthetic.mid'
        sources = sorted(root.rglob('*.java'))
        subprocess.run([javac, '-source', '8', '-target', '8', '-cp', str(jar),
                        '-d', str(classes), *map(str, sources)], check=True)
        # Test-only bridge doubles override native methods, but the runtime's
        # Sound, BasePlayer and PlayerEventHandler are used unchanged.
        subprocess.run([str(java), '-Xverify:all', '-cp', os.pathsep.join(map(str, (classes, jar))),
                        'com.nokia.mid.sound.NokiaOtaTest', str(fixture)], check=True)
        if args.renderer:
            subprocess.run(['node', str(root / 'render.cjs'),
                            str(args.renderer.resolve(strict=True)), str(fixture)], check=True)


if __name__ == '__main__':
    main()
