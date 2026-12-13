"""Catalogue groups and campaign filters follow longest-first SRC ordering."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node.js required for catalogue sorting checks')
class CatalogueGroupOrderTests(unittest.TestCase):
    def test_descending_campaign_lengths_and_ascending_variants(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const catalogue = JSON.parse(fs.readFileSync('data/catalogue.json', 'utf8'));
const start = source.indexOf('  function compareCampaignKeys(');
const end = source.indexOf('  function refreshCampaignFilters(', start);
assert.ok(start !== -1 && end > start);
const {compareBuildGroups, campaignCounts} = vm.runInNewContext(
  source.slice(start, end) + '\n({compareBuildGroups, campaignCounts});',
  {campaignKey: b => b.collection === 'Classic + T2T'
    ? `${b.campaignLevels ?? 'unknown'}+${b.t2tCampaignLevels ?? 'unknown'}`
    : String(b.campaignLevels ?? 'unknown')}
);
assert.ok(source.includes('filteredBuilds.sort(compareBuildGroups)'),
  'render() must sort the displayed JAR rows using the tested comparator');

function members(family) {return catalogue.builds.filter(b => b.family === family);}
function groups(family) {
  return [...new Set(members(family).sort(compareBuildGroups).map(b => b.group))];
}
function campaignKeys(family) {
  return Array.from(campaignCounts(members(family)), ([key]) => key);
}
assert.deepEqual(groups('Classic-G01'), [
  'Classic-G01-14', 'Classic-G01-8-a', 'Classic-G01-8-b',
  'Classic-G01-6', 'Classic-G01-5', 'Classic-G01-unknown'
]);
assert.deepEqual(campaignKeys('Classic-G01'), ['14','8','6','5','unknown']);
assert.deepEqual(groups('Classic-G02'), ['Classic-G02-10', 'Classic-G02-9']);
assert.deepEqual(groups('HA-G03'), ['HA-G03-8', 'HA-G03-7', 'HA-G03-6', 'HA-G03-4']);
assert.deepEqual(groups('SoT-G02'), ['SoT-G02-8', 'SoT-G02-6']);
assert.deepEqual(groups('WW-G01'), ['WW-G01-10', 'WW-G01-8', 'WW-G01-unknown']);
assert.deepEqual(groups('T2T-G01'), ['T2T-G01-9', 'T2T-G01-7']);
assert.deepEqual(campaignKeys('C+T2T-G01'), ['14+9','14+7','8+9','8+7']);

// Sorting must not reverse the numbered game/edition prefixes themselves.
const betweenFamilies = ['Classic-G02-10', 'Classic-G01-5', 'Classic-G01-14']
  .map(group => ({group})).sort(compareBuildGroups).map(b => b.group);
assert.deepEqual(betweenFamilies, ['Classic-G01-14', 'Classic-G01-5', 'Classic-G02-10']);
// 2008 now has reviewed editions with level-count suffixes; sort longest first.
assert.deepEqual(groups('2008-G001'), [
  '2008-G001-11', '2008-G001-9', '2008-G001-7', '2008-G001-4', '2008-G001-unknown'
]);
assert.deepEqual(groups('2008-G002'), ['2008-G002-7', '2008-G002-6']);
assert.deepEqual(groups('2008-G003'), ['2008-G003-6', '2008-G003-4', '2008-G003-unknown']);
// Forgotten Sands still uses sequential group IDs, not campaign lengths.
for (const game of ['forgotten-sands']) {
  const values = [...new Set(catalogue.builds.filter(b => b.game === game).map(b => b.group))];
  const expected = [...values].sort((a,b) => a.localeCompare(b, undefined, {numeric:true}));
  assert.deepEqual(values.map(group => ({group})).sort(compareBuildGroups).map(b => b.group), expected);
}
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
