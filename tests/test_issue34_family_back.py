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
        options: ['filter-resolution', 'filter-language', 'filter-campaign', 'filter-content'].includes(id)
          ? [{value: '', textContent: 'Any'}] : [],
        append(option) { this.options.push(option); },
        replaceChildren() { this.innerHTML = ''; this.options = []; },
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
  const campaignValue = b => gameId === 't2t-classic'
    ? `${b.campaignLevels ?? 'unknown'}+${b.t2tCampaignLevels ?? 'unknown'}`
    : String(b.campaignLevels ?? 'unknown');
  const contentValue = b => gameId === 't2t-classic'
    ? `${b.campaignVariant || 'unknown'} / ${b.t2tCampaignVariant || 'unknown'}`
    : b.campaignVariant || 'unknown';
  const gameMembers = data.builds.filter(b => b.game === gameId);
  function assertBuildOptions(members, scope) {
    const area = value => value.split('x').map(Number).reduce((w, h) => w * h);
    const resolutions = [...new Set(members.map(b => b.resolution).filter(Boolean))]
      .sort((a, b) => area(a) - area(b));
    const languages = [...new Set(members.map(b => b.language).filter(Boolean))].sort();
    const hasContent = members.some(b => b.campaignVariant || b.t2tCampaignVariant);
    const clusters = hasContent ? [...new Set(members.filter(b => Object.hasOwn(b, 'campaignLevels')).map(contentValue))].sort() : [];
    for (const [id, values] of [['filter-resolution', resolutions], ['filter-language', languages], ['filter-content', clusters]]) {
      assert.deepEqual(get(id).options.map(o => o.value), ['', ...values], `${scope}: ${id} options`);
      assert.equal(get(id).options[0].textContent, 'Any');
    }
    assert.equal(get('filter-content-wrap').hidden, !hasContent, `${scope}: content filter visibility`);
  }
  assertBuildOptions(gameMembers, gameId);
  if (!families.length) {
    assert.equal(classes.has('family-overview-mode'), false);
    assert.equal(get('result-count').textContent, `Showing ${gameMembers.filter(b => !b.unplayable).length} builds`);
    return;
  }
  assert.ok(families.length >= 2, `test requires family cards for ${gameId}`);
  assert.equal(classes.has('family-overview-mode'), true);
  assert.equal(get('family-selection').hidden, true);
  assert.equal(get('family-selection-title').hidden, true);
  assert.equal(get('family-selection-title').textContent, '');
  assert.equal(get('empty-state').hidden, true);
  if (gameId === 'tfs') {
    for (const family of families) {
      const n = Number(family.id.slice(-3));
      assert.ok(get('families').innerHTML.includes(`aria-label="Browse Edition ${n}"`));
      assert.ok(get('families').innerHTML.includes(`src="assets/previews/tfs-g0${n}.png"`));
    }
  }

  // Check every edition, including the single-length HA and SoT editions.
  for (const family of families) {
    const members = gameMembers.filter(b => b.family === family.id);
    // Simulate stale game-wide selections when the scope changes. Options
    // absent from the edition must reset.
    for (const [id, field] of [['filter-resolution', 'resolution'], ['filter-language', 'language']]) {
      const outside = gameMembers.find(b => b[field] && !members.some(m => m[field] === b[field]));
      get(id).value = outside?.[field] || '';
    }
    get('families').fire('click', {target: {closest() {return {dataset: {family: family.id}};}}});
    assertBuildOptions(members, family.id);
    assert.equal(get('filter-resolution').value, '');
    assert.equal(get('filter-language').value, '');
    assert.equal(get('family-selection-title').hidden, false);
    assert.match(get('family-selection-title').textContent, /Edition/);
    if (gameId === 'tfs') {
      assert.equal(get('family-selection-title').textContent, `Edition ${Number(family.id.slice(-3))}`);
    }
    for (const id of ['filter-campaign', 'filter-content']) {
      assert.equal(get(id).options[0].value, '');
      assert.equal(get(id).options[0].textContent, 'Any');
    }
    const sample = members.find(b => !b.unplayable && b.resolution && b.language);
    if (sample) {
      get('filter-resolution').value = sample.resolution;
      get('filter-resolution').fire('change');
      get('filter-language').value = sample.language;
      get('filter-language').fire('change');
      const matching = members.filter(b => !b.unplayable && b.resolution === sample.resolution && b.language === sample.language);
      assert.equal(get('result-count').textContent, `Showing ${matching.length} builds`);
      assert.equal(get('filter-resolution').value, sample.resolution);
      assert.equal(get('filter-language').value, sample.language);
      assertBuildOptions(members, `${family.id}: filtered`);
      get('filter-search').value = 'unmatchable-scope-test';
      get('filter-search').fire('input');
      assert.equal(get('result-count').textContent, 'Showing 0 builds');
      assert.equal(get('filter-resolution').value, sample.resolution);
      assert.equal(get('filter-language').value, sample.language);
      assertBuildOptions(members, `${family.id}: no results`);
      get('empty-clear').fire('click');
      assert.equal(get('filter-resolution').value, '');
      assert.equal(get('filter-language').value, '');
      assertBuildOptions(members, `${family.id}: reset`);
    }
    const hasUnplayable = members.some(b => b.unplayable);
    assert.equal(get('filter-unplayable-wrap').hidden, !hasUnplayable, `${family.id}: unplayable toggle visibility`);
    get('filter-unplayable').checked = true;
    get('filter-unplayable').fire('change');
    assert.equal(get('filter-unplayable').checked, hasUnplayable, `${family.id}: hidden toggle must reset`);
    assert.equal(get('result-count').textContent, `Showing ${members.length} builds`);
    get('filter-search').value = 'unmatchable-unplayable-test';
    get('filter-search').fire('input');
    assert.equal(get('filter-unplayable-wrap').hidden, !hasUnplayable, `${family.id}: search must not change toggle visibility`);
    assert.equal(get('result-count').textContent, 'Showing 0 builds');
    const choices = new Set(members.map(campaignValue));
    const hasChoice = choices.size > 1;
    assert.equal(get('filter-campaign-wrap').hidden, !hasChoice, `${family.id}: sidebar visibility`);
    if (!hasChoice) {
      assert.deepEqual(get('filter-campaign').options.map(o => o.value), ['']);
      assert.equal(get('filter-campaign').value, '');
    }
    get('family-back').fire('click');
    assertBuildOptions(gameMembers, `${gameId}: back to overview`);
    assert.equal(get('filter-campaign-wrap').hidden, false, `${gameId}: restore overview filter`);
    assert.equal(get('filter-unplayable-wrap').hidden, !data.builds.some(b => b.game === gameId && b.unplayable), `${gameId}: restore overview toggle visibility`);
    assert.equal(get('filter-unplayable').checked, false);
  }

  // Exercise an edition with multiple lengths for the filter/reset checks.
  const first = families.find(f => new Set(data.builds.filter(b => b.family === f.id).map(campaignValue)).size > 1);
  assert.ok(first);
  get('families').fire('click', {target: {closest() {return {dataset: {family: first.id}};}}});
  assert.equal(classes.has('family-overview-mode'), false);
  assert.equal(get('family-selection').hidden, false);

  // Issue #46: the sidebar campaign dropdown constrains the selected family's build list.
  const representative = data.builds.find(b => b.family === first.id && !b.unplayable && b.campaignLevels != null);
  const level = campaignValue(representative);
  assert.ok(get('filter-campaign').options.some(o => o.value === level));
  get('filter-campaign').value = level;
  get('filter-campaign').fire('change');
  const matching = data.builds.filter(b => b.family === first.id && !b.unplayable && campaignValue(b) === level);
  assert.equal(get('result-count').textContent, `Showing ${matching.length} builds`);
  get('filter-content').value = contentValue(representative);
  get('filter-content').fire('change');
  assert.equal(get('result-count').textContent, `Showing ${matching.filter(b => contentValue(b) === contentValue(representative)).length} builds`);

  // Reproduce #34: a search inside the selected edition yields no builds.
  get('filter-search').value = 'unmatchable-issue34-string';
  get('filter-search').fire('input');
  assert.equal(get('result-count').textContent, 'Showing 0 builds');
  assert.equal(get('filter-campaign-wrap').hidden, false, 'search must not hide campaign controls');
  assert.equal(get('filter-campaign').value, level, 'search must preserve campaign selection');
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
  assert.equal(get('filter-campaign').value, '');
  assert.equal(get('filter-content').value, '');
  assert.equal(classes.has('family-overview-mode'), true);
  assert.equal(get('family-selection').hidden, true);
  assert.equal(get('family-selection-title').hidden, true);
  assert.equal(get('family-selection-title').textContent, '');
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
  assert.equal(get('result-count').textContent, `Showing ${playable.length} builds`);
  assert.equal(get('empty-state').hidden, playable.length !== 0);
}
(async () => {
  for (const id of ['ha', 'sot', 'ww', 't2t', 'classic', 't2t-classic', '2008', 'tfs', 'others']) {
    await run(id);
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
