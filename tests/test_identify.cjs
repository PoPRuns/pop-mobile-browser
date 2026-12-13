const assert = require('node:assert/strict');
const {createHash, webcrypto} = require('node:crypto');
const {crc32, fileHashes, parseHash, lookup, srcClassification, leaderboardUrl, submissionText, componentsForBuild} = require('../assets/identify.js');
const catalogue = require('../data/catalogue.json');
const builds = catalogue.builds;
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
  for (const b of builds) assert.deepEqual(lookup(builds, {sha256:b.sha256}), [b]);
  const exact = lookup(builds, {crc32:'FAFECD5C'})[0];
  assert.equal(srcClassification(exact).edition, 'Standard (7 levels)');
  assert.equal(srcClassification(exact).category, 'The Two Thrones');
  // Regression: this real Classic CRC32 must offer its exact SRC board.
  // Previously the browser showed 'Not determined' and omitted the link.
  const classicExample = lookup(builds, {crc32:'48F6AA01'});
  assert.equal(classicExample.length, 1);
  assert.equal(classicExample[0].sha256, '55c3bc8c05c8e6a5874d7e47624677c2f2ce5184fe39f4ad89d225bf45bf58a9');
  assert.equal(classicExample[0].group, 'Classic-G01-14');
  assert.equal(srcClassification(classicExample[0]).edition, 'Standard (14 levels)');
  assert.equal(leaderboardUrl(classicExample[0]),
    'https://www.speedrun.com/pop_mobile?h=classic-standard-14-levels&x=vdoo0mvd-dlo1pk58.q5vj447l');
  assert.match(submissionText(exact, srcClassification(exact)), /CRC32: FAFECD5C/);
  assert.equal(lookup(builds, {sha256:'0'.repeat(64), crc32:'FAFECD5C'}).length, 0);
  assert.equal(lookup([exact, {...exact, sha256:'1'.repeat(64)}], {crc32:'FAFECD5C'}).length, 2);
  const expected = {
    'HA-G01-7':'Standard','HA-G02-7':'Compact','HA-G03-4':'Alternate (4 levels)','HA-G03-6':'Alternate (6 levels)','HA-G03-7':'Alternate (7 levels)','HA-G03-8':'Alternate (8 levels)',
    'SoT-G01-8':'Standard','SoT-G02-6':'Compact (6 levels)','SoT-G02-8':'Compact (8 levels)',
    'WW-G01-8':'Standard (8 levels)','WW-G01-10':'Standard (10 levels)','WW-G02-6':'Compact (6 levels)','WW-G02-7':'Compact (7 levels)',
    'T2T-G01-7':'Standard (7 levels)','T2T-G01-9':'Standard (9 levels)',
    'T2T-G02-7':'Compact (7 levels)','T2T-G02-9':'Compact (9 levels)',
    'T2T-G03-6':'Alternate (6 levels)','T2T-G03-7':'Alternate (7 levels)','T2T-G03-9':'Alternate (9 levels)'
  };
  for (const [group, edition] of Object.entries(expected)) {
    const candidates = builds.filter(b => b.group === group && !b.unplayable && !b.unclassified && (!b.campaignStatus || ['No known issue', 'Unknown'].includes(b.campaignStatus)));
    assert.ok(candidates.length, group);
    for (const b of candidates) assert.equal(srcClassification(b).edition, edition, group);
  }
  const classicEditions = {
    'Classic-G01-14': ['Standard (14 levels)', 14],
    'Classic-G01-8-a': ['Standard (8 levels, version 1)', 8],
    'Classic-G01-8-b': ['Standard (8 levels, version 2)', 8],
    'Classic-G01-6': ['Standard (6 levels)', 6],
    'Classic-G01-5': ['Standard (5 levels)', 5],
    'Classic-G02-10': ['Compact (10 levels)', 10],
    'Classic-G02-9': ['Compact (9 levels)', 9],
    'Classic-G03-7': ['Compact (7 levels)', 7],
    'Classic-G04-6': ['Alternate (6 levels)', 6]
  };
  for (const [group, [edition, levels]] of Object.entries(classicEditions)) {
    const candidates = builds.filter(b => b.group === group && !b.unplayable && !b.unclassified && b.campaignStatus === 'No known issue');
    assert.ok(candidates.length, `Missing eligible Classic build in ${group}`);
    for (const b of candidates) {
      assert.equal(b.campaignLevels, levels, group);
      assert.equal(srcClassification(b).category, 'Classic', group);
      assert.equal(srcClassification(b).edition, edition, group);
      assert.equal(srcClassification(b).note, '', group);
      assert.ok(submissionText(b, srcClassification(b)).includes(`Gameplay edition: ${edition}`), group);
    }
  }
  // A Classic + T2T JAR is one file but represents two independently
  // moderated speedrun categories. Each result gets its own title, edition,
  // submission text and direct leaderboard; both point to the pack record.
  const comboPacks = builds.filter(b => b.game === 'classic-two-thrones');
  assert.equal(comboPacks.length, 20);
  for (const pack of comboPacks) {
    assert.equal(leaderboardUrl(pack), null, 'No invented combined-pack leaderboard');
    const [t2t, classic, extra] = componentsForBuild(pack);
    assert.equal(extra, undefined);
    assert.equal(t2t.game, 'two-thrones');
    assert.equal(classic.game, 'classic');
    assert.equal(t2t.catalogueGame, 'classic-two-thrones');
    assert.equal(classic.catalogueGame, 'classic-two-thrones');
    assert.equal(t2t.sha256, pack.sha256);
    assert.equal(classic.sha256, pack.sha256);
    assert.equal(t2t.crc32, pack.crc32);
    assert.equal(classic.crc32, pack.crc32);
    assert.equal(t2t.campaignLevels, pack.t2tCampaignLevels);
    assert.equal(classic.campaignLevels, pack.campaignLevels);
    assert.equal(srcClassification(t2t).category, 'The Two Thrones');
    assert.equal(srcClassification(classic).category, 'Classic');
    for (const part of [t2t, classic]) {
      const classification = srcClassification(part);
      assert.ok(classification.edition, `${pack.crc32}: ${part.game} has an SRC edition`);
      const url = leaderboardUrl(part);
      assert.ok(url?.startsWith('https://www.speedrun.com/pop_mobile?h='),
        `${pack.crc32}: ${part.game} has a direct SRC leaderboard`);
      const submission = submissionText(part, classification);
      assert.ok(submission.includes(`Category: ${classification.category}`));
      assert.ok(submission.includes(`Gameplay edition: ${classification.edition}`));
      assert.ok(submission.includes(`CRC32: ${pack.crc32}`));
      assert.ok(submission.includes(`SHA-256: ${pack.sha256}`));
      assert.equal(leaderboardUrl(part, true), null, 'Ambiguous hash cannot link');
      assert.equal(leaderboardUrl({...part, unplayable: true}), null);
      assert.equal(leaderboardUrl({...part, campaignStatus: 'Broken level 1'}), null);
    }
  }
  const standardPack = componentsForBuild(comboPacks.find(b => b.crc32 === 'DFF327D6'));
  assert.equal(standardPack[0].group, 'T2T-G01-9');
  assert.equal(standardPack[1].group, 'Classic-G01-8-a');
  assert.match(leaderboardUrl(standardPack[1]), /classic-standard-8-levels-version-1/);
  const compactPack = componentsForBuild(comboPacks.find(b => b.crc32 === 'CDF87030'));
  assert.equal(compactPack[0].group, 'T2T-G02-9');
  assert.equal(compactPack[1].group, 'Classic-G02-10');
  assert.match(leaderboardUrl(compactPack[0]), /the-two-thrones-compact-9-levels/);
  assert.match(leaderboardUrl(compactPack[1]), /classic-compact-10-levels/);
  assert.deepEqual(componentsForBuild(exact), [exact], 'Ordinary JARs keep one card');
  const uncertain = componentsForBuild({...comboPacks[0], notesGameplay2: 'unverified'});
  assert.equal(leaderboardUrl(uncertain[0]), null);
  assert.equal(leaderboardUrl(uncertain[1]), null);

  const classic8a = builds.find(b => b.group === 'Classic-G01-8-a' && !b.unplayable);
  const classic8b = builds.find(b => b.group === 'Classic-G01-8-b' && !b.unplayable);
  assert.equal(classic8a.campaignVariant, 'CL-02');
  assert.equal(classic8b.campaignVariant, 'CL-04');
  assert.notEqual(leaderboardUrl(classic8a), leaderboardUrl(classic8b));
  assert.equal(leaderboardUrl({...classic8a, group: 'Classic-G01-8'}), null, 'Unversioned Standard 8 must not link');
  assert.equal(leaderboardUrl({...classic8a, group: 'Classic-G01-8-b', campaignLevels: 7}), null, 'Wrong level count must not link');
  assert.equal(leaderboardUrl({...classic8a, mainGameplayGroup: 'Classic-G02'}), null, 'Wrong family must not link');
  assert.equal(leaderboardUrl({...classic8a, unplayable: true}), null);
  assert.equal(leaderboardUrl({...classic8a, campaignStatus: 'Broken level 1'}), null);
  assert.equal(leaderboardUrl(classic8a, true), null, 'Ambiguous matches must not link');
  assert.equal(leaderboardUrl(builds.find(b => b.group === 'Classic-G01-unknown')), null);
  for (const b of builds.filter(b => !['harem-adventures','sands-of-time','warrior-within','two-thrones','classic','prince-2008'].includes(b.game))) assert.equal(srcClassification(b).edition, null);
  // SRC provides four Standard boards, one shared Compact board, and two
  // Alternate boards for 2008. Check the exact moderator-provided URLs with
  // synthetic reviewed records, not counts from the changing spreadsheet.
  const prince2008Sample = builds.find(b => b.game === 'prince-2008');
  assert.ok(prince2008Sample, '2008 builds exist in the catalogue');
  const prince2008Cases = [
    ['2008-G001', 11, 'Standard (11 levels)', '2008-standard-11-levels', 'ln8je2jl'],
    ['2008-G001', 9, 'Standard (9 levels)', '2008-standard-9-levels', '10vk6r2l'],
    ['2008-G001', 7, 'Standard (7 levels)', '2008-standard-7-levels', 'qj7k253q'],
    ['2008-G001', 4, 'Standard (4 levels)', '2008-standard-4-levels', 'q656vjjl'],
    ['2008-G002', 7, 'Compact', '2008-compact', 'lmo029m1'],
    ['2008-G003', 6, 'Alternate (6 levels)', '2008-alternate-6-levels', '1w4x70vq'],
    ['2008-G003', 4, 'Alternate (4 levels)', '2008-alternate-4-levels', 'qox6jvxq']
  ];
  for (const [family, levels, edition, slug, choice] of prince2008Cases) {
    const example = {
      ...prince2008Sample, game: 'prince-2008', family,
      mainGameplayGroup: family, group: `${family}-${levels}`,
      campaignLevels: levels, unplayable: false, unclassified: false,
      campaignStatus: 'No known issue'
    };
    assert.deepEqual(srcClassification(example), {category: '2008', edition, note: ''});
    assert.equal(leaderboardUrl(example),
      `https://www.speedrun.com/pop_mobile?h=${slug}&x=w20wpv5d-5ly4jj2l.${choice}`);
    assert.ok(submissionText(example, srcClassification(example)).includes(`Gameplay edition: ${edition}`));
    assert.equal(leaderboardUrl(example, true), null, 'Ambiguous hash cannot link');
    assert.equal(leaderboardUrl({...example, unplayable: true}), null);
    assert.equal(leaderboardUrl({...example, campaignStatus: 'Broken level 1'}), null);
    assert.equal(leaderboardUrl({...example, group: '2008-G999-11'}), null);
  }
  // Compact is one SRC category regardless of the pack's campaign length.
  const compact = {...prince2008Sample, game: 'prince-2008', family: '2008-G002',
    mainGameplayGroup: '2008-G002', group: '2008-G002-6', campaignLevels: 6,
    unplayable: false, unclassified: false, campaignStatus: 'No known issue'};
  assert.equal(srcClassification(compact).edition, 'Compact');
  assert.equal(leaderboardUrl(compact),
    'https://www.speedrun.com/pop_mobile?h=2008-compact&x=w20wpv5d-5ly4jj2l.lmo029m1');
  const standard11 = {...compact, family: '2008-G001', mainGameplayGroup: '2008-G001',
    group: '2008-G001-11', campaignLevels: 11};
  assert.equal(leaderboardUrl({...standard11, group: '2008-G001-9'}), null,
    'Mismatched 2008 subgroup and level count cannot link');
  assert.equal(leaderboardUrl({...standard11, group: '2008-G001-12', campaignLevels: 12}), null,
    'Unsupported Standard levels cannot link');
  assert.equal(leaderboardUrl({...standard11, group: '2008-G001-unknown', campaignLevels: null}), null);
  assert.equal(leaderboardUrl({...standard11, unclassified: true}), null);
  assert.equal(leaderboardUrl({...standard11, game: 'forgotten-sands'}), null);
  assert.ok((require('node:fs').readFileSync('identify.html', 'utf8'))
    .includes('assets/identify.js?v=2008-src-1'), 'Identify page must load the new script');

  for (const b of builds.filter(b => ['prince-2008','forgotten-sands'].includes(b.game) && !b.unplayable && !b.unclassified && b.campaignStatus === 'No known issue')) {
    assert.equal(srcClassification(b).note, '', 'No unfinished-SRC hint for known builds');
  }
  assert.equal(srcClassification({...exact, unplayable:true}).edition, null);
  assert.equal(srcClassification({...exact, campaignLevels:12}).edition, null);
  assert.equal(srcClassification({...exact, campaignLevels:null}).edition, null);
  assert.equal(srcClassification({...exact, campaignStatus:'Broken level 7'}).edition, null);
  const expectedLinks = {
    'HA-G01-7': ['harem-adventures-standard','wk67pnxd-2lgx09en.q5vwr9nl'],
    'HA-G02-7': ['harem-adventures-compact','wk67pnxd-2lgx09en.lx52nvr1'],
    'HA-G03-4': ['harem-adventures-alternate-4-levels','wk67pnxd-2lgx09en.qvv5vp5q'],
    'HA-G03-6': ['harem-adventures-alternate-6-levels','wk67pnxd-2lgx09en.139n98k1'],
    'HA-G03-7': ['harem-adventures-alternate-7-levels','wk67pnxd-2lgx09en.qox6xpgq'],
    'HA-G03-8': ['harem-adventures-alternate-8-levels','wk67pnxd-2lgx09en.14omz5jq'],

    'SoT-G01-8': ['sands-of-time-standard','9kvmp78k-68kxk63n.ln8vx8dl'],
    'SoT-G02-8': ['sands-of-time-compact-8-levels','9kvmp78k-68kxk63n.1gnzweml'],
    'SoT-G02-6': ['sands-of-time-compact-6-levels','9kvmp78k-68kxk63n.10vn4v5l'],
    'WW-G01-10': ['warrior-within-standard-10-levels','rklqxvn2-yn2k47gn.q8kvyegq'],
    'WW-G01-8': ['warrior-within-standard-8-levels','rklqxvn2-yn2k47gn.qznzrvmq'],
    'WW-G02-7': ['warrior-within-compact-7-levels','rklqxvn2-yn2k47gn.qyz20x41'],
    'WW-G02-6': ['warrior-within-compact-6-levels','rklqxvn2-yn2k47gn.lr3oej2l'],
    'T2T-G01-9': ['the-two-thrones-standard-9-levels','ndxmj7r2-jlz1ogxn.1dkxj4jl'],
    'T2T-G01-7': ['the-two-thrones-standard-7-levels','ndxmj7r2-jlz1ogxn.q5vw3pvl'],
    'T2T-G02-9': ['the-two-thrones-compact-9-levels','ndxmj7r2-jlz1ogxn.lx5269g1'],
    'T2T-G02-7': ['the-two-thrones-compact-7-levels','ndxmj7r2-jlz1ogxn.q8kwxekq'],
    'T2T-G03-9': ['the-two-thrones-alternate-9-levels','ndxmj7r2-jlz1ogxn.qyzgvx71'],
    'T2T-G03-7': ['the-two-thrones-alternate-7-levels','ndxmj7r2-jlz1ogxn.ln8j4ydl'],
    'T2T-G03-6': ['the-two-thrones-alternate-6-levels','ndxmj7r2-jlz1ogxn.14omwpkq'],
    'Classic-G01-14': ['classic-standard-14-levels','vdoo0mvd-dlo1pk58.q5vj447l'],
    'Classic-G01-8-a': ['classic-standard-8-levels-version-1','vdoo0mvd-dlo1pk58.lx57gg31'],
    'Classic-G01-8-b': ['classic-standard-8-levels-version-2','vdoo0mvd-dlo1pk58.192oxrkq'],
    'Classic-G01-6': ['classic-standard-6-levels','vdoo0mvd-dlo1pk58.14o099eq'],
    'Classic-G01-5': ['classic-standard-5-levels','vdoo0mvd-dlo1pk58.192oxxyq'],
    'Classic-G02-10': ['classic-compact-10-levels','vdoo0mvd-dlo1pk58.12vy99dq'],
    'Classic-G02-9': ['classic-compact-9-levels','vdoo0mvd-dlo1pk58.1pymeev1'],
    'Classic-G03-7': ['classic-compact-7-levels','vdoo0mvd-dlo1pk58.q75m22p1'],
    'Classic-G04-6': ['classic-alternate-6-levels','vdoo0mvd-dlo1pk58.1gnz996l'],
    '2008-G001-11': ['2008-standard-11-levels','w20wpv5d-5ly4jj2l.ln8je2jl'],
    '2008-G001-9': ['2008-standard-9-levels','w20wpv5d-5ly4jj2l.10vk6r2l'],
    '2008-G001-7': ['2008-standard-7-levels','w20wpv5d-5ly4jj2l.qj7k253q'],
    '2008-G001-4': ['2008-standard-4-levels','w20wpv5d-5ly4jj2l.q656vjjl'],
    '2008-G002': ['2008-compact','w20wpv5d-5ly4jj2l.lmo029m1'],
    '2008-G003-6': ['2008-alternate-6-levels','w20wpv5d-5ly4jj2l.1w4x70vq'],
    '2008-G003-4': ['2008-alternate-4-levels','w20wpv5d-5ly4jj2l.qox6jvxq']
  };
  const haAlternateBuilds = {
    4: ['A791260A', '6A1A60CE'],
    6: ['CB27E450'],
    7: ['9C620B88', 'D2E3E06A', 'B654CC46'],
    8: ['94AD1927', '9586EB5D', '11103A1F']
};
for (const [levels, crcs] of Object.entries(haAlternateBuilds)) {
    const group = `HA-G03-${levels}`;
    const [slug, variable] = expectedLinks[group];
    const url = `https://www.speedrun.com/pop_mobile?h=${slug}&x=${variable}`;
    for (const crc32 of crcs) {
        const matches = lookup(builds, {crc32});
        assert.equal(matches.length, 1, crc32);
        const b = matches[0];
        assert.equal(b.group, group, crc32);
        assert.equal(b.campaignLevels, Number(levels), crc32);
        assert.equal(srcClassification(b).edition, `Alternate (${levels} levels)`, crc32);
        assert.equal(leaderboardUrl(b), url, crc32);
        assert.ok(submissionText(b, srcClassification(b)).includes(`Gameplay edition: Alternate (${levels} levels)`), crc32);
        assert.equal(leaderboardUrl(b, true), null, crc32);
        assert.equal(leaderboardUrl({...b, unplayable: true}), null, crc32);
        assert.equal(leaderboardUrl({...b, campaignLevels: 5}), null, crc32);
        assert.equal(leaderboardUrl({...b, campaignLevels: null}), null, crc32);
        assert.equal(leaderboardUrl({...b, campaignStatus: 'Broken level 1'}), null, crc32);
    }
}

let linked = 0;
  for (const b of builds) {
    const target = expectedLinks[b.group] ||
      (b.game === 'prince-2008' && b.family === '2008-G002' ? expectedLinks['2008-G002'] : null);
    const expectedUrl = target && srcClassification(b).edition
      ? `https://www.speedrun.com/pop_mobile?h=${target[0]}&x=${target[1]}` : null;
    assert.equal(leaderboardUrl(b), expectedUrl, b.group);
    assert.equal(leaderboardUrl(b, true), null, 'Ambiguous matches must not link to a board');
    if (expectedUrl) linked++;
  }
  assert.ok(linked > 0);
  assert.equal(leaderboardUrl({...exact, unplayable:true}), null);
  assert.equal(leaderboardUrl({...exact, campaignLevels:12}), null);
  assert.equal(leaderboardUrl({...exact, campaignLevels:null}), null);
  assert.equal(leaderboardUrl({...exact, campaignStatus:'Broken level 7'}), null);
  console.log(`Direct leaderboard links verified for ${linked} catalogue builds.`);
  console.log(`JAR identifier tests passed (${builds.length} exact SHA-256 lookups and all configured SRC editions).`);
})().catch(err => {console.error(err); process.exitCode = 1;});
