/* Hash-only JAR identification. Never execute, upload or cache a selected file. */
(() => {
  'use strict';
  const MAX_BYTES = 8 * 1024 * 1024;
  const SRC = 'https://www.speedrun.com/pop_mobile';
  // Direct SRC leaderboard links supplied by the moderators. No generic fallback
  // in result cards: the footer already links to the overall leaderboard.
  // Combined Classic + T2T packs reuse the existing individual-game
  // leaderboard links.
  const leaderboardQueries = Object.freeze({
    'HA-G01': '?h=harem-adventures-standard&x=wk67pnxd-2lgx09en.q5vwr9nl',
    'HA-G02': '?h=harem-adventures-compact&x=wk67pnxd-2lgx09en.lx52nvr1',
    'HA-G03-4': '?h=harem-adventures-alternate-4-levels&x=wk67pnxd-2lgx09en.qvv5vp5q',
    'HA-G03-6': '?h=harem-adventures-alternate-6-levels&x=wk67pnxd-2lgx09en.139n98k1',
    'HA-G03-7': '?h=harem-adventures-alternate-7-levels&x=wk67pnxd-2lgx09en.qox6xpgq',
    'HA-G03-8': '?h=harem-adventures-alternate-8-levels&x=wk67pnxd-2lgx09en.14omz5jq',
    'SoT-G01': '?h=sands-of-time-standard&x=9kvmp78k-68kxk63n.ln8vx8dl',
    'SoT-G02-8': '?h=sands-of-time-compact-8-levels&x=9kvmp78k-68kxk63n.1gnzweml',
    'SoT-G02-6': '?h=sands-of-time-compact-6-levels&x=9kvmp78k-68kxk63n.10vn4v5l',
    'WW-G01-10': '?h=warrior-within-standard-10-levels&x=rklqxvn2-yn2k47gn.q8kvyegq',
    'WW-G01-8': '?h=warrior-within-standard-8-levels&x=rklqxvn2-yn2k47gn.qznzrvmq',
    'WW-G02-7': '?h=warrior-within-compact-7-levels&x=rklqxvn2-yn2k47gn.qyz20x41',
    'WW-G02-6': '?h=warrior-within-compact-6-levels&x=rklqxvn2-yn2k47gn.lr3oej2l',
    'T2T-G01-9': '?h=the-two-thrones-standard-9-levels&x=ndxmj7r2-jlz1ogxn.1dkxj4jl',
    'T2T-G01-7': '?h=the-two-thrones-standard-7-levels&x=ndxmj7r2-jlz1ogxn.q5vw3pvl',
    // One Compact SRC category, irrespective of campaign length.
    'T2T-G02': '?h=the-two-thrones-compact&x=ndxmj7r2-jlz1ogxn.lx5269g1',
    // Alternate 7 uses the URL supplied by the moderators (currently the
    // same destination as Compact); confirm it when the SRC link is updated.
    'T2T-G03-7': '?h=the-two-thrones-compact&x=ndxmj7r2-jlz1ogxn.lx5269g1',
    'T2T-G03-6': '?h=the-two-thrones-alternate-6-levels&x=ndxmj7r2-jlz1ogxn.14omwpkq',
    'Classic-G01-14': '?h=classic-standard-14-levels&x=vdoo0mvd-dlo1pk58.q5vj447l',
    'Classic-G01-8-a': '?h=classic-standard-8-levels-version-1&x=vdoo0mvd-dlo1pk58.lx57gg31',
    'Classic-G01-8-b': '?h=classic-standard-8-levels-version-2&x=vdoo0mvd-dlo1pk58.192oxrkq',
    'Classic-G01-6': '?h=classic-standard-6-levels&x=vdoo0mvd-dlo1pk58.14o099eq',
    'Classic-G01-5': '?h=classic-standard-5-levels&x=vdoo0mvd-dlo1pk58.192oxxyq',
    'Classic-G02-10': '?h=classic-compact-10-levels&x=vdoo0mvd-dlo1pk58.12vy99dq',
    'Classic-G02-9': '?h=classic-compact-9-levels&x=vdoo0mvd-dlo1pk58.1pymeev1',
    'Classic-G03-7': '?h=classic-compact-7-levels&x=vdoo0mvd-dlo1pk58.q75m22p1',
    'Classic-G04-6': '?h=classic-alternate-6-levels&x=vdoo0mvd-dlo1pk58.1gnz996l',
    '2008-G001-11': '?h=2008-standard-11-levels&x=w20wpv5d-5ly4jj2l.ln8je2jl',
    '2008-G001-9': '?h=2008-standard-9-levels&x=w20wpv5d-5ly4jj2l.10vk6r2l',
    '2008-G001-7': '?h=2008-standard-7-levels&x=w20wpv5d-5ly4jj2l.qj7k253q',
    '2008-G001-4': '?h=2008-standard-4-levels&x=w20wpv5d-5ly4jj2l.q656vjjl',
    '2008-G002': '?h=2008-compact&x=w20wpv5d-5ly4jj2l.lmo029m1',
    '2008-G003-6': '?h=2008-alternate-6-levels&x=w20wpv5d-5ly4jj2l.1w4x70vq',
    '2008-G003-4': '?h=2008-alternate-4-levels&x=w20wpv5d-5ly4jj2l.qox6jvxq',
    'TFS-G001': '?h=the-forgotten-sands-edition-1&x=wdmwzlo2-kn0q4j38.ln8jddol',
    'TFS-G002-9': '?h=the-forgotten-sands-edition-2-9-levels&x=wdmwzlo2-kn0q4j38.10vk05ol',
    'TFS-G002-7': '?h=the-forgotten-sands-edition-2-7-levels&x=wdmwzlo2-kn0q4j38.qj7kwz7q',
    'TFS-G003': '?h=the-forgotten-sands-edition-3&x=wdmwzlo2-kn0q4j38.q656y4vl'
  });
  const crcTable = Uint32Array.from({length: 256}, (_, i) => {
    let c = i;
    for (let bit = 0; bit < 8; bit++) c = (c >>> 1) ^ ((c & 1) ? 0xedb88320 : 0);
    return c >>> 0;
  });
  function crc32(bytes) {
    let c = 0xffffffff;
    for (const byte of bytes) c = (c >>> 8) ^ crcTable[(c ^ byte) & 255];
    return ((c ^ 0xffffffff) >>> 0).toString(16).padStart(8, '0').toUpperCase();
  }
  async function fileHashes(buffer, subtle = globalThis.crypto?.subtle) {
    if (!subtle) throw new Error('SHA-256 needs HTTPS or localhost. Open the site using a secure address.');
    if (buffer.byteLength < 4 || buffer.byteLength > MAX_BYTES) throw new Error('Select a non-empty JAR of at most 8 MB.');
    const bytes = new Uint8Array(buffer);
    if (bytes[0] !== 0x50 || bytes[1] !== 0x4b || bytes[2] !== 3 || bytes[3] !== 4) {
      throw new Error('This file does not start with a normal JAR/ZIP header. Select the original JAR.');
    }
    const digest = new Uint8Array(await subtle.digest('SHA-256', buffer));
    return {sha256: Array.from(digest, b => b.toString(16).padStart(2, '0')).join(''), crc32: crc32(bytes)};
  }
  function parseHash(value) {
    const hash = String(value).trim();
    if (/^[0-9a-f]{64}$/i.test(hash)) return {sha256: hash.toLowerCase()};
    if (/^(?:0x)?[0-9a-f]{8}$/i.test(hash)) return {crc32: hash.replace(/^0x/i, '').toUpperCase()};
    throw new Error('Enter exactly 8 hexadecimal characters for CRC32 or 64 for SHA-256.');
  }
  function lookup(builds, hashes) {
    // Never fall back to CRC32 after a failed SHA-256 match. CRC32 collisions
    // and repacked archives must not silently identify the wrong file.
    if (hashes.sha256) return builds.filter(b => b.sha256?.toLowerCase() === hashes.sha256.toLowerCase());
    if (hashes.crc32) return builds.filter(b => b.crc32?.toUpperCase() === hashes.crc32.toUpperCase());
    return [];
  }
  // SRC labels currently configured by the moderators. Do not infer new SRC
  // categories from research-only clusters or from future campaign counts.
  const editions = Object.freeze({
    'HA-G01': {name: 'Standard', levels: [7]},
    'HA-G02': {name: 'Compact', levels: [7]},
    'HA-G03': {name: 'Alternate', levels: [4, 6, 7, 8], suffix: true},
    'SoT-G01': {name: 'Standard', levels: [8]},
    'SoT-G02': {name: 'Compact', levels: [6, 8], suffix: true},
    'WW-G01': {name: 'Standard', levels: [8, 10], suffix: true},
    'WW-G02': {name: 'Compact', levels: [6, 7], suffix: true},
    'T2T-G01': {name: 'Standard', levels: [7, 9], suffix: true},
    'T2T-G02': {name: 'Compact'},
    'T2T-G03': {name: 'Alternate', levels: [6, 7], suffix: true},
    '2008-G001': {name: 'Standard', levels: [4, 7, 9, 11], suffix: true},
    // SRC has one Compact category, independent of campaign length.
    '2008-G002': {name: 'Compact'},
    '2008-G003': {name: 'Alternate', levels: [4, 6], suffix: true},
    'TFS-G001': {name: 'Edition 1', levels: [7]},
    'TFS-G002': {name: 'Edition 2', levels: [7, 9], suffix: true},
    'TFS-G003': {name: 'Edition 3', levels: [5]}
  });
  // Classic SRC categories are keyed by exact database subgroup, not just
  // campaign length. The two Standard 8-level campaigns must stay separate.
  const classicSrcEditions = Object.freeze({
    'Classic-G01-14': {name: 'Standard (14 levels)', levels: 14},
    'Classic-G01-8-a': {name: 'Standard (8 levels, version 1)', levels: 8},
    'Classic-G01-8-b': {name: 'Standard (8 levels, version 2)', levels: 8},
    'Classic-G01-6': {name: 'Standard (6 levels)', levels: 6},
    'Classic-G01-5': {name: 'Standard (5 levels)', levels: 5},
    'Classic-G02-10': {name: 'Compact (10 levels)', levels: 10},
    'Classic-G02-9': {name: 'Compact (9 levels)', levels: 9},
    'Classic-G03-7': {name: 'Compact (7 levels)', levels: 7},
    'Classic-G04-6': {name: 'Alternate (6 levels)', levels: 6}
  });
  const categories = Object.freeze({
    'ha': 'Harem Adventures', 'sot': 'Sands of Time',
    'ww': 'Warrior Within', 't2t': 'The Two Thrones',
    'classic': 'Classic', '2008': '2008', 'tfs': 'The Forgotten Sands'
  });
  const familyGames = {HA: 'ha', SoT: 'sot', WW: 'ww', T2T: 't2t', '2008': '2008', TFS: 'tfs'};
  function srcClassification(b) {
    const category = categories[b.game] || null;
    const family = b.mainGameplayGroup || b.family;
    const edition = editions[family];
    if (b.unclassified || !category) return {category: null, edition: null, note: 'No single confirmed SRC category. Ask the moderators.'};
    if (b.unplayable || (b.campaignStatus && !['No known issue', 'Unknown'].includes(b.campaignStatus))) {
      return {category, edition: null, note: 'This build is flagged for review. Ask the moderators before submitting.'};
    }
    if (b.game === 'classic') {
      const classic = classicSrcEditions[b.group];
      if (!classic || classic.levels !== b.campaignLevels || !b.group.startsWith(`${family}-`)) {
        return {category, edition: null, note: 'No confirmed SRC edition for this Classic build. Ask the moderators.'};
      }
      return {category, edition: classic.name, note: ''};
    }
    if (!edition || familyGames[family.split('-')[0]] !== b.game) return {category, edition: null, note: ''};
    // 2008 subgroups must agree with the reviewed edition and campaign length.
    // Compact has no level-specific SRC category, so only its family is checked.
    if (b.game === '2008') {
      const expectedGroup = edition.suffix ? `${family}-${b.campaignLevels}` : family;
      if (typeof b.group !== 'string' ||
          !(b.group === expectedGroup || b.group.startsWith(`${expectedGroup}-`))) {
        return {category, edition: null, note: 'No confirmed SRC edition for this 2008 build. Ask the moderators.'};
      }
    }
    // Every reviewed TfS subgroup includes its campaign length, even when
    // SRC has only one category for that edition. Reject mismatched groups.
    if (b.game === 'tfs' && b.group !== `${family}-${b.campaignLevels}`) {
      return {category, edition: null, note: 'No confirmed SRC edition for this Forgotten Sands build. Ask the moderators.'};
    }
    if (edition.levels && !edition.levels.includes(b.campaignLevels)) return {category, edition: null, note: 'No confirmed SRC edition for this campaign length. Ask the moderators.'};
    return {category, edition: edition.name + (edition.suffix ? ` (${b.campaignLevels} levels)` : ''), note: ''};
  }
  function leaderboardUrl(b, ambiguous = false) {
    if (ambiguous || !srcClassification(b).edition) return null;
    const family = b.mainGameplayGroup || b.family;
    const key = b.game === 'classic' ? b.group
      : editions[family].suffix ? `${family}-${b.campaignLevels}` : family;
    const query = leaderboardQueries[key];
    return query ? SRC + query : null;
  }
  // A 2-in-1 JAR has one set of hashes but two distinct run categories.
  // "Notes #2 (gameplay)" records each component's independently reviewed
  // family; the Classic and T2T campaign-length columns are also separate.
  function componentsForBuild(b) {
    if (b.game !== 't2t-classic') return [b];
    const note = /^T2T:\s*(G0[1-3]),\s*Classic:\s*(G0[1-4])$/i.exec((b.notesGameplay2 || '').trim());
    const hasReviewedGroup = /^C\+T2T-G0[12](?:-[a-z])?$/.test(b.group || '');
    const t2tFamily = note && hasReviewedGroup ? `T2T-${note[1].toUpperCase()}` : null;
    const classicFamily = note && hasReviewedGroup ? `Classic-${note[2].toUpperCase()}` : null;
    const t2tLevels = Number.isInteger(b.t2tCampaignLevels) && b.t2tCampaignLevels > 0 ? b.t2tCampaignLevels : null;
    const classicLevels = Number.isInteger(b.campaignLevels) && b.campaignLevels > 0 ? b.campaignLevels : null;
    // Standard Classic's two eight-level campaigns have separate SRC boards.
    // A missing/unrecognized campaign variant deliberately has no board.
    const classicSuffix = classicFamily === 'Classic-G01' && classicLevels === 8
      ? ({'CL-02': '-a', 'CL-04': '-b'}[b.campaignVariant] || '') : '';
    const classicGroup = classicFamily && classicLevels
      ? `${classicFamily}-${classicLevels}${classicSuffix}` : null;
    const t2tGroup = t2tFamily && t2tLevels ? `${t2tFamily}-${t2tLevels}` : null;
    const classicName = {'Classic-G01': 'Standard', 'Classic-G02': 'Compact',
      'Classic-G03': 'Compact', 'Classic-G04': 'Alternate'}[classicFamily];
    const t2tName = {'T2T-G01': 'Standard', 'T2T-G02': 'Compact', 'T2T-G03': 'Alternate'}[t2tFamily];
    const part = (game, family, group, levels, name) => ({
      ...b, game, catalogueGame: b.game, family, mainGameplayGroup: family,
      group, campaignLevels: levels,
      campaignClassification: group ? `${b.group} / ${group}` : b.group,
      // When no exact SRC category exists, still show the researched version;
      // leaderboardUrl() checks the stricter SRC classification separately.
      packEdition: name && levels ? `${name} (${levels} levels)` : null
    });
    return [
      part('t2t', t2tFamily, t2tGroup, t2tLevels, t2tName),
      part('classic', classicFamily, classicGroup, classicLevels, classicName)
    ];
  }
  function submissionText(b, result, hashes = b) {
    const lines = [];
    if (result.category) lines.push(`Category: ${result.category}`);
    if (result.edition) lines.push(`Gameplay edition: ${result.edition}`);
    if (b.group && !b.unclassified) lines.push(`Database classification: ${b.campaignClassification || b.group}`);
    lines.push(`CRC32: ${hashes.crc32 || b.crc32}`, `SHA-256: ${hashes.sha256 || b.sha256}`);
    return lines.join('\n');
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {crc32, fileHashes, parseHash, lookup, srcClassification, leaderboardUrl, submissionText, componentsForBuild};
  }
  if (typeof document === 'undefined') return;
  const $ = id => document.getElementById(id);
  let cataloguePromise, ticket = 0;
  function catalogue() {
    if (!cataloguePromise) cataloguePromise = fetch('data/catalogue.json', {cache: 'no-cache'}).then(r => {
      if (!r.ok) throw new Error('Could not load the game catalogue. Please try again.');
      return r.json();
    }).then(data => {
      if (!Array.isArray(data.builds) || !Array.isArray(data.games)) throw new Error('Invalid game catalogue.');
      return data;
    }).catch(error => { cataloguePromise = null; throw error; });
    return cataloguePromise;
  }
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  function field(grid, label, value, wide = false, code = false) {
    const div = el('div', null, wide ? 'wide' : '');
    if (label === 'CRC32') div.classList.add('identify-crc32');
    const dd = el('dd');
    dd.append(code ? el('code', value) : document.createTextNode(String(value ?? 'Not recorded')));
    div.append(el('dt', label), dd); grid.append(div);
  }
  function link(label, href) {
    const a = el('a', label, 'identify-button'); a.href = href; return a;
  }
  function copyAction(parent, text, label) {
    const button = el('button', label, 'identify-primary'); button.type = 'button';
    const area = el('textarea', null, 'identify-copy-text');
    area.readOnly = true; area.value = text; area.hidden = true;
    area.setAttribute('aria-label', 'Submission information');
    button.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(text); button.textContent = 'Copied!'; }
      catch { area.hidden = false; area.focus(); area.select(); button.textContent = 'Select and copy the text below'; }
    });
    parent.append(button); return area;
  }
  function showBuild(b, data, hashes, method, ambiguous) {
    const panel = el('article', null, 'identify-panel');
    const result = srcClassification(b);
    const displayResult = {...result, edition: result.edition || b.packEdition || null};
    const title = data.games.find(g => g.id === b.game)?.title || b.displayTitle || b.name || 'Unknown game';
    panel.append(el('h2', title));
    if (b.unplayable) panel.append(el('p', 'This build is marked unplayable in the archive.', 'identify-warning'));
    if (result.note) {
      const note = b.catalogueGame && b.packEdition && !result.edition &&
        result.note.startsWith('No confirmed SRC edition')
        ? 'This version is identified, but no SRC leaderboard is configured for it. Ask moderators before submitting.'
        : result.note;
      panel.append(el('p', note, 'identify-warning'));
    }
    if (method === 'file' && hashes.crc32 !== b.crc32?.toUpperCase()) panel.append(el('p', 'Catalogue CRC32 differs from the calculated CRC32. Please report this discrepancy.', 'identify-warning'));
    const grid = el('dl', null, 'identify-grid');
    field(grid, 'SRC category', result.category || 'Ask moderators');
    field(grid, 'Gameplay edition', displayResult.edition || 'Not determined');
    field(grid, 'CRC32', method === 'file' ? hashes.crc32 : b.crc32, false, true);
    field(grid, 'Resolution / language', [b.resolution, b.language].filter(Boolean).join(' / ') || 'Unknown');
    field(grid, 'SHA-256', b.sha256, true, true);
    panel.append(grid);
    const actions = el('div', null, 'identify-actions');
    let area;
    if (!ambiguous) area = copyAction(actions, submissionText(b, displayResult, method === 'file' ? hashes : b), 'Copy submission information');
    const record = link('View catalogue record', `catalogue.html?game=${encodeURIComponent(b.catalogueGame || b.game)}&sha256=${encodeURIComponent(b.sha256)}`);
    record.target = '_blank';
    record.rel = 'noopener noreferrer';
    actions.append(record);
    const board = leaderboardUrl(b, ambiguous);
    if (board) {
      const leaderboard = link('Go to leaderboard', board);
      leaderboard.target = '_blank';
      leaderboard.rel = 'noopener noreferrer';
      actions.append(leaderboard);
    }
    panel.append(actions);
    if (area) panel.append(area);
    return panel;
  }
  function showUnknown(hashes, method, data) {
    const panel = el('article', null, 'identify-panel');
    panel.append(el('p', 'This hash is not in the catalogue. Contact the moderators to determine the correct category before submitting.', 'identify-unknown-message'));
    if (method === 'file' && lookup(data.builds, {crc32: hashes.crc32}).length) panel.append(el('p', 'A CRC32 match exists, but SHA-256 does not match. The file is not an exact known build.', 'identify-warning'));
    const grid = el('dl', null, 'identify-grid');
    if (hashes.crc32) field(grid, 'CRC32', hashes.crc32, false, true);
    if (hashes.sha256) field(grid, 'SHA-256', hashes.sha256, true, true);
    panel.append(grid);
    if (method === 'file') {
      const actions = el('div', null, 'identify-actions');
      const text = Object.entries(hashes).map(([k,v]) => `${k === 'crc32' ? 'CRC32' : 'SHA-256'}: ${v}`).join('\n');
      const area = copyAction(actions, text, 'Copy hashes');
      panel.append(actions, area);
    }
    return panel;
  }
  async function identify(getHashes, method, label) {
    const current = ++ticket;
    const results = $('identify-results');
    results.replaceChildren(); results.hidden = true;
    $('identify-status').textContent = `Checking ${label}…`;
    try {
      const hashes = await getHashes();
      if (current !== ticket) return;
      const data = await catalogue();
      if (current !== ticket) return;
      const matches = lookup(data.builds, hashes);
      if (matches.length) {
        $('identify-status').textContent = matches.length > 1
          ? `${matches.length} matches. Select your JAR to resolve the ambiguity.`
          : matches[0].game === 't2t-classic'
            ? 'This 2-in-1 JAR has separate leaderboards for The Two Thrones and Classic.'
            : '';
        results.append(...matches.flatMap(b => componentsForBuild(b).map(
          component => showBuild(component, data, hashes, method, matches.length > 1))));
      } else {
        $('identify-status').textContent = '';
        results.append(showUnknown(hashes, method, data));
      }
      results.hidden = false;
    } catch (error) {
      if (current !== ticket) return;
      $('identify-status').textContent = error.message || 'Unable to identify the build.';
    }
  }
  function selectFiles(files) {
    if (files.length !== 1) {
      ++ticket; $('identify-results').replaceChildren(); $('identify-results').hidden = true;
      $('identify-status').textContent = 'Select one JAR file at a time.'; return;
    }
    const file = files[0];
    $('hash-input').value = '';
    identify(async () => {
      if (!/\.jar$/i.test(file.name)) throw new Error('Please select a .jar file.');
      if (file.size < 4 || file.size > MAX_BYTES) throw new Error('Select a non-empty JAR of at most 8 MB.');
      return fileHashes(await file.arrayBuffer());
    }, 'file', file.name);
  }
  $('choose-jar').addEventListener('click', () => $('jar-picker').click());
  $('jar-picker').addEventListener('change', event => { if (event.target.files.length) selectFiles(event.target.files); event.target.value = ''; });
  $('hash-form').addEventListener('submit', event => { event.preventDefault(); identify(() => parseHash($('hash-input').value), 'hash', 'hash'); });
  const zone = $('drop-zone');
  window.addEventListener('dragover', event => { if (event.dataTransfer?.types.includes('Files')) event.preventDefault(); });
  window.addEventListener('drop', event => { if (event.dataTransfer?.files.length) event.preventDefault(); });
  zone.addEventListener('dragover', event => { event.preventDefault(); zone.classList.add('dragging'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('dragging'));
  zone.addEventListener('drop', event => { event.preventDefault(); zone.classList.remove('dragging'); selectFiles(event.dataTransfer.files); });
})();
