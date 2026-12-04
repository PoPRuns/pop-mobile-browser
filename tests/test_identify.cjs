const assert = require('node:assert/strict');
const {createHash, webcrypto} = require('node:crypto');
const {crc32, fileHashes, parseHash, lookup, srcClassification, leaderboardUrl, submissionText} = require('../assets/identify.js');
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
  assert.match(submissionText(exact, srcClassification(exact)), /CRC32: FAFECD5C/);
  assert.equal(lookup(builds, {sha256:'0'.repeat(64), crc32:'FAFECD5C'}).length, 0);
  assert.equal(lookup([exact, {...exact, sha256:'1'.repeat(64)}], {crc32:'FAFECD5C'}).length, 2);
  const expected = {
    'HA-G01-7':'Standard','HA-G02-7':'Compact','HA-G03-6':'Alternate','HA-G03-7':'Alternate',
    'SoT-G01-8':'Standard','SoT-G02-6':'Compact (6 levels)','SoT-G02-8':'Compact (8 levels)',
    'WW-G01-8':'Standard (8 levels)','WW-G01-10':'Standard (10 levels)','WW-G02-6':'Compact (6 levels)','WW-G02-7':'Compact (7 levels)',
    'T2T-G01-7':'Standard (7 levels)','T2T-G01-9':'Standard (9 levels)',
    'T2T-G02-7':'Compact (7 levels)','T2T-G02-9':'Compact (9 levels)',
    'T2T-G03-6':'Alternate (6 levels)','T2T-G03-7':'Alternate (7 levels)','T2T-G03-9':'Alternate (9 levels)'
  };
  for (const [group, edition] of Object.entries(expected)) {
    const candidates = builds.filter(b => b.group === group && !b.unplayable && b.campaignStatus === 'No known issue');
    assert.ok(candidates.length, group);
    for (const b of candidates) assert.equal(srcClassification(b).edition, edition, group);
  }
  for (const b of builds.filter(b => !['harem-adventures','sands-of-time','warrior-within','two-thrones'].includes(b.game))) assert.equal(srcClassification(b).edition, null);
  for (const b of builds.filter(b => ['classic','prince-2008','forgotten-sands'].includes(b.game) && !b.unplayable && !b.unclassified && b.campaignStatus === 'No known issue')) {
    assert.equal(srcClassification(b).note, '', 'No unfinished-SRC hint for known builds');
  }
  assert.equal(srcClassification({...exact, unplayable:true}).edition, null);
  assert.equal(srcClassification({...exact, campaignLevels:12}).edition, null);
  assert.equal(srcClassification({...exact, campaignLevels:null}).edition, null);
  assert.equal(srcClassification({...exact, campaignStatus:'Broken level 7'}).edition, null);
  const expectedLinks = {
    'HA-G01-7': ['harem-adventures-standard','wk67pnxd-2lgx09en.q5vwr9nl'],
    'HA-G02-7': ['harem-adventures-compact','wk67pnxd-2lgx09en.lx52nvr1'],
    'HA-G03-6': ['harem-adventures-alternate','wk67pnxd-2lgx09en.14omz5jq'],
    'HA-G03-7': ['harem-adventures-alternate','wk67pnxd-2lgx09en.14omz5jq'],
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
    'T2T-G03-6': ['the-two-thrones-alternate-6-levels','ndxmj7r2-jlz1ogxn.14omwpkq']
  };
  let linked = 0;
  for (const b of builds) {
    const target = expectedLinks[b.group];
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
