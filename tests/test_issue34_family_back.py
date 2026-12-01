"""Issue #34: returning from an edition clears hidden search/filter state."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node.js required for catalogue interaction checks')
class FamilyBackTests(unittest.TestCase):
    def test_return_to_all_editions_resets_filters_and_restores_cards(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const data = JSON.parse(fs.readFileSync('data/catalogue.json', 'utf8'));

async function run(gameId) {
  const nodes = new Map();
  const classes = new Set();
  function get(id) {
    if (!nodes.has(id)) {
      const handlers = new Map();
      nodes.set(id, {
        value: '', checked: false, hidden: false, textContent: '', innerHTML: '',
        addEventListener(type, cb) { handlers.set(type, cb); },
        fire(type, event) {
          assert.ok(handlers.has(type), `${id} must handle ${type}`);
          handlers.get(type)(event || {target: this});
        },
        append() {}, replaceChildren() { this.innerHTML = ''; },
        querySelector() { return null; }
      });
    }
    return nodes.get(id);
  }
  const url = `https://popruns.github.io/pop-mobile-browser/catalogue.html?game=${gameId}`;
  const document = {
    title: '', baseURI: url, getElementById: get, querySelector() { return null; },
    createElement() { return {}; }, addEventListener() {},
    body: {classList: {toggle(name, on) {on ? classes.add(name) : classes.delete(name);}}}
  };
  const window = {
    PoPJarLibrary: {ensureWorker() {return Promise.resolve();}},
    addEventListener() {}
  };
  const location = new URL(url);
  const fetch = async path => path === 'data/catalogue.json'
    ? {ok: true, json: async () => data} : {ok: false};
  vm.runInNewContext(source, {
    document, window, location, fetch, URL, URLSearchParams, console,
    localStorage: {getItem() {return null;}, setItem() {}}
  });
  // Allow the asynchronous catalogue fetch and initialize() to complete.
  await new Promise(resolve => setImmediate(resolve));
  const families = data.families.filter(f => f.game === gameId);
  assert.ok(families.length >= 2, `test requires family cards for ${gameId}`);
  assert.equal(classes.has('family-overview-mode'), true);
  assert.equal(get('family-selection').hidden, true);
  assert.equal(get('empty-state').hidden, true);

  const first = families[0];
  get('families').fire('click', {target: {closest() {return {dataset: {family: first.id}};}}});
  assert.equal(classes.has('family-overview-mode'), false);
  assert.equal(get('family-selection').hidden, false);

  // Reproduce #34: a search inside the selected edition yields no builds.
  get('filter-search').value = 'unmatchable-issue34-string';
  get('filter-search').fire('input');
  assert.equal(get('result-count').textContent, 'SHOWING 0 JAR BUILDS');
  assert.equal(get('empty-state').hidden, false);
  // Also exercise settings hidden by the overview; they must not leak back.
  get('filter-resolution').value = '999x999';
  get('filter-resolution').fire('change');
  get('filter-language').value = 'Nonexistent language';
  get('filter-language').fire('change');
  get('filter-unplayable').checked = true;
  get('filter-unplayable').fire('change');

  get('family-back').fire('click');
  assert.equal(get('filter-search').value, '', 'search should reset on Back');
  assert.equal(get('filter-resolution').value, '', 'resolution should reset on Back');
  assert.equal(get('filter-language').value, '', 'language should reset on Back');
  assert.equal(get('filter-unplayable').checked, false, 'unplayable toggle should reset');
  assert.equal(classes.has('family-overview-mode'), true);
  assert.equal(get('family-selection').hidden, true);
  assert.equal(get('families').hidden, false);
  assert.equal(get('results').hidden, true);
  assert.equal(get('empty-state').hidden, true, 'empty-state should disappear');
  assert.equal(get('result-count').textContent, '');
  for (const family of families) {
    assert.ok(get('families').innerHTML.includes(`data-family="${family.id}"`),
      `${gameId} overview must restore ${family.id}`);
  }

  // Opening the same edition again must show all playable JARs.
  get('families').fire('click', {target: {closest() {return {dataset: {family: first.id}};}}});
  const playable = data.builds.filter(b => b.game === gameId && b.family === first.id && !b.unplayable);
  assert.equal(get('result-count').textContent, `SHOWING ${playable.length} JAR BUILDS`);
  assert.equal(get('empty-state').hidden, playable.length !== 0);
}
(async () => {
  for (const id of ['harem-adventures', 'sands-of-time', 'warrior-within', 'two-thrones']) {
    await run(id);
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
