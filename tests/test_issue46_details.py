"""Issue #46: concise public build metadata, without raw research notes."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node.js required for renderer checks')
class CampaignDetailsTests(unittest.TestCase):
    def test_campaign_metadata_rendering(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const snippet = (start, end) => source.slice(source.indexOf(start), source.indexOf(end, source.indexOf(start)));
const {renderJarRow, renderBuildDetails, campaignLabel} = vm.runInNewContext(
  snippet('  function campaignKey(', '  function contentKey(') +
  snippet('  function renderJarRow(', '  function handleResultAction(') +
  snippet('  function renderBuildDetails(', '  async function copyText(') +
  '\n({renderJarRow, renderBuildDetails, campaignLabel});', {
    state: {expandedBuilds: new Set()}, isAvailable: () => true,
    escape: value => String(value ?? ''), fmtBytes: n => `${n} B`
  });
const build = {id: 'test', group: 'HA-G02-7', resolution: '128x128', language: 'German',
  campaignLevels: 7, campaignVariant: 'HA-GRID-04', campaignStatus: 'Broken level 7',
  campaignEvidence: 'PRIVATE AUDIT EVIDENCE', campaignRuntimeResult: 'PRIVATE RUNTIME RESULT',
  crc32: 'F4A8B0A3', sha1: 'sha1', sha256: 'sha256'};
const row = renderJarRow(build);
assert.ok(row.includes('<span class="jar-group-id">HA-G02-7</span> <span aria-hidden="true">/</span> 128x128 <span aria-hidden="true">/</span> German</div>'));
assert.ok(!row.includes('7-level campaign'));
assert.ok(!row.includes('Broken level 7'), 'Research status not visible on rows');
const details = renderBuildDetails(build);
assert.ok(details.includes('Campaign length</span><strong>7 levels</strong>'));
assert.ok(details.includes('Campaign variant</span><strong>HA-GRID-04</strong>'));
for (const label of ['CAMPAIGN STATUS', 'VERIFICATION', 'CONTENT COMPARISON', 'STORED MAPS', 'LOADER ENTRIES', 'LEGACY GROUP']) assert.ok(!details.toLowerCase().includes(label.toLowerCase()), label);
for (const hash of ['CRC32', 'SHA-1', 'SHA-256']) assert.ok(details.includes(`aria-label="Copy ${hash}"`));
assert.ok(!details.includes('Campaign evidence'));
assert.ok(!details.includes('PRIVATE AUDIT EVIDENCE'));
assert.ok(!details.includes('PRIVATE RUNTIME RESULT'));
assert.ok(renderBuildDetails({...build, campaignLevels: null}).includes('<strong>Unknown</strong>'));
assert.ok(renderBuildDetails({...build, unclassified: true}).includes('<strong>Not classified</strong>'));
assert.ok(renderBuildDetails({...build, collection: 'Classic + T2T', campaignLevels: 14, t2tCampaignLevels: 9}).includes('Classic: 14 levels · T2T: 9 levels'));
assert.equal(campaignLabel('7'), '7-level campaign'); // filters and edition summaries unchanged
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)
