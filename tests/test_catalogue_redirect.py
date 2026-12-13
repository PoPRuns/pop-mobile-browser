"""Exercise the actual catalogue startup script with a minimal browser stub."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node.js is required for browser-script checks')
class CatalogueRedirectTests(unittest.TestCase):
    def test_unknown_collection_redirects_without_masking_load_errors(self):
        subprocess.run(['node', '-e', r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('assets/app.js', 'utf8');
const data = JSON.parse(fs.readFileSync('data/catalogue.json', 'utf8'));
function expectedCount(game) {
  // Unplayable builds are hidden until the visitor opts to show them.
  const visible = data.builds.filter(b => b.game === game.id && !b.unplayable);
  const families = (data.families || []).filter(f =>
    f.game === game.id && visible.some(b => b.family === f.id));
  if (families.length) {
    // The family overview deliberately has no build-count heading.
    return '';
  }
  return `SHOWING ${visible.length} JAR BUILDS`;
}
async function run(url, response = {ok:true, json:async()=>data}) {
  const nodes = new Map();
  const get = id => {
    if (!nodes.has(id)) nodes.set(id, {value:'', textContent:'', innerHTML:'',
      addEventListener(){}, append(){}, replaceChildren(){this.innerHTML='';}, querySelector(){return null;}});
    return nodes.get(id);
  };
  const parsed = new URL(url);
  const redirects = [];
  let workerCalls = 0;
  const classes = new Set();
  const document = {body:{classList:{
      toggle(name, enabled){ if (enabled) classes.add(name); else classes.delete(name); },
      contains(name){ return classes.has(name); }
    }}, getElementById:get, querySelector(){return null;},
    createElement:()=>({}), addEventListener(){}, baseURI:url};
  const window = {PoPJarLibrary:{ensureWorker(){workerCalls++;return Promise.resolve();}}, addEventListener(){}};
  const location = {href:url, search:parsed.search, hash:parsed.hash, origin:parsed.origin,
    replace:dest=>redirects.push(dest)};
  vm.runInNewContext(source, {document, window, location, URL, URLSearchParams,
    localStorage:{getItem(){return null;},setItem(){}}, console,
    fetch:async path=>path==='data/catalogue.json'?response:{ok:false}});
  await new Promise(resolve=>setImmediate(resolve));
  return {redirects, count:get('result-count').textContent, workerCalls,
    relatedHtml:get('related-files-list').innerHTML,
    familyOverview:classes.has('family-overview-mode'),
    unplayableHidden:get('filter-unplayable-wrap').hidden};
}
(async()=>{
  for (const root of ['https://popruns.github.io/pop-mobile-browser/', 'http://localhost:8000/']) {
    for (const query of ['?game=has','?game=','?game=unknown&sha256=123#group/foo']) {
      const result = await run(root+'catalogue.html'+query);
      assert.deepEqual(result.redirects,[root+'index.html']);
      assert.equal(result.workerCalls,0);
      assert.equal(result.count,'');
    }
    for (const game of data.games) {
      const result = await run(root+'catalogue.html?game='+encodeURIComponent(game.id));
      assert.deepEqual(result.redirects,[]);
      assert.equal(result.count,expectedCount(game));
      assert.equal(result.familyOverview,
        (data.families || []).some(f => f.game === game.id));
      assert.equal(result.workerCalls,1);
      assert.equal(result.unplayableHidden, !data.builds.some(b => b.game === game.id && b.unplayable), game.id);
    }
    // Existing bookmarks using the pre-abbreviation URLs must still load.
    const oldIds = {
      'harem-adventures': 'ha', 'sands-of-time': 'sot',
      'warrior-within': 'ww', 'two-thrones': 't2t',
      'classic-two-thrones': 't2t-classic', 'prince-2008': '2008',
      'forgotten-sands': 'tfs', 'needs-review': 'others'
    };
    for (const [oldId, newId] of Object.entries(oldIds)) {
      const result = await run(root+'catalogue.html?game='+oldId);
      assert.deepEqual(result.redirects,[], oldId);
      assert.equal(result.count,expectedCount(data.games.find(g => g.id === newId)),oldId);
      assert.equal(result.workerCalls,1,oldId);
    }
    const fixture = structuredClone(data);
    const refs = ['07BC5C65','72001488'];
    const builds = refs.map(crc => fixture.builds.find(b => b.game === '2008' && b.crc32 === crc));
    assert.ok(builds.every(Boolean));
    fixture.relatedFiles = [
      {game:'2008',group:builds[0].group,relatedBuildCrc32s:refs,filename:'both.apk',platform:'Android'},
      {game:'2008',group:builds[0].group,relatedBuildCrc32s:[refs[0]],filename:'single.apk',platform:'Android'},
      {game:'2008',group:builds[0].group,filename:'group.cab',platform:'Windows Mobile'},
      {game:'2008',group:'2008-NJ01',actualGame:'Separate game',filename:'native.sis',platform:'Symbian'},
      {game:'2008',group:refs.join('; '),filename:'legacy.apk',platform:'Android'},
    ];
    const links = await run(root+'catalogue.html?game=2008', {ok:true,json:async()=>fixture});
    const sections = links.relatedHtml.split('<section class="related-group">').slice(1);
    assert.equal(sections.length,4);
    for (const b of builds) {
      assert.ok(sections[0].includes(`href="?game=2008&amp;sha256=${b.sha256}">${b.crc32} →</a>`));
    }
    assert.ok(sections[0].includes('both.apk') && sections[0].includes('legacy.apk'));
    assert.ok(sections[1].includes('single.apk') && sections[1].includes(builds[0].sha256));
    assert.ok(!sections[1].includes(builds[1].sha256));
    assert.ok(sections[2].includes(`href="#group/${builds[0].group}"`));
    assert.ok(!sections[3].includes('<a '));
    const defaultGame = await run(root+'catalogue.html');
    assert.equal(defaultGame.count,expectedCount(data.games.find(g => g.id === 'ha')));
    assert.equal(defaultGame.familyOverview,
      (data.families || []).some(f => f.game === 'ha'));
    assert.deepEqual(defaultGame.redirects,[]);
    const failure = await run(root+'catalogue.html?game=unknown',{ok:false,status:503});
    assert.equal(failure.count,'COULD NOT LOAD CATALOGUE');
    assert.deepEqual(failure.redirects,[]);
    const invalid = await run(root+'catalogue.html?game=unknown',{ok:true,json:async()=>({})});
    assert.equal(invalid.count,'COULD NOT LOAD CATALOGUE');
    assert.deepEqual(invalid.redirects,[]);
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
'''], cwd=ROOT, check=True)
