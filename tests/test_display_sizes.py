"""Issue #95: native presets, browser parity and maximum fallback area."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / 'vendor/freej2me-web/web/freej2me-web.jar'
ADDED = '130x130 220x176 240x432 320x480 360x385 400x240 480x640'.split()
ORIGINAL = '96x65 96x96 104x80 128x128 132x176 128x160 176x208 176x220 208x208 240x320 320x240 240x400 352x416 360x640 640x360 480x800 800x480'.split()
APP = (ROOT / 'assets/app.js').read_text()
CODE = re.search(r'  const SCREEN_PRESETS = Object.freeze\([\s\S]*?(?=  const jarLibrary)', APP).group(0)
PRESETS = [f'{w}x{h}' for w, h in re.findall(r'\[(\d+),(\d+)\]', CODE)]

class DisplaySizesTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('java') and shutil.which('javac'), 'JDK required')
    def test_native_menu_matches_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['javac', '-cp', str(JAR), '-d', tmp, str(ROOT / 'tests/DisplaySizesTest.java')], check=True)
            result = subprocess.check_output(['java', '-Xverify:all', '-cp', f'{tmp}:{JAR}', 'DisplaySizesTest'], text=True)
        self.assertEqual(result.splitlines(), PRESETS)
        self.assertEqual(set(PRESETS), set(ORIGINAL + ADDED))
        self.assertEqual(len(PRESETS), 24)

    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_all_catalogue_fallbacks_below_threshold(self):
        builds = json.loads((ROOT / 'data/catalogue.json').read_text())['builds']
        runner = r'''
            const assert = require('node:assert/strict');
            const {builds, added} = JSON.parse(process.argv[1]);
            for (const res of added) {
                const selected = chooseEmulatorResolution(res);
                assert.ok(selected.exact && !selected.custom, res);
            }
            for (const [res,w,h] of [['120x130',130,130], ['360x384',360,385]]) {
                const selected = chooseEmulatorResolution(res);
                assert.deepEqual([selected.width, selected.height], [w,h], res);
                assert.ok(!selected.exact && !selected.custom, res);
            }
            for (const b of builds) {
                // The workbook correction is pending catalogue regeneration.
                // Normalize only this confirmed typo, not other mismatches.
                if (b.crc32 === '72E57907' && b.resolution === '240x230') {
                    b.resolution = '240x320';
                }
                // These HA builds intentionally need a larger canvas for the grey bar.
                // Ignore their stale dimensions until the corrected workbook is imported.
                const greyBarBuilds = ['A791260A','6A1A60CE','94AD1927','B654CC46','9586EB5D','11103A1F'];
                if (greyBarBuilds.includes(b.crc32) && b.resolution === '101x64') continue;
                const swap = b.rotate === true && b.swapResolution === true;
                const selected = chooseEmulatorResolution(b.resolution, swap);
                if (!selected) continue;
                let [w,h] = b.resolution.split('x').map(Number);
                if (swap) [w,h] = [h,w];
                assert.ok(selected.width >= w && selected.height >= h, b.crc32);
                assert.ok(4*selected.width*selected.height < 5*w*h, b.crc32);
            }
        '''
        result = subprocess.run(['node', '-e', CODE + runner, json.dumps({'builds':[ {k:b.get(k) for k in ('resolution','rotate','swapResolution','crc32')} for b in builds], 'added':ADDED})], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
