"""Prince of Persia (2008): three reviewed editions and workbook-backed previews."""
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from tools import import_pop_workbook as importer

ROOT = Path(__file__).resolve().parents[1]
BASE_HEADERS = [
    'Gameplay Group', 'Applet Name', 'Title Screen Name',
    'Applet Version', 'Applet Author', 'CLDC', 'MIDP', 'Screen Dimension',
    'Language', 'About section Name', 'About section Version',
    'About section Author', 'Source filenames',
    'File name (according to old zip)', 'Archive paths',
    'Internet Archive URLs', 'Device(s)', 'Notes (general)',
    'Notes (gameplay)', 'Notes #2 (gameplay)', 'Size (Bytes)',
    'CRC32', 'SHA-1', 'SHA-256',
]


class Prince2008FamiliesTests(unittest.TestCase):
    @staticmethod
    def workbook(groups, migrated=True):
        wb = Workbook()
        wb.remove(wb.active)
        headers = BASE_HEADERS + (list(importer.CAMPAIGN_FIELDS.values()) if migrated else [])
        for sheet_name, *_ in importer.COLLECTIONS:
            wb.create_sheet(sheet_name).append(headers)
        sheet = wb['2008']
        for i, (group, length, note) in enumerate(groups, 1):
            record = {
                'Gameplay Group': group,
                'Applet Name': 'Prince of Persia',
                'Applet Version': '1.0', 'Applet Author': 'Gameloft',
                'Screen Dimension': '240x320' if group == '2008-G001' else '128x160',
                'Language': 'English',
                'Size (Bytes)': 165432,
                'SHA-256': f'{i:064x}',
                'Notes (gameplay)': note,
            }
            if migrated:
                record.update({
                    'Legacy Gameplay Group': f'2008-G{i + 20:03}',
                    'Campaign Levels': length,
                    'Campaign Variant': f'2008-GRID-{i:02}',
                })
            sheet.append([record.get(header) for header in headers])
        return wb

    @staticmethod
    def convert(wb, output=None):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'source.xlsm'
            wb.save(source)
            return importer.convert(source, output or Path(temp) / 'catalogue.json')

    def test_import_migrated_edition_groups_and_campaign_lengths(self):
        data = self.convert(self.workbook([
            ('2008-G001', 11, ''),
            ('2008-G001', 9, 'Limit FPS to 15'),
            ('2008-G002', 7, 'Unplayable'),
            ('2008-G003', 6, 'Demo'),
        ]))
        builds = [b for b in data['builds'] if b['game'] == 'prince-2008']
        families = [f for f in data['families'] if f['game'] == 'prince-2008']
        self.assertEqual([b['family'] for b in builds],
                         ['2008-G001', '2008-G001', '2008-G002', '2008-G003'])
        self.assertEqual([b['group'] for b in builds],
                         ['2008-G001-11', '2008-G001-9', '2008-G002-7', '2008-G003-6'])
        self.assertEqual([b['legacyGroup'] for b in builds],
                         ['2008-G021', '2008-G022', '2008-G023', '2008-G024'])
        self.assertEqual([b['campaignClassification'] for b in builds],
                         [b['group'] for b in builds])
        self.assertEqual([f['id'] for f in families], ['2008-G001', '2008-G002', '2008-G003'])
        self.assertEqual([f['count'] for f in families], [2, 1, 1])
        self.assertEqual([f['image'] for f in families], [
            'assets/previews/2008-g01.png', 'assets/previews/2008-g02.png',
            'assets/previews/2008-g03.png'])
        self.assertEqual([b['unplayable'] for b in builds], [False, False, True, False])
        self.assertEqual([b['fpsLimit'] for b in builds], [None, 15, None, None])

    def test_legacy_suffixes_still_import(self):
        data = self.convert(self.workbook([
            ('2008-G001-a', None, ''), ('2008-G002-b', None, ''),
            ('2008-G003-c', None, ''),
        ], migrated=False))
        builds = [b for b in data['builds'] if b['game'] == 'prince-2008']
        self.assertEqual([b['group'] for b in builds],
                         ['2008-G001-a', '2008-G002-b', '2008-G003-c'])
        self.assertEqual([b['variant'] for b in builds], ['a', 'b', 'c'])
        self.assertEqual([b['family'] for b in builds],
                         ['2008-G001', '2008-G002', '2008-G003'])

    def test_unrecognized_edition_rejected_without_overwriting_data(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'source.xlsm'
            dest = Path(temp) / 'catalogue.json'
            self.workbook([('2008-G004', 7, '')]).save(source)
            dest.write_text('existing catalogue')
            with self.assertRaisesRegex(ValueError, 'unrecognized gameplay family'):
                importer.convert(source, dest)
            self.assertEqual(dest.read_text(), 'existing catalogue')

    def test_live_catalogue_and_previews(self):
        data = json.loads((ROOT / 'data/catalogue.json').read_text(encoding='utf-8'))
        builds = [b for b in data['builds'] if b['game'] == 'prince-2008']
        families = [f for f in data['families'] if f['game'] == 'prince-2008']
        self.assertTrue(builds, 'The 2008 catalogue must contain builds')
        self.assertEqual([f['id'] for f in families], ['2008-G001', '2008-G002', '2008-G003'])
        self.assertEqual({b['family'] for b in builds}, {f['id'] for f in families})
        self.assertEqual(sum(f['count'] for f in families), len(builds))
        for family in families:
            self.assertGreater(family['count'], 0)
            members = [b for b in builds if b.get('family') == family['id']]
            self.assertEqual(family['count'], len(members))
            self.assertEqual(family['buildIds'], [b['sha256'] for b in members])
            self.assertTrue(all(b['group'].startswith(family['id'] + '-') for b in members))
            self.assertGreater((ROOT / family['image']).stat().st_size, 1000)
        self.assertEqual(len({b['sha256'] for b in data['builds']}), len(data['builds']))
        self.assertEqual(data['stats']['builds'], len(data['builds']))

    def test_site_shows_three_previews_and_preserves_other_editions(self):
        js = (ROOT / 'assets/app.js').read_text(encoding='utf-8')
        html = (ROOT / 'catalogue.html').read_text(encoding='utf-8')
        for fid, label, file in [
            ('2008-G001', 'Standard Edition', '2008-g01.png'),
            ('2008-G002', 'Compact Edition', '2008-g02.png'),
            ('2008-G003', 'Alternate Edition', '2008-g03.png'),
        ]:
            self.assertIn(f"'{fid}': '{label}'", js)
            self.assertIn(f"'{fid}': 'assets/previews/{file}'", js)
        self.assertIn("'Classic-G04': 'Alternate Edition'", js)
        self.assertIn("'T2T-G03': 'Alternate Edition'", js)
        self.assertIn("'prince-2008': 'PRINCE OF PERSIA (2008)'", js)
        self.assertIn('family-overview-mode', js)
        self.assertIn("$('family-back').addEventListener('click'", js)
        self.assertIn('app.js?v=2008-editions-1', html)


if __name__ == '__main__':
    unittest.main()
