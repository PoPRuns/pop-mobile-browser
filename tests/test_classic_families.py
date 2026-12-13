"""Classic four-edition overview, workbook mapping and regression checks."""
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


class ClassicFamiliesTests(unittest.TestCase):
    @staticmethod
    def workbook(groups_and_notes, migrated=False):
        wb = Workbook()
        wb.remove(wb.active)
        headers = BASE_HEADERS + (list(importer.CAMPAIGN_FIELDS.values()) if migrated else [])
        for sheet_name, *_ in importer.COLLECTIONS:
            wb.create_sheet(sheet_name).append(headers)
        sheet = wb['Classic']
        for i, (group, note) in enumerate(groups_and_notes, 1):
            record = {
                'Gameplay Group': group,
                'Applet Name': 'Prince of Persia Classic',
                'Applet Version': '1.0', 'Applet Author': 'Gameloft',
                'Screen Dimension': '240x320', 'Language': 'English',
                'Size (Bytes)': 168321, 'SHA-256': f'{i:064x}',
                'Notes (gameplay)': note,
            }
            if migrated:
                record.update({'Legacy Gameplay Group': group + '-original',
                               'Campaign Levels': i + 4,
                               'Campaign Variant': 'V' + str(i)})
            sheet.append([record.get(header) for header in headers])
        return wb

    @staticmethod
    def convert(wb, output=None):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'source.xlsm'
            output = output or Path(temp) / 'catalogue.json'
            wb.save(source)
            result = importer.convert(source, output)
            return result

    def test_legacy_subgroups_map_to_four_editions(self):
        wb = self.workbook([
            ('Classic-G01-a', ''),
            ('Classic-G01-b', 'Limit FPS to 15'),
            ('Classic-G02-a', 'Unplayable'),
            ('Classic-G03-a', ''),
            ('Classic-G04-b', 'Queue repaint calls'),
        ])
        data = self.convert(wb)
        builds = [b for b in data['builds'] if b['game'] == 'classic']
        families = [f for f in data['families'] if f['game'] == 'classic']
        self.assertEqual([f['id'] for f in families],
                         ['Classic-G01', 'Classic-G02', 'Classic-G03', 'Classic-G04'])
        self.assertEqual([f['count'] for f in families], [2, 1, 1, 1])
        self.assertEqual([b['group'] for b in builds],
                         ['Classic-G01-a', 'Classic-G01-b', 'Classic-G02-a',
                          'Classic-G03-a', 'Classic-G04-b'])
        self.assertEqual([b['family'] for b in builds],
                         ['Classic-G01', 'Classic-G01', 'Classic-G02', 'Classic-G03', 'Classic-G04'])
        self.assertEqual([b['variant'] for b in builds], ['a', 'b', 'a', 'a', 'b'])
        self.assertEqual(builds[1]['fpsLimit'], 15)
        self.assertTrue(builds[2]['unplayable'])
        self.assertTrue(builds[4]['queuedPaint'])

    def test_current_migrated_workbook_keeps_campaign_variants(self):
        wb = self.workbook([(f'Classic-G0{i}', '') for i in range(1, 5)], migrated=True)
        data = self.convert(wb)
        builds = [b for b in data['builds'] if b['game'] == 'classic']
        self.assertEqual([b['group'] for b in builds],
                         ['Classic-G01-5', 'Classic-G02-6', 'Classic-G03-7', 'Classic-G04-8'])
        self.assertEqual([b['family'] for b in builds],
                         ['Classic-G01', 'Classic-G02', 'Classic-G03', 'Classic-G04'])
        self.assertEqual([b['variant'] for b in builds], ['5', '6', '7', '8'])
        self.assertEqual([b['legacyGroup'] for b in builds],
                         [f'Classic-G0{i}-original' for i in range(1, 5)])

    def test_classic_eight_level_content_variants_get_letter_suffixes(self):
        wb = self.workbook([
            ('Classic-G01', ''), ('Classic-G01', ''),
            ('Classic-G02', ''), ('Classic-G02', ''),
            ('Classic-G01', ''), ('Classic-G04', ''),
        ], migrated=True)
        sheet = wb['Classic']
        headers = [cell.value for cell in sheet[1]]
        level_col = headers.index('Campaign Levels') + 1
        variant_col = headers.index('Campaign Variant') + 1
        cases = [(8, 'CL-02'), (8, 'CL-04'), (8, 'CL-02'),
                 (8, 'CL-04'), (14, 'CL-01'), (6, 'CL-12')]
        for row_number, (levels, variant) in enumerate(cases, 2):
            sheet.cell(row_number, level_col, levels)
            sheet.cell(row_number, variant_col, variant)

        data = self.convert(wb)
        builds = [b for b in data['builds'] if b['game'] == 'classic']
        self.assertEqual([b['group'] for b in builds], [
            'Classic-G01-8-a', 'Classic-G01-8-b',
            'Classic-G02-8', 'Classic-G02-8', 'Classic-G01-14', 'Classic-G04-6',
        ])
        self.assertEqual([b['variant'] for b in builds],
                         ['8-a', '8-b', '8', '8', '14', '6'])
        groups = [g for g in data['groups'] if g['game'] == 'classic']
        self.assertEqual([g['id'] for g in groups], [
            'Classic-G01-8-a', 'Classic-G01-8-b',
            'Classic-G02-8', 'Classic-G01-14', 'Classic-G04-6',
        ])
        self.assertEqual([g['count'] for g in groups], [1, 1, 2, 1, 1])
        self.assertEqual([b['campaignClassification'] for b in builds],
                         [b['group'] for b in builds])
        self.assertEqual([b['campaignVariant'] for b in builds],
                         [v for _, v in cases])
        self.assertEqual([b['family'] for b in builds],
                         ['Classic-G01', 'Classic-G01', 'Classic-G02',
                          'Classic-G02', 'Classic-G01', 'Classic-G04'])

    def test_rejects_unknown_edition_without_overwriting_catalogue(self):
        wb = self.workbook([('Classic-G05', '')])
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'source.xlsm'
            output = Path(temp) / 'catalogue.json'
            wb.save(source)
            output.write_text('existing catalogue')
            with self.assertRaisesRegex(ValueError, 'unrecognized gameplay family'):
                importer.convert(source, output)
            self.assertEqual(output.read_text(), 'existing catalogue')

    def test_live_catalogue_matches_classic_edition_preview_files(self):
        data = json.loads((ROOT / 'data/catalogue.json').read_text(encoding='utf-8'))
        builds = [b for b in data['builds'] if b['game'] == 'classic']
        families = [f for f in data['families'] if f['game'] == 'classic']
        self.assertTrue(builds)
        self.assertEqual([f['id'] for f in families],
                         ['Classic-G01', 'Classic-G02', 'Classic-G03', 'Classic-G04'])
        # Counts can change when builds are reclassified in the workbook.
        self.assertEqual(sum(f['count'] for f in families), len(builds))
        self.assertTrue(all(f['count'] > 0 for f in families))
        for family in families:
            members = [b for b in builds if b.get('family') == family['id']]
            self.assertEqual(family['count'], len(members))
            self.assertEqual(family['buildIds'], [b['sha256'] for b in members])
            self.assertTrue(all(b['group'].startswith(family['id']) for b in members))
            self.assertGreater((ROOT / family['image']).stat().st_size, 1000)
        self.assertEqual(data['stats']['builds'], len(data['builds']))

    def test_edition_cards_and_responsive_layout(self):
        js = (ROOT / 'assets/app.js').read_text(encoding='utf-8')
        css = (ROOT / 'assets/site.css').read_text(encoding='utf-8')
        for fid, label in [
            ('Classic-G01', 'Standard Edition'),
            ('Classic-G02', 'Compact Edition 1'),
            ('Classic-G03', 'Compact Edition 2'),
            ('Classic-G04', 'Alternate Edition'),
        ]:
            self.assertIn(f"'{fid}': '{label}'", js)
            self.assertIn(f"'{fid}': 'assets/previews/{fid.lower()}.png'", js)
        self.assertIn("classList.toggle('four-family-overview-mode', overviewMode && families.length === 4)", js)
        self.assertIn('body.four-family-overview-mode .family-grid', css)
        self.assertIn('repeat(4,minmax(0,1fr))', css)
        self.assertIn('repeat(2,minmax(0,1fr))', css)
        self.assertIn("$('family-back').addEventListener('click'", js)
        self.assertIn("'T2T-G03': 'Alternate Edition'", js)


if __name__ == '__main__':
    unittest.main()
