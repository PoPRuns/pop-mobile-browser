"""The Two Thrones version-card mapping and workbook import regressions."""
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from tools import import_pop_workbook as importer

ROOT = Path(__file__).resolve().parents[1]
HEADERS = [
    'Gameplay Group', 'Applet Name', 'Title Screen Name',
    'Applet Version', 'Applet Author', 'CLDC', 'MIDP', 'Screen Dimension',
    'Language', 'About section Name', 'About section Version',
    'About section Author', 'Source filenames',
    'File name (according to old zip)', 'Archive paths',
    'Internet Archive URLs', 'Device(s)', 'Notes (general)',
    'Notes (gameplay)', 'Notes #2 (gameplay)', 'Size (Bytes)',
    'CRC32', 'SHA-1', 'SHA-256',
]


class TwoThronesFamilyTests(unittest.TestCase):
    @staticmethod
    def workbook(groups_and_notes):
        wb = Workbook()
        wb.remove(wb.active)
        for sheet_name, *_ in importer.COLLECTIONS:
            wb.create_sheet(sheet_name).append(HEADERS)
        ws = wb['T2T']
        for i, (group, note) in enumerate(groups_and_notes, 1):
            record = [''] * len(HEADERS)
            record[0] = group
            record[1] = 'Prince of Persia: The Two Thrones'
            record[3:5] = ['1.0', 'Gameloft']
            record[7:9] = ['176x208', 'English']
            record[19] = note
            record[20] = 123456
            record[23] = f'{i:064x}'
            ws.append(record)
        return wb

    def test_import_preserves_subgroups_and_playback_notes(self):
        wb = self.workbook([
            ('T2T-G01-a', ''),
            ('T2T-G01-b', 'Limit FPS to 30'),
            ('T2T-G02-a', 'Unplayable'),
            ('T2T-G03-c', ''),
            ('T2T-G03-d', 'Queue repaint calls'),
        ])
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / 'test.xlsm', Path(temp) / 'data.json'
            wb.save(source)
            data = importer.convert(source, output)
            self.assertTrue(output.exists())
        builds = [b for b in data['builds'] if b['game'] == 'two-thrones']
        families = [f for f in data['families'] if f['game'] == 'two-thrones']
        self.assertEqual([f['id'] for f in families], ['T2T-G01', 'T2T-G02', 'T2T-G03'])
        self.assertEqual([f['count'] for f in families], [2, 1, 2])
        self.assertEqual([f['image'] for f in families], [
            'assets/previews/t2t-g01.png', 'assets/previews/t2t-g02.png',
            'assets/previews/t2t-g03.png'])
        self.assertEqual([b['family'] for b in builds],
                         ['T2T-G01', 'T2T-G01', 'T2T-G02', 'T2T-G03', 'T2T-G03'])
        self.assertEqual([b['variant'] for b in builds], ['a', 'b', 'a', 'c', 'd'])
        self.assertEqual([b['group'] for b in builds], [
            'T2T-G01-a', 'T2T-G01-b', 'T2T-G02-a', 'T2T-G03-c', 'T2T-G03-d'])
        self.assertEqual([b['unplayable'] for b in builds], [False, False, True, False, False])
        self.assertEqual([b['fpsLimit'] for b in builds], [None, 30, None, None, None])
        self.assertTrue(builds[-1]['queuedPaint'])

    def test_unrecognized_family_rejected_without_overwriting(self):
        wb = self.workbook([('T2T-G04-a', '')])
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / 'test.xlsm', Path(temp) / 'catalogue.json'
            wb.save(source)
            with self.assertRaisesRegex(ValueError, 'unrecognized gameplay family'):
                importer.convert(source, output)
            self.assertFalse(output.exists())

    def test_live_catalogue_family_integrity_and_preview_files(self):
        data = json.loads((ROOT / 'data/catalogue.json').read_text(encoding='utf-8'))
        builds = [b for b in data['builds'] if b['game'] == 'two-thrones']
        families = [f for f in data['families'] if f['game'] == 'two-thrones']
        self.assertEqual([f['id'] for f in families], ['T2T-G01', 'T2T-G02', 'T2T-G03'])
        self.assertEqual(sum(f['count'] for f in families), len(builds))
        for family in families:
            members = [b for b in builds if b['family'] == family['id']]
            self.assertEqual(len(members), family['count'])
            self.assertEqual([b['sha256'] for b in members], family['buildIds'])
            self.assertTrue(all(b['group'].startswith(family['id']) for b in members))
            self.assertGreater((ROOT / family['image']).stat().st_size, 1000)

    def test_edition_labels_and_navigation_are_consistent(self):
        js = (ROOT / 'assets/app.js').read_text(encoding='utf-8')
        for fid, label in [
            ('T2T-G01', 'Standard Edition'),
            ('T2T-G02', 'Compact Edition'),
            ('T2T-G03', 'Alternate Edition'),
        ]:
            self.assertIn(f"'{fid}': '{label}'", js)
            self.assertIn(f"'{fid}': 'assets/previews/{fid.lower()}.png'", js)
        self.assertIn("'two-thrones': 'THE TWO THRONES'", js)
        self.assertIn('const hasFamilies = families.length > 0;', js)
        self.assertIn('family-overview-mode', js)
        self.assertIn("$('family-back').addEventListener('click'", js)
        self.assertIn("'HA-G03': 'Alternate Edition'", js)
        self.assertIn("'SoT-G02': 'Compact Edition'", js)
        self.assertIn("'WW-G02': 'Compact Edition'", js)
        # Cards show each family's full JAR count, not only currently visible builds.
        self.assertIn('const members = state.data.builds.filter(b => b.family === family.id);', js)
        self.assertIn('${members.length} JAR builds', js)
        self.assertNotIn('visible JAR builds', js)


if __name__ == '__main__':
    unittest.main()
