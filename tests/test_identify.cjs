const assert = require('node:assert/strict');
const {createHash, webcrypto} = require('node:crypto');
const fs = require('node:fs');
const {
  crc32, fileHashes, parseHash, lookup, srcClassification, leaderboardUrl,
  submissionText, componentsForBuild
} = require('../assets/identify.js');
const catalogue = require('../data/catalogue.json');
const builds = catalogue.builds;
const SRC = 'https://www.speedrun.com/pop_mobile';

// Contract fixtures are deliberately independent of live catalogue membership:
// a newly reclassified or removed JAR must not break the deployment tests.
const example = {
  sha256: 'a'.repeat(64), crc32: 'FAFECD5C',
  game: 't2t', collection: 'T2T', family: 'T2T-G01',
  mainGameplayGroup: 'T2T-G01', group: 'T2T-G01-7', campaignLevels: 7,
  campaignVariant: '', campaignStatus: 'No known issue', unplayable: false,
  unclassified: false, resolution: '176x208', language: 'English'
};
const make = (game, family, group, levels, extra = {}) => ({
  ...example, game, family, mainGameplayGroup: family, group,
  campaignLevels: levels, ...extra
});
function board(build, edition, query, category) {
  const classification = srcClassification(build);
  assert.equal(classification.edition, edition, build.group);
  assert.equal(classification.category, category, build.group);
  assert.equal(classification.note, '', build.group);
  assert.equal(leaderboardUrl(build), SRC + query, build.group);
  assert.match(submissionText(build, classification), /CRC32: FAFECD5C/);
  assert.match(submissionText(build, classification), /SHA-256: a{64}/);
  assert.match(submissionText(build, classification), new RegExp(`Gameplay edition: ${edition.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`));
  assert.equal(leaderboardUrl(build, true), null, 'Ambiguous hash cannot link');
  assert.equal(leaderboardUrl({...build, unplayable: true}), null);
  assert.equal(leaderboardUrl({...build, unclassified: true}), null);
  assert.equal(leaderboardUrl({...build, campaignStatus: 'Broken level 1'}), null);
}

(async () => {
  assert.equal(crc32(Buffer.from('123456789')), 'CBF43926');
  const sample = Uint8Array.from([0x50, 0x4b, 3, 4, 42, 0]);
  const hashes = await fileHashes(sample.buffer, webcrypto.subtle);
  assert.equal(hashes.sha256, createHash('sha256').update(sample).digest('hex'));
  assert.equal(hashes.crc32, crc32(sample));
  await assert.rejects(() => fileHashes(new Uint8Array(4).buffer, webcrypto.subtle), /JAR\/ZIP header/);
  await assert.rejects(() => fileHashes(new ArrayBuffer(8*1024*1024+1), webcrypto.subtle), /8 MB/);
  assert.deepEqual(parseHash(' 0xfafecd5c '), {crc32:'FAFECD5C'});
  assert.deepEqual(parseHash('A'.repeat(64)), {sha256:'a'.repeat(64)});
  assert.throws(() => parseHash('FAFECD5'), /hexadecimal/);

  // Live-data checks are about lookup correctness, not a particular historical CRC.
  assert.ok(builds.length, 'Catalogue contains JARs');
  assert.equal(new Set(builds.map(b => b.sha256)).size, builds.length);
  for (const b of builds) {
    assert.deepEqual(lookup(builds, {sha256: b.sha256}), [b]);
    assert.ok(lookup(builds, {crc32: b.crc32}).includes(b));
    assert.equal(leaderboardUrl(b, true), null);
    if (!srcClassification(b).edition) assert.equal(leaderboardUrl(b), null);
  }
  assert.deepEqual(lookup(builds, {sha256: '0'.repeat(64), crc32: example.crc32}), []);
  assert.equal(lookup([example, {...example, sha256:'b'.repeat(64)}], {crc32: example.crc32}).length, 2);

  // Leaderboard links for every supported game. These are isolated contract
  // cases; they remain tested even when a group has zero live members.
  const cases = [
    ['ha', 'HA-G01', 'HA-G01-7', 7, 'Standard', 'harem-adventures-standard', 'wk67pnxd-2lgx09en.q5vwr9nl', 'Harem Adventures'],
    ['ha', 'HA-G02', 'HA-G02-7', 7, 'Compact', 'harem-adventures-compact', 'wk67pnxd-2lgx09en.lx52nvr1', 'Harem Adventures'],
    ...[[4,'qvv5vp5q'],[6,'139n98k1'],[7,'qox6xpgq'],[8,'14omz5jq']].map(([n,choice]) =>
      ['ha','HA-G03',`HA-G03-${n}`,n,`Alternate (${n} levels)`,`harem-adventures-alternate-${n}-levels`,`wk67pnxd-2lgx09en.${choice}`,'Harem Adventures']),
    ['sot','SoT-G01','SoT-G01-8',8,'Standard','sands-of-time-standard','9kvmp78k-68kxk63n.ln8vx8dl','Sands of Time'],
    ...[[6,'10vn4v5l'],[8,'1gnzweml']].map(([n,choice]) =>
      ['sot','SoT-G02',`SoT-G02-${n}`,n,`Compact (${n} levels)`,`sands-of-time-compact-${n}-levels`,`9kvmp78k-68kxk63n.${choice}`,'Sands of Time']),
    ...[[8,'qznzrvmq'],[10,'q8kvyegq']].map(([n,choice]) =>
      ['ww','WW-G01',`WW-G01-${n}`,n,`Standard (${n} levels)`,`warrior-within-standard-${n}-levels`,`rklqxvn2-yn2k47gn.${choice}`,'Warrior Within']),
    ...[[6,'lr3oej2l'],[7,'qyz20x41']].map(([n,choice]) =>
      ['ww','WW-G02',`WW-G02-${n}`,n,`Compact (${n} levels)`,`warrior-within-compact-${n}-levels`,`rklqxvn2-yn2k47gn.${choice}`,'Warrior Within']),
    ['t2t','T2T-G01','T2T-G01-9',9,'Standard (9 levels)','the-two-thrones-standard-9-levels','ndxmj7r2-jlz1ogxn.1dkxj4jl','The Two Thrones'],
    ['t2t','T2T-G01','T2T-G01-7',7,'Standard (7 levels)','the-two-thrones-standard-7-levels','ndxmj7r2-jlz1ogxn.q5vw3pvl','The Two Thrones'],
    ['t2t','T2T-G02','T2T-G02-9',9,'Compact','the-two-thrones-compact','ndxmj7r2-jlz1ogxn.lx5269g1','The Two Thrones'],
    // Alternate 7 currently has the SAME submitted URL as Compact.
    ['t2t','T2T-G03','T2T-G03-7',7,'Alternate (7 levels)','the-two-thrones-compact','ndxmj7r2-jlz1ogxn.lx5269g1','The Two Thrones'],
    ['t2t','T2T-G03','T2T-G03-6',6,'Alternate (6 levels)','the-two-thrones-alternate-6-levels','ndxmj7r2-jlz1ogxn.14omwpkq','The Two Thrones'],
    ['classic','Classic-G01','Classic-G01-14',14,'Standard (14 levels)','classic-standard-14-levels','vdoo0mvd-dlo1pk58.q5vj447l','Classic'],
    ['classic','Classic-G01','Classic-G01-8-a',8,'Standard (8 levels, version 1)','classic-standard-8-levels-version-1','vdoo0mvd-dlo1pk58.lx57gg31','Classic'],
    ['classic','Classic-G01','Classic-G01-8-b',8,'Standard (8 levels, version 2)','classic-standard-8-levels-version-2','vdoo0mvd-dlo1pk58.192oxrkq','Classic'],
    ['classic','Classic-G01','Classic-G01-6',6,'Standard (6 levels)','classic-standard-6-levels','vdoo0mvd-dlo1pk58.14o099eq','Classic'],
    ['classic','Classic-G01','Classic-G01-5',5,'Standard (5 levels)','classic-standard-5-levels','vdoo0mvd-dlo1pk58.192oxxyq','Classic'],
    ['classic','Classic-G02','Classic-G02-10',10,'Compact (10 levels)','classic-compact-10-levels','vdoo0mvd-dlo1pk58.12vy99dq','Classic'],
    ['classic','Classic-G02','Classic-G02-9',9,'Compact (9 levels)','classic-compact-9-levels','vdoo0mvd-dlo1pk58.1pymeev1','Classic'],
    ['classic','Classic-G03','Classic-G03-7',7,'Compact (7 levels)','classic-compact-7-levels','vdoo0mvd-dlo1pk58.q75m22p1','Classic'],
    ['classic','Classic-G04','Classic-G04-6',6,'Alternate (6 levels)','classic-alternate-6-levels','vdoo0mvd-dlo1pk58.1gnz996l','Classic'],
    ...[[11,'ln8je2jl'],[9,'10vk6r2l'],[7,'qj7k253q'],[4,'q656vjjl']].map(([n,choice]) =>
      ['2008','2008-G001',`2008-G001-${n}`,n,`Standard (${n} levels)`,`2008-standard-${n}-levels`,`w20wpv5d-5ly4jj2l.${choice}`,'2008']),
    ['2008','2008-G002','2008-G002-7',7,'Compact','2008-compact','w20wpv5d-5ly4jj2l.lmo029m1','2008'],
    ...[[6,'1w4x70vq'],[4,'qox6jvxq']].map(([n,choice]) =>
      ['2008','2008-G003',`2008-G003-${n}`,n,`Alternate (${n} levels)`,`2008-alternate-${n}-levels`,`w20wpv5d-5ly4jj2l.${choice}`,'2008']),
    ['tfs','TFS-G001','TFS-G001-7',7,'Edition 1','the-forgotten-sands-edition-1','wdmwzlo2-kn0q4j38.ln8jddol','The Forgotten Sands'],
    ['tfs','TFS-G002','TFS-G002-9',9,'Edition 2 (9 levels)','the-forgotten-sands-edition-2-9-levels','wdmwzlo2-kn0q4j38.10vk05ol','The Forgotten Sands'],
    ['tfs','TFS-G002','TFS-G002-7',7,'Edition 2 (7 levels)','the-forgotten-sands-edition-2-7-levels','wdmwzlo2-kn0q4j38.qj7kwz7q','The Forgotten Sands'],
    ['tfs','TFS-G003','TFS-G003-5',5,'Edition 3','the-forgotten-sands-edition-3','wdmwzlo2-kn0q4j38.q656y4vl','The Forgotten Sands']
  ];
  for (const [game,family,group,levels,edition,slug,variable,category] of cases) {
    board(make(game,family,group,levels), edition, `?h=${slug}&x=${variable}`, category);
  }

  // Shared Compact boards must not depend on JAR campaign length or subgroup.
  for (const [game,family,group,levels,edition,slug,variable,category] of cases.filter(c =>
    (c[0] === 't2t' || c[0] === '2008') && c[4] === 'Compact')) {
    board(make(game,family,`${family}-6`,6), edition, `?h=${slug}&x=${variable}`, category);
    board(make(game,family,`${family}-unknown`,null), edition, `?h=${slug}&x=${variable}`, category);
  }
  const standard = make('t2t','T2T-G01','T2T-G01-9',9);
  assert.equal(leaderboardUrl({...standard,campaignLevels: 12}), null);
  assert.equal(leaderboardUrl({...standard,campaignLevels: null}), null);
  assert.equal(leaderboardUrl(make('t2t','T2T-G03','T2T-G03-9',9)), null,
    'Removed Alternate 9 category must not link');
  assert.equal(leaderboardUrl(make('t2t','T2T-G01','T2T-G01-unknown',null)), null);
  assert.equal(leaderboardUrl(make('classic','Classic-G01','Classic-G01-8',8)), null,
    'Unversioned Classic Standard 8 must not link');
  assert.equal(leaderboardUrl(make('classic','Classic-G01','Classic-G01-8-a',7)), null,
    'Classic group and level count must match');
  assert.equal(leaderboardUrl(make('classic','Classic-G02','Classic-G01-8-b',8)), null,
    'Classic family must agree with group');
  assert.notEqual(leaderboardUrl(make('classic','Classic-G01','Classic-G01-8-a',8)),
    leaderboardUrl(make('classic','Classic-G01','Classic-G01-8-b',8)));
  const standard11 = make('2008','2008-G001','2008-G001-11',11);
  assert.equal(leaderboardUrl({...standard11,group:'2008-G001-9'}), null);
  assert.equal(leaderboardUrl({...standard11,campaignLevels:12,group:'2008-G001-12'}), null);
  assert.equal(leaderboardUrl({...standard11,game:'tfs'}), null);
  assert.equal(leaderboardUrl(make('2008','2008-G003','2008-G003-unknown',null)), null);

  // TfS requires the reviewed family, subgroup and campaign length to agree.
  const tfsCases = cases.filter(c => c[0] === 'tfs');
  assert.equal(tfsCases.length, 4);
  for (const [game,family,group,levels] of tfsCases) {
    const build = make(game,family,group,levels);
    for (const bad of [
      {...build, campaignLevels: null},
      {...build, campaignLevels: 99, group: `${family}-99`},
      {...build, group: `${family}-unknown`},
      {...build, group: `${family}-${levels === 7 ? 9 : 7}`},
      {...build, mainGameplayGroup: 'TFS-G999'},
      {...build, campaignStatus: 'Menu inaccessible in test'},
      {...build, game: '2008'}
    ]) {
      assert.equal(srcClassification(bad).edition, null);
      assert.equal(leaderboardUrl(bad), null);
    }
  }
  // Verify all live TfS records against the explicit contracts without
  // requiring any fixed number of builds in a particular subgroup.
  for (const b of builds.filter(b => b.game === 'tfs')) {
    const match = tfsCases.find(c => c[1] === (b.mainGameplayGroup || b.family) &&
      c[2] === b.group && c[3] === b.campaignLevels);
    if (!match || b.unplayable || b.unclassified ||
        (b.campaignStatus && !['No known issue', 'Unknown'].includes(b.campaignStatus))) {
      assert.equal(leaderboardUrl(b), null, b.crc32);
    } else {
      assert.equal(srcClassification(b).edition, match[4], b.crc32);
      assert.equal(leaderboardUrl(b), `${SRC}?h=${match[5]}&x=${match[6]}`, b.crc32);
    }
  }

  // A combined JAR must give two independent component result cards. The
  // contents of the live workbook can change; use an explicit supported pack
  // fixture to test the leaderboard behavior.
  const pack = {
    ...example, game: 't2t-classic', family: 'C+T2T-G01',
    group: 'C+T2T-G01', notesGameplay2: 'T2T: G01, Classic: G01',
    t2tCampaignLevels: 9, campaignLevels: 8, campaignVariant: 'CL-02'
  };
  assert.equal(leaderboardUrl(pack), null);
  let [t2t, classic] = componentsForBuild(pack);
  assert.equal(t2t.game, 't2t');
  assert.equal(classic.game, 'classic');
  assert.equal(t2t.group, 'T2T-G01-9');
  assert.equal(classic.group, 'Classic-G01-8-a');
  assert.equal(srcClassification(t2t).edition, 'Standard (9 levels)');
  assert.equal(srcClassification(classic).edition, 'Standard (8 levels, version 1)');
  assert.match(leaderboardUrl(t2t), /the-two-thrones-standard-9-levels/);
  assert.match(leaderboardUrl(classic), /classic-standard-8-levels-version-1/);
  const compactPack = {
    ...pack, family:'C+T2T-G02', group:'C+T2T-G02',
    notesGameplay2:'T2T: G02, Classic: G02', campaignLevels:10, t2tCampaignLevels:9
  };
  [t2t, classic] = componentsForBuild(compactPack);
  assert.equal(srcClassification(t2t).edition, 'Compact');
  assert.equal(srcClassification(classic).edition, 'Compact (10 levels)');
  assert.match(leaderboardUrl(t2t), /the-two-thrones-compact/);
  assert.match(leaderboardUrl(classic), /classic-compact-10-levels/);
  assert.equal(leaderboardUrl(componentsForBuild({...compactPack,notesGameplay2:'unverified'})[0]), null);
  assert.equal(leaderboardUrl(componentsForBuild({...compactPack,notesGameplay2:'unverified'})[1]), null);
  assert.deepEqual(componentsForBuild(example), [example]);

  // Live pack records must still split correctly and preserve identical hashes,
  // even when a new research status makes one/both components SRC-ineligible.
  for (const b of builds.filter(b => b.game === 't2t-classic')) {
    const [first, second, third] = componentsForBuild(b);
    assert.equal(third, undefined);
    assert.equal(first.game, 't2t');
    assert.equal(second.game, 'classic');
    for (const component of [first,second]) {
      assert.equal(component.sha256, b.sha256);
      assert.equal(component.crc32, b.crc32);
      assert.equal(component.catalogueGame, b.game);
      assert.equal(leaderboardUrl(component, true), null);
      if (!srcClassification(component).edition) assert.equal(leaderboardUrl(component), null);
    }
  }
  const html = fs.readFileSync('identify.html','utf8');
  assert.match(html, /src="assets\/identify\.js\?v=[^"\s]+"/,
    'Identifier page must load a versioned mapping script');
  console.log(`JAR identifier tests passed (${builds.length} SHA-256 lookups; ${cases.length} SRC mapping fixtures).`);
})().catch(err => {console.error(err); process.exitCode = 1;});
