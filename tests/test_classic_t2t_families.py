"""Classic + The Two Thrones: two reviewed editions and their previews."""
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


class ClassicT2TFamiliesTests(unittest.TestCase):
    @staticmethod
    def workbook(groups, migrated=True):
        wb = Workbook()
        wb.remove(wb.active)
        headers = BASE_HEADERS + (list(importer.CAMPAIGN_FIELDS.values()) if migrated else [])
        for sheet_name, *_ in importer.COLLECTIONS:
            wb.create_sheet(sheet_name).append(headers)
        sheet = wb['Classic + T2T']
        for i, group in enumerate(groups, 1):
            record = {
                'Gameplay Group': group, 'Applet Name': 'Prince of Persia 2 in 1 Pack',
                'Screen Dimension': '176x208', 'Language': 'English',
                'Size (Bytes)': 123456, 'SHA-256': f'{i:064x}',
                'Notes (gameplay)': 'Unplayable' if i == 2 else '',
            }
            if migrated:
                record.update({
                    'Legacy Gameplay Group': f'C+T2T-OLD-{i:02}',
                    'Campaign Levels': 14 if i == 1 else 8,
                    'Campaign Variant': 'CL-01' if i == 1 else 'CL-02',
                    'T2T Campaign Levels': 7 if i == 1 else 9,
                    'T2T Campaign Variant': 'T2T-GRID-01' if i == 1 else 'T2T-GRID-03',
                })
            sheet.append([record.get(h) for h in headers])
        return wb

    @staticmethod
    def convert(wb, output=None):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'data.xlsm'
            wb.save(source)
            return importer.convert(source, output or Path(tmp) / 'catalogue.json')

    def test_two_editions_keep_workbook_groups_and_two_campaign_counts(self):
        data = self.convert(self.workbook(['C+T2T-G01', 'C+T2T-G01', 'C+T2T-G02']))
        builds = [b for b in data['builds'] if b['game'] == 'classic-two-thrones']
        families = [f for f in data['families'] if f['game'] == 'classic-two-thrones']
        self.assertEqual([f['id'] for f in families], ['C+T2T-G01', 'C+T2T-G02'])
        self.assertEqual([f['count'] for f in families], [2, 1])
        self.assertEqual([f['image'] for f in families], [
            'assets/previews/t2t-classic-g01.png', 'assets/previews/t2t-classic-g02.png'])
        self.assertEqual([b['family'] for b in builds],
                         ['C+T2T-G01', 'C+T2T-G01', 'C+T2T-G02'])
        self.assertEqual([b['group'] for b in builds],
                         ['C+T2T-G01', 'C+T2T-G01', 'C+T2T-G02'])
        self.assertEqual([b['campaignClassification'] for b in builds],
                         ['C+T2T-G01-14+7', 'C+T2T-G01-8+9', 'C+T2T-G02-8+9'])
        self.assertEqual([b['t2tCampaignLevels'] for b in builds], [7, 9, 9])
        self.assertEqual([b['legacyGroup'] for b in builds],
                         [f'C+T2T-OLD-{i:02}' for i in range(1, 4)])
        self.assertTrue(builds[1]['unplayable'])
        self.assertFalse(builds[0]['unplayable'])

    def test_legacy_workbook_keeps_edition_grouping(self):
        data = self.convert(self.workbook(['C+T2T-G01-a', 'C+T2T-G02-b'], migrated=False))
        builds = [b for b in data['builds'] if b['game'] == 'classic-two-thrones']
        self.assertEqual([b['group'] for b in builds], ['C+T2T-G01-a', 'C+T2T-G02-b'])
        self.assertEqual([b['family'] for b in builds], ['C+T2T-G01', 'C+T2T-G02'])
        self.assertEqual([b['variant'] for b in builds], ['a', 'b'])

    def test_unknown_family_rejected_without_overwriting_existing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'data.xlsm'
            target = Path(tmp) / 'catalogue.json'
            self.workbook(['C+T2T-G03']).save(source)
            target.write_text('untouched')
            with self.assertRaisesRegex(ValueError, 'unrecognized gameplay family'):
                importer.convert(source, target)
            self.assertEqual(target.read_text(), 'untouched')

    def test_real_catalogue_previews_and_hashes(self):
        data = json.loads((ROOT / 'data/catalogue.json').read_text(encoding='utf-8'))
        builds = [b for b in data['builds'] if b['game'] == 'classic-two-thrones']
        families = [f for f in data['families'] if f['game'] == 'classic-two-thrones']
        self.assertTrue(builds)
        self.assertEqual([f['id'] for f in families], ['C+T2T-G01', 'C+T2T-G02'])
        self.assertEqual(sum(f['count'] for f in families), len(builds))
        self.assertEqual(data['stats']['builds'], len(data['builds']))
        for f in families:
            members = [b for b in builds if b['family'] == f['id']]
            self.assertEqual(f['buildIds'], [b['sha256'] for b in members])
            self.assertEqual(f['count'], len(members))
            self.assertEqual(set(b['group'] for b in members), {f['id']})
            self.assertGreater((ROOT / f['image']).stat().st_size, 1000)
        self.assertEqual(len({b['sha256'] for b in data['builds']}), len(data['builds']))

    def test_two_preview_cards_and_static_cache_version(self):
        js = (ROOT / 'assets/app.js').read_text(encoding='utf-8')
        html = (ROOT / 'catalogue.html').read_text(encoding='utf-8')
        for fid, label, image in [
            ('C+T2T-G01', 'Standard Edition', 't2t-classic-g01.png'),
            ('C+T2T-G02', 'Compact Edition', 't2t-classic-g02.png'),
        ]:
            self.assertIn(f"'{fid}': '{label}'", js)
            self.assertIn(f"'{fid}': 'assets/previews/{image}'", js)
        self.assertIn("classList.toggle('two-family-overview-mode', overviewMode && families.length === 2)", js)
        self.assertIn("$('family-back').addEventListener('click'", js)
        self.assertIn('app.js?v=2008-editions-1', html)


if __name__ == '__main__':
    unittest.main()
