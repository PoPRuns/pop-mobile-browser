"""The playback error distinguishes a wrong local server from missing files."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ServerSetupDialogTests(unittest.TestCase):
    def test_dialog_markup(self):
        html = (ROOT / 'catalogue.html').read_text(encoding='utf-8')
        dialog = html.split('id="info-modal"', 1)[1].split('</section>', 1)[0]
        self.assertIn('id="close-info"', dialog)
        self.assertIn('py -3 server.py', dialog)
        self.assertIn('python3 server.py', dialog)
        self.assertIn('and refresh the page afterwards', dialog)
        self.assertNotIn('Back to catalogue', dialog)
        self.assertNotIn('Try upstream emulator', dialog)
        self.assertNotIn('KEmulator', dialog)
        self.assertNotIn('close-info-secondary', (ROOT / 'assets/app.js').read_text())

    def test_status_selects_appropriate_message(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const start = source.indexOf('  async function checkEmulator()');
const end = source.indexOf('  function showInfo()', start);
assert.ok(start !== -1 && end > start);
async function check(staticSite, fetch) {
  const elements = Object.fromEntries(['info-heading', 'server-setup-instructions',
    'emulator-status'].map(id => [id, {}]));
  const state = {staticSite, emulatorReady: true, localHashes: new Set(['old'])};
  const fn = vm.runInNewContext(source.slice(start, end) + '\ncheckEmulator;', {
    $: id => elements[id], state, fetch, URL, document: {baseURI:'https://example.test/'},
    console: {warn() {}}
  });
  await fn();
  return {state, elements};
}
(async () => {
  for (const fetch of [async () => ({ok:false}),
                       async () => ({ok:true, json:async () => ({})}),
                       async () => {throw Error('offline');}]) {
    const {state,elements} = await check(false,fetch);
    assert.equal(state.emulatorReady,false);
    assert.equal(state.localHashes.size,0);
    assert.equal(elements['info-heading'].textContent,'Incorrect server setup');
    assert.equal(elements['server-setup-instructions'].hidden,false);
    assert.equal(elements['emulator-status'].hidden,true);
  }
  let result = await check(false, async () => ({ok:true, json:async () => ({emulatorReady:false})}));
  assert.equal(result.state.emulatorReady,false);
  assert.equal(result.elements['server-setup-instructions'].hidden,true);
  assert.match(result.elements['emulator-status'].textContent,/vendor\/freej2me-web/);
  result = await check(false, async () => ({ok:true, json:async () => ({emulatorReady:true, localJarHashes:['new']})}));
  assert.equal(result.state.emulatorReady,true);
  assert.deepEqual([...result.state.localHashes],['new']);
  result = await check(true, async (url, opts) => {
    assert.equal(opts.method,'HEAD');
    assert.ok(url.href.includes('/emulator/'));
    return {ok:false};
  });
  assert.equal(result.state.emulatorReady,false);
  assert.equal(result.elements['server-setup-instructions'].hidden,true);
  assert.match(result.elements['emulator-status'].textContent,/Pages deployment/);
  result = await check(true, async () => ({ok:true}));
  assert.equal(result.state.emulatorReady,true);
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
