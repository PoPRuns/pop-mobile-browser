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

// Use synthetic examples instead of demanding that the live spreadsheet
// continue to contain particular groups, lengths, or unknown classifications.
function sortedGroups(input) {
  return input.map(group => ({group})).sort(compareBuildGroups).map(b => b.group);
}
assert.deepEqual(sortedGroups([
  'Classic-G01-5', 'Classic-G01-8-b', 'Classic-G01-14',
  'Classic-G01-unknown', 'Classic-G01-6', 'Classic-G01-8-a'
]), [
  'Classic-G01-14', 'Classic-G01-8-a', 'Classic-G01-8-b',
  'Classic-G01-6', 'Classic-G01-5', 'Classic-G01-unknown'
]);
// Unknown is permitted but never required in the real catalogue.
assert.deepEqual(sortedGroups([
  '2008-G001-4', '2008-G001-11', '2008-G001-7', '2008-G001-9'
]), [
  '2008-G001-11', '2008-G001-9', '2008-G001-7', '2008-G001-4'
]);
// Sorting must not reverse the numbered game/edition prefixes themselves.
assert.deepEqual(sortedGroups([
  'Classic-G02-10', 'Classic-G01-5', 'Classic-G01-14'
]), ['Classic-G01-14', 'Classic-G01-5', 'Classic-G02-10']);
// Sequential group IDs (e.g. Forgotten Sands) retain natural ordering.
assert.deepEqual(sortedGroups([
  'TFS-G010', 'TFS-G002', 'TFS-G001'
]), ['TFS-G001', 'TFS-G002', 'TFS-G010']);

// Verify the campaign filter and overview summaries use the same longest-first
// ordering, independent of how many builds the current workbook contains.
const standardCampaigns = [14, 8, 5, null, 8].map(campaignLevels => ({
  collection: 'Classic', campaignLevels
}));
assert.deepEqual(Array.from(campaignCounts(standardCampaigns), ([key, count]) => [key, count]), [
  ['14', 1], ['8', 2], ['5', 1], ['unknown', 1]
]);
const combinedCampaigns = [
  [8, 7], [14, 7], [14, 9], [8, 9]
].map(([campaignLevels, t2tCampaignLevels]) => ({
  collection: 'Classic + T2T', campaignLevels, t2tCampaignLevels
}));
assert.deepEqual(Array.from(campaignCounts(combinedCampaigns), ([key]) => key), [
  '14+9', '14+7', '8+9', '8+7'
]);
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
