"""Issues #63 and #66: note-driven Demo badge and no public research-status labels."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]

@unittest.skipUnless(shutil.which('node'), 'Node.js required for renderer checks')
class LabelsTests(unittest.TestCase):
    def test_badges_and_hidden_campaign_research_annotations(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const start = source.indexOf('  function renderJarRow(b) {');
const end = source.indexOf('\n  function handleResultAction(', start);
assert.ok(start !== -1 && end > start);
const renderJarRow = vm.runInNewContext(source.slice(start, end) + '\nrenderJarRow;', {
  state: {expandedBuilds: new Set()}, isAvailable: () => true,
  escape: v => String(v ?? ''), fmtBytes: n => n + ' B'
});
const base = {id:'a'.repeat(64), sha256:'a'.repeat(64), group:'Classic-G01-14',
  name:'Generic title', resolution:'240x320', language:'English', size:1500,
  campaignStatus:'Extraction incomplete', campaignVerification:'Unverified'};
const output = build => renderJarRow({...base, ...build});
for (const column of ['notesGeneral','notesGameplay','notesGameplay2']) {
  assert.match(output({[column]:'Demo'}), /class="demo-badge">Demo/);
  assert.match(output({[column]:'Unplayable (demo)', unplayable:true}), /class="demo-badge">Demo/);
  assert.match(output({[column]:'demo; other notes'}), /class="demo-badge">Demo/);
}
assert.match(output({notesGeneral:'Demo', unplayable:true}), /class="unplayable-badge">Unplayable/);
assert.doesNotMatch(output({name:'Demo in filename.jar'}), /class="demo-badge"/);
assert.doesNotMatch(output({notesGeneral:'Demonstration version'}), /class="demo-badge"/);
assert.doesNotMatch(output({campaignStatus:'Broken level 7'}), /Broken level 7/);
assert.doesNotMatch(output({campaignStatus:'Extraction incomplete'}), /Extraction incomplete/);
const detailsStart = source.indexOf('  function renderBuildDetails(b) {');
const detailsEnd = source.indexOf('\n  async function copyText(', detailsStart);
const renderBuildDetails = vm.runInNewContext(source.slice(detailsStart, detailsEnd) + '\nrenderBuildDetails;', {
  escape:v=>String(v ?? ''), fmtBytes:n=>n+' B', campaignDetailsLabel:()=> '14 levels'
});
const details = renderBuildDetails({...base,campaignLevels:14,campaignVariant:'CL-01'});
assert.match(details,/Campaign length/);
assert.match(details,/Campaign variant/);
for (const text of ['Extraction incomplete', 'CAMPAIGN STATUS', 'VERIFICATION', 'CONTENT COMPARISON', 'STORED MAPS', 'LOADER ENTRIES'])
  assert.ok(!details.toLowerCase().includes(text.toLowerCase()), text);
const identify = fs.readFileSync('assets/identify.js', 'utf8');
assert.ok(!identify.includes("panel.append(el('p', b.campaignStatus"), 'Identifier should hide raw status warnings');
assert.ok(identify.includes("b.campaignStatus && !['No known issue', 'Unknown'].includes(b.campaignStatus)"),
  'SRC review gating must remain intact');
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True)

if __name__ == '__main__': unittest.main()
