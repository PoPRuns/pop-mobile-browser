#!/usr/bin/env python3
"""Convert the author-supplied PoP XLSM research catalogue to static website JSON.

Uses openpyxl; no Excel macros, JAR files, or binaries are embedded.
"""
import argparse, collections, json, re
from pathlib import Path
from openpyxl import load_workbook

COLLECTIONS = [
 ('Harem Adventures','ha','Prince of Persia: Harem Adventures','2003–2004','Early mobile Prince of Persia editions and device variants.'),
 ('SoT','sot','Prince of Persia: The Sands of Time','2003','Explore the Sands of Time Java ME releases.'),
 ('WW','ww','Prince of Persia: Warrior Within','2004','Warrior Within releases across Java-enabled phones.'),
 ('T2T','t2t','Prince of Persia: The Two Thrones','2005','The Two Thrones mobile versions and their many builds.'),
 ('Classic','classic','Prince of Persia: Classic','2007','Classic reimagined for Java ME devices.'),
 ('Classic + T2T','t2t-classic','Prince of Persia: Classic + The Two Thrones','2007','The two-in-one mobile pack.'),
 ('2008','2008','Prince of Persia (2008)','2008','The 2008 mobile adaptation.'),
 ('TFS','tfs','Prince of Persia: The Forgotten Sands','2010','The Forgotten Sands across phones, languages and devices.'),
 ('Other','others','Others','—','Console emulator wrappers, mods, reskins and related applications.'),
]
FIELDS=['group','name','displayTitle','version','vendor','cldc','midp','resolution','language',
        'aboutName','aboutVersion','aboutAuthor','sourceFilenames','oldFilename','archivePaths',
        'urls','device','notesGeneral','notesGameplay','notesGameplay2','size','crc32','sha1','sha256']
HEX64=re.compile('[0-9a-fA-F]{64}\\Z')
HEX40=re.compile('[0-9a-fA-F]{40}\\Z')
URL=re.compile(r'https?://[^\s\r\n]+')
FPS_NOTE = re.compile(r'\blimit\s+fps\s+to\s+(15|30|60)\b', re.IGNORECASE)
QUEUED_PAINT_NOTE = re.compile(r'(?:^|[;\n])\s*queue\s+repaint\s+calls\s*(?=$|[;\n])', re.IGNORECASE)
YIELD_AS_SLEEP_NOTE = re.compile(r'(?:^|[;\n])\s*sleep\s+on\s+thread\s+yield\s*(?=$|[;\n])', re.IGNORECASE)
ROTATE_NOTE = re.compile(r'(?:^|[;\n])\s*rotate(?:\s*:\s*on|\s*&\s*swap)?\s*(?=$|[;\n])', re.IGNORECASE)
SWAP_RESOLUTION_NOTE = re.compile(r'(?:^|[;\n])\s*rotate\s*&\s*swap\s*(?=$|[;\n])', re.IGNORECASE)
UNPLAYABLE_NOTE = re.compile(r'\bunplayable\b', re.IGNORECASE)
HAREM_FAMILY = re.compile(r'^(HA-G[0-9]{2})(?:-([a-z]+))?$', re.IGNORECASE)
SOT_FAMILY = re.compile(r'^(SoT-G0[12])(?:-([a-z]+))?$', re.IGNORECASE)
WW_FAMILY = re.compile(r'^(WW-G0[12])(?:-([a-z]+))?$', re.IGNORECASE)
T2T_FAMILY = re.compile(r'^(T2T-G0[123])(?:-([a-z]+))?$', re.IGNORECASE)
CLASSIC_FAMILY = re.compile(r'^(Classic-G0[1-4])(?:-([a-z]+))?$', re.IGNORECASE)
CLASSIC_T2T_FAMILY = re.compile(r'^(C\+T2T-G0[12])(?:-([a-z]+))?$', re.IGNORECASE)
PRINCE_2008_FAMILY = re.compile(r'^(2008-G00[123])(?:-([a-z]+))?$', re.IGNORECASE)
TFS_FAMILY = re.compile(r'^(TFS-G00[123])(?:-([a-z]+))?$', re.IGNORECASE)
HAREM_PREVIEWS = {
    'HA-G01': 'assets/previews/harem-g01.png',
    'HA-G02': 'assets/previews/harem-g02.png',
    'HA-G03': 'assets/previews/harem-g03.png',
}
SOT_PREVIEWS = {
    'SoT-G01': 'assets/previews/sot-g01.png',
    'SoT-G02': 'assets/previews/sot-g02.png',
}
WW_PREVIEWS = {
    'WW-G01': 'assets/previews/ww-g01.png',
    'WW-G02': 'assets/previews/ww-g02.png',
}
T2T_PREVIEWS = {
    'T2T-G01': 'assets/previews/t2t-g01.png',
    'T2T-G02': 'assets/previews/t2t-g02.png',
    'T2T-G03': 'assets/previews/t2t-g03.png',
}
CLASSIC_PREVIEWS = {
    'Classic-G01': 'assets/previews/classic-g01.png',
    'Classic-G02': 'assets/previews/classic-g02.png',
    'Classic-G03': 'assets/previews/classic-g03.png',
    'Classic-G04': 'assets/previews/classic-g04.png',
}
CLASSIC_T2T_PREVIEWS = {
    'C+T2T-G01': 'assets/previews/t2t-classic-g01.png',
    'C+T2T-G02': 'assets/previews/t2t-classic-g02.png',
}
PRINCE_2008_PREVIEWS = {
    '2008-G001': 'assets/previews/2008-g01.png',
    '2008-G002': 'assets/previews/2008-g02.png',
    '2008-G003': 'assets/previews/2008-g03.png',
}
TFS_PREVIEWS = {
    'TFS-G001': 'assets/previews/tfs-g01.png',
    'TFS-G002': 'assets/previews/tfs-g02.png',
    'TFS-G003': 'assets/previews/tfs-g03.png',
}
# Only these collections have reviewed gameplay families and preview images.
# Legacy workbooks keep letter suffixes; migrated workbooks derive level-count subdivisions.
FAMILY_CONFIG = {
    'Harem Adventures': (HAREM_FAMILY, 'HA-G', HAREM_PREVIEWS),
    'SoT': (SOT_FAMILY, 'SoT-G', SOT_PREVIEWS),
    'WW': (WW_FAMILY, 'WW-G', WW_PREVIEWS),
    'T2T': (T2T_FAMILY, 'T2T-G', T2T_PREVIEWS),
    'Classic': (CLASSIC_FAMILY, 'Classic-G', CLASSIC_PREVIEWS),
    'Classic + T2T': (CLASSIC_T2T_FAMILY, 'C+T2T-G', CLASSIC_T2T_PREVIEWS),
    '2008': (PRINCE_2008_FAMILY, '2008-G', PRINCE_2008_PREVIEWS),
    'TFS': (TFS_FAMILY, 'TFS-G', TFS_PREVIEWS),
}

# Manufacturer names explicitly supported by the bundled FreeJ2ME phone menu.
# Unsupported brands are recognized to avoid choosing a profile for mixed lists.
PHONE_TYPES = {
    'Nokia': r'\bnokia\b',
    'Siemens': r'\bsiemens\b',
    'Motorola': r'\bmotorola\b',
    'SonyEricsson': r'\bsony[\s-]*ericsson\b',
    'LG': r'\blg\b',
}
OTHER_MANUFACTURERS = re.compile(
    r'\b(?:samsung|alcatel|sagem|sharp|panasonic|philips|nec|benq|'
    r'blackberry|htc|huawei|zte|sanyo|toshiba|kyocera|pantech|'
    r'vodafone|fujitsu|mitsubishi|ericsson|sony)\b', re.IGNORECASE)


def classify_device(device):
    """Infer a single supported manufacturer, not a particular phone model."""
    text = device or ''
    matches = [name for name, pattern in PHONE_TYPES.items()
               if re.search(pattern, text, re.IGNORECASE)]
    # Remove recognized brands before checking unsupported names, so Sony
    # Ericsson is not mistaken for separate Sony and Ericsson manufacturers.
    for pattern in PHONE_TYPES.values():
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    if len(matches) == 1 and not OTHER_MANUFACTURERS.search(text):
        return matches[0]
    return None


def classify_other_type(notes_general):
    """Display category for an Other build; independent of playback flags."""
    text = notes_general or ''
    if re.search(r'\bsega\s+master\s+system\b', text, re.IGNORECASE):
        return 'Sega Master System Version'
    if re.search(r'\bNES\b', text, re.IGNORECASE):
        return 'NES Version'
    if re.search(r'\b(?:GB\s*/\s*GBC|Game\s*Boy\s*/\s*(?:Game\s*Boy\s*)?Color)\b', text, re.IGNORECASE):
        return 'Game Boy / Game Boy Color Version'
    if re.search(r'\b(?:GBC|Game\s*Boy\s+Color)\b', text, re.IGNORECASE):
        return 'Game Boy Color Version'
    if re.search(r'\b(?:GB|Game\s*Boy)\s+Version\b', text, re.IGNORECASE):
        return 'Game Boy Version'
    if re.search(r'\btrivia\b', text, re.IGNORECASE):
        return 'Trivia Game'
    if re.search(r'\b(?:mod|reskin)\b', text, re.IGNORECASE):
        return 'Mod / Reskin'
    return 'Other'


def classify_notes(notes):
    """Extract playback hints from all three free-text Notes fields."""
    joined = '\n'.join(n for n in notes if n)
    limits = {int(m) for m in FPS_NOTE.findall(joined)}
    if len(limits) > 1:
        raise ValueError('conflicting FPS limits: ' + ', '.join(map(str, sorted(limits))))
    return bool(UNPLAYABLE_NOTE.search(joined)), (next(iter(limits)) if limits else None)


def classify_queued_paint(notes):
    """Opt in using a standalone directive (line or semicolon-separated note)."""
    return any(QUEUED_PAINT_NOTE.search(note) for note in notes if note)


def classify_yield_as_sleep(notes):
    return any(YIELD_AS_SLEEP_NOTE.search(note) for note in notes if note)


def classify_rotate(notes):
    return any(ROTATE_NOTE.search(note) for note in notes if note)


def classify_swap_resolution(notes):
    return any(SWAP_RESOLUTION_NOTE.search(note) for note in notes if note)


def classify_phone_override(notes):
    """Explicit playback profile, independent of historical device metadata."""
    names = {name.lower(): name for name in PHONE_TYPES}
    matches = set()
    for note in notes:
        for part in re.split(r'[;\n]', note or ''):
            match = re.fullmatch(r'\s*phone\s+type\s*:\s*(.*?)\s*', part, re.IGNORECASE)
            if match:
                profile = names.get(match.group(1).lower())
                if profile is None:
                    raise ValueError('unsupported phone type: ' + match.group(1))
                matches.add(profile)
    if len(matches) > 1:
        raise ValueError('conflicting phone types: ' + ', '.join(sorted(matches)))
    return next(iter(matches), None)


def as_text(value):
    return '' if value is None else str(value).strip()

CAMPAIGN_FIELDS = {
    'legacyGroup': 'Legacy Gameplay Group',
    'campaignLevels': 'Campaign Levels',
    'campaignVariant': 'Campaign Variant',
    'campaignStatus': 'Campaign Status',
    'campaignVerification': 'Campaign Verification',
    'campaignEvidence': 'Campaign Evidence',
    'campaignContentBasis': 'Campaign Content Basis',
    'campaignRuntimeResult': 'Campaign Runtime Result',
    't2tCampaignLevels': 'T2T Campaign Levels',
    't2tCampaignVariant': 'T2T Campaign Variant',
    'campaignStoredMaps': 'Campaign Stored Maps',
    'campaignLoaderEntries': 'Campaign Loader Entries',
}
CAMPAIGN_NUMBERS = {'campaignLevels', 't2tCampaignLevels', 'campaignStoredMaps', 'campaignLoaderEntries'}


def campaign_number(text):
    if not text:
        return None
    if not re.fullmatch(r'[1-9][0-9]*(?:\.0+)?', text):
        raise ValueError(f'expected a positive whole number or blank, got {text!r}')
    return int(text.split('.')[0])


def gameplay_subgroup_suffix(sheet_name, family, campaign_levels, campaign_variant):
    """Distinguish CL-02/CL-04 only within Classic Standard Edition."""
    suffix = str(campaign_levels or 'unknown')
    if sheet_name == 'Classic' and family == 'Classic-G01' and campaign_levels == 8:
        suffix += {'CL-02': '-a', 'CL-04': '-b'}.get(campaign_variant.upper(), '')
    return suffix


def related_file_metadata(sheet_name, title, group, filename, platform, actual_game, device, name):
    """Support both the dedicated non-JAR columns and the unified workbook."""
    # Explicit legacy metadata wins when both layouts are present. In the
    # unified layout these values live in Device(s) and Applet Name.
    platform = platform or device
    actual_game = actual_game or name
    if not platform:
        extension = Path(filename).suffix.lower()
        platform = {'.apk': 'Android', '.cab': 'Windows Mobile'}.get(extension, '')
        # A SIS extension alone cannot identify the Symbian edition. Preserve
        # the reviewed classification of this specific file from issue #14.
        if sheet_name == 'SoT' and filename == 'SoT_176x208_for_6600.sis':
            platform = 'Symbian S60 2nd Edition'
    # These reviewed groups are versions of their collection's game, not
    # separate titles (unlike the 2008 HD and Zero ports).
    same_game_groups = {'SoT': {'SoT-NJ01'},
                        'TFS': {'TFS-G015', 'TFS-G019', 'TFS-NJ01'}}
    if not actual_game and group in same_game_groups.get(sheet_name, ()):
        actual_game = title
    return platform, actual_game


def resolve_related_crc_groups(related_files, game_builds, sheet_name, title, errors):
    by_crc = collections.defaultdict(list)
    for build in game_builds:
        by_crc[build['crc32'].upper()].append(build)
    for related in related_files:
        if related['collection'] != sheet_name:
            continue
        reference = related['group']
        # Group IDs remain supported; hash references are only for related non-JAR rows
        if not re.fullmatch(r'[0-9a-fA-F]{8}(?:\s*;\s*[0-9a-fA-F]{8})*', reference):
            continue
        crcs = list(dict.fromkeys(part.strip().upper() for part in reference.split(';')))
        location = f"{sheet_name}!A{related['sheetRow']}"
        invalid = [crc for crc in crcs if len(by_crc[crc]) != 1]
        if invalid:
            errors.append(f"{location}: missing or ambiguous related JAR CRC32: {', '.join(invalid)}")
            continue
        matches = [by_crc[crc][0] for crc in crcs]
        groups = {build['group'] for build in matches}
        if len(groups) != 1:
            errors.append(f"{location}: related JAR CRC32s resolve to different groups: {', '.join(sorted(groups))}")
            continue
        related['group'] = matches[0]['group']
        related['relatedBuildCrc32s'] = crcs
        related['actualGame'] = related['actualGame'] or title


def convert(input_path, output):
    w=load_workbook(input_path, read_only=True, data_only=True)
    games=[]; builds=[]; groups=[]; families=[]; related_files=[]; hashes=set(); errors=[]
    for sheet_name,slug,title,year,description in COLLECTIONS:
        if sheet_name == 'Other':
            if 'Other' in w.sheetnames and 'Needs review' in w.sheetnames:
                raise ValueError('Workbook contains both Other and Needs review; keep only one tab')
            source_sheet = 'Other' if 'Other' in w.sheetnames else 'Needs review'
        else:
            source_sheet = sheet_name
        s=w[source_sheet]
        rows=s.iter_rows(values_only=True)
        headers={as_text(v).lower():i for i,v in enumerate(next(rows)) if v}
        # Gameplay Group is a column name, not a fixed label.  For example,
        # both 'Gameplay Group' and 'Gameplay Group (experimental)' are valid.
        group_headers=[name for name in headers if name.startswith('gameplay group')]
        if sheet_name != 'Other':
            if not group_headers:
                raise ValueError(f'{sheet_name}: missing column whose header starts with Gameplay Group')
            if len(group_headers) > 1:
                raise ValueError(f'{sheet_name}: ambiguous Gameplay Group columns: {group_headers}')
        col={
          'group':group_headers[0] if group_headers else 'Gameplay Group', 'name':'Applet Name', 'displayTitle':'Title Screen Name',
          'version':'Applet Version','vendor':'Applet Author','cldc':'CLDC','midp':'MIDP',
          'resolution':'Screen Dimension','language':'Language','aboutName':'About section Name',
          'aboutVersion':'About section Version','aboutAuthor':'About section Author',
          'sourceFilenames':'Source filenames','oldFilename':'File name (according to old zip)',
          'archivePaths':'Archive paths','urls':'Internet Archive URLs','device':'Device(s)',
          'notesGeneral':'Notes (general)','notesGameplay':'Notes (gameplay)',
          'notesGameplay2':'Notes #2 (gameplay)','size':'Size (Bytes)',
          'crc32':'CRC32','sha1':'SHA-1','sha256':'SHA-256',
          # Only filled on non-JAR rows (native and Android versions).
          'platform':'Platform','actualGame':'Actual Game', **CAMPAIGN_FIELDS}
        migrated = 'campaign levels' in headers
        def cell(row,field):
            idx=headers.get(col[field].lower())
            return as_text(row[idx]) if idx is not None and idx < len(row) else ''
        assert 'sha-256' in headers, (sheet_name,'Unexpected sheet header')
        gbuilds=collections.OrderedDict(); game_builds=[]
        for sheet_row,row in enumerate(rows,2):
            if not any(as_text(x) for x in row): continue
            sha=cell(row,'sha256').lower(); sha1=cell(row,'sha1').lower()
            if not sha:
                filename=cell(row,'oldFilename') or cell(row,'sourceFilenames')
                if filename:
                    # Related JAR CRC32 references resolve after all builds are classified
                    # Direct group IDs (including non-JAR-only groups) still work
                    group = cell(row,'group')
                    platform, actual_game = related_file_metadata(
                        sheet_name, title, group, filename, cell(row,'platform'),
                        cell(row,'actualGame'), cell(row,'device'), cell(row,'name'))
                    related_files.append({'game':slug,'collection':sheet_name,
                        'filename':filename,'notes':cell(row,'notesGeneral'),
                        'group':group,'platform':platform,
                        'actualGame':actual_game,
                        'sheetRow':sheet_row,'type':'related non-JAR file'})
                continue
            if not HEX64.fullmatch(sha):
                errors.append(f'{sheet_name} row {sheet_row}: invalid SHA-256 {sha[:50]}'); continue
            if sha in hashes:
                errors.append(f'{sheet_name}!X{sheet_row}: duplicate SHA-256 {sha}'); continue
            if sha1 and not HEX40.fullmatch(sha1):
                errors.append(f'{sheet_name}!W{sheet_row}: invalid SHA-1 {sha1}'); continue
            hashes.add(sha)
            source=cell(row,'urls'); urls=list(dict.fromkeys(URL.findall(source)))
            size=cell(row,'size').replace(',','')
            # Excel may return whole byte counts as floats (e.g. 89208.0).
            if re.fullmatch(r'[0-9]+(?:\.0+)?', size):
                size=size.split('.',1)[0]
            if not re.fullmatch(r'[0-9]+', size) or int(size)<4:
                errors.append(f'{sheet_name}!U{sheet_row}: invalid byte size {size}'); continue
            values={field:cell(row,field) for field in FIELDS if field not in ('urls','size')}
            values.update(id=sha, sha256=sha, sha1=sha1, game=slug, collection=sheet_name,
                          urls=urls, size=int(size), sheetRow=sheet_row)
            if sheet_name=='Other':
                values['group']=f'NR-ROW{sheet_row:03d}' # Navigation key only; not a gameplay equivalence.
                values['unclassified']=True
                values['otherType'] = classify_other_type(values['notesGeneral'])
            elif not values['group']:
                errors.append(f'{sheet_name}!A{sheet_row}: missing gameplay group'); continue
            if migrated:
                try:
                    for field in CAMPAIGN_FIELDS:
                        text = cell(row, field)
                        values[field] = campaign_number(text) if field in CAMPAIGN_NUMBERS else text
                except ValueError as error:
                    errors.append(f'{sheet_name} row {sheet_row}: {error}'); continue
                if not values['campaignStatus']:
                    values['campaignStatus'] = 'Unknown'
                if not values['campaignVerification']:
                    values['campaignVerification'] = 'Unverified'
            values['phoneType'] = classify_device(values['device'])
            # Issue #42: verified Motorola key-code profile for this exact build.
            if sha == '3a914263e82ebec742e7bb031e7bac160623b94d31ba5e470dadfdb9d8fd2643':
                values['phoneType'] = 'Motorola'
            # These are independent build-level flags, never inherited from a group.
            notes = [values[k] for k in ('notesGeneral', 'notesGameplay', 'notesGameplay2')]
            try:
                values['unplayable'], values['fpsLimit'] = classify_notes(notes)
                override = classify_phone_override(notes)
                if override is not None:
                    values['phoneType'] = override
            except ValueError as error:
                errors.append(f'{sheet_name} row {sheet_row}: {error}'); continue
            if classify_queued_paint(notes):
                values['queuedPaint'] = True
            if classify_yield_as_sleep(notes):
                values['yieldAsSleep'] = True
            if classify_rotate(notes):
                values['rotate'] = True
            if classify_swap_resolution(notes):
                values['swapResolution'] = True
            if sheet_name in FAMILY_CONFIG:
                pattern, prefix, _previews = FAMILY_CONFIG[sheet_name]
                match = pattern.fullmatch(values['group'])
                if not match:
                    errors.append(f'{sheet_name}!A{sheet_row}: unrecognized gameplay family {values["group"]!r}'); continue
                # Family IDs vary in width: 2008 and TFS use G001/G002/G003,
                # while the older editions use G01/G02/etc.
                values['family'] = match.group(1)
                values['variant'] = (match.group(2) or '').lower()
                if migrated:
                    # The two-in-one pack's reviewed G01/G02 classifications are
                    # already its complete gameplay groups. Keep them intact;
                    # the two campaign lengths remain independently filterable.
                    values['legacyGroup'] = values['legacyGroup'] or values['group']
                    if sheet_name != 'Classic + T2T':
                        # Other migrated editions use level-count subgroups.
                        values['variant'] = gameplay_subgroup_suffix(
                            sheet_name, values['family'], values['campaignLevels'], values['campaignVariant'])
                        values['group'] = f"{values['family']}-{values['variant']}"
            if migrated and not values.get('unclassified'):
                main = values.get('family', values['group'])
                values['mainGameplayGroup'] = main
                suffix = gameplay_subgroup_suffix(
                    sheet_name, main, values['campaignLevels'], values['campaignVariant'])
                if sheet_name == 'Classic + T2T':
                    suffix += '+' + str(values['t2tCampaignLevels'] or 'unknown')
                values['campaignClassification'] = f'{main}-{suffix}'
            game_builds.append(values); builds.append(values)
            if values['group']: gbuilds.setdefault(values['group'], []).append(values)
        resolve_related_crc_groups(related_files, game_builds, sheet_name, title, errors)
        for gid, records in gbuilds.items():
            def distinct(prop): return list(dict.fromkeys(r[prop] for r in records if r[prop]))
            notes=list(dict.fromkeys(n for r in records for n in
                           (r['notesGameplay'],r['notesGameplay2']) if n))
            groups.append({'id':gid,'game':slug,'collection':sheet_name,'title':title,'unclassified':sheet_name=='Other',
                           'buildIds':[r['id'] for r in records],'count':len(records),
                           'resolutions':distinct('resolution'),'languages':distinct('language'),
                           'devices':distinct('device'),'vendors':distinct('vendor'),
                           'notes':notes})
        if sheet_name in FAMILY_CONFIG:
            previews = FAMILY_CONFIG[sheet_name][2]
            family_ids = dict.fromkeys(b['family'] for b in game_builds)
            # Numbered TfS editions stay in numerical order even if rows move.
            for fid in sorted(family_ids) if sheet_name == 'TFS' else family_ids:
                preview = previews.get(fid, '')
                members = [b for b in game_builds if b.get('family') == fid]
                if members:
                    families.append({'id':fid, 'game':slug, 'image':preview,
                                     'buildIds':[b['sha256'] for b in members],
                                     'count':len(members)})
        games.append({'id':slug,'sheet':sheet_name,'title':title,'year':year,
                      'description':description,'count':len(game_builds),'groups':(0 if sheet_name=='Other' else len(gbuilds)),
                      'resolutions':len(set(r['resolution'] for r in game_builds if r['resolution'])),
                      'languages':len(set(r['language'] for r in game_builds if r['language'])),
                      'ungrouped': sheet_name=='Other'})
    w.close()
    if errors: raise ValueError('\n'.join(errors[:100]))
    result={'schemaVersion':3,'source':input_path.name,
            'notice':'Research classifications and provisional campaign counts are imported from the supplied workbook. No JAR files are bundled.',
            'games':games, 'collections':[c[0] for c in COLLECTIONS],
            'stats':{'builds':len(builds),'groups':sum(not g['unclassified'] for g in groups),'games':len(games),
                     'resolutions':len(set(b['resolution'] for b in builds if b['resolution'])),
                     'languages':len(set(b['language'] for b in builds if b['language'])),
                     'linkedBuilds':sum(bool(b['urls']) for b in builds)},
            'groups':groups,'families':families,'builds':builds,'relatedFiles':related_files}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n', encoding='utf-8')
    print(json.dumps({'relatedNonJars':len(related_files),'total':result['stats'],'games':[{'sheet':g['sheet'],'builds':g['count'],'groups':g['groups']} for g in games]},ensure_ascii=False,indent=2))
    return result

if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('workbook',type=Path); p.add_argument('output',type=Path); a=p.parse_args()
 convert(a.workbook,a.output)
