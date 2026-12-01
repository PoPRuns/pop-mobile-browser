"""Issue #41: FPS pacing remains enabled without a visible FPS badge."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FpsBadgeTests(unittest.TestCase):
    def test_build_row_hides_fps_label_but_keeps_other_metadata(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const start = source.indexOf('  function renderJarRow(b) {');
const end = source.indexOf('\n  function handleResultAction(', start);
assert.ok(start !== -1 && end > start, 'Could not find build row renderer');
const renderJarRow = vm.runInNewContext(source.slice(start, end) + '\nrenderJarRow;', {
  state: {expandedBuilds: new Set()},
  isAvailable: () => true,
  escape: value => String(value ?? ''),
  fmtBytes: n => (n / 1024).toFixed(1) + ' KB'
});
const build = {
  id: 'a'.repeat(64), sha256: 'a'.repeat(64), group: 'WW-G01-a',
  resolution: '176x208', language: 'English', name: 'Prince of Persia',
  vendor: 'Gameloft', version: '1.2.6', size: 103936,
  unplayable: true, fpsLimit: 15
};
const row = renderJarRow(build);
assert.ok(row.includes('Gameloft · v1.2.6 · 101.5 KB'), 'Build metadata lost');
assert.ok(row.includes('unplayable-badge'), 'Unplayable label lost');
assert.ok(row.includes('SHA-256'), 'SHA checksum lost');
assert.ok(row.includes('data-action="play"'), 'Play action lost');
assert.ok(row.includes('data-action="details"'), 'Details action lost');
assert.ok(!row.includes('fps-badge'), 'FPS badge still rendered');
assert.ok(!row.includes('Limit 15 FPS'), 'FPS label still visible');
assert.ok(!fs.readFileSync('assets/site.css', 'utf8').includes('.fps-badge'),
  'Unused FPS badge styling left behind');
assert.ok(source.includes("params.set('fpsLimit', String(build.fpsLimit))"),
  'Player should still receive per-build FPS limit');
assert.ok(source.includes('`- FPS limit: ${build.fpsLimit || \'None\'}`'),
  'FPS setting should remain in playback diagnostics');
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
