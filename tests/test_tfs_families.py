"""TfS: numbered editions, campaign subdivisions and related-file integrity."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from tools import import_pop_workbook as importer

ROOT = Path(__file__).resolve().parents[1]


class TfsFamiliesTests(unittest.TestCase):
    def test_import_numbered_editions_and_related_files(self):
        headers = ['Gameplay Group', 'Applet Name', 'Screen Dimension', 'Language',
                   'Source filenames', 'Device(s)', 'Notes (general)',
                   'Size (Bytes)', 'CRC32', 'SHA-256', *importer.CAMPAIGN_FIELDS.values()]
        wb = Workbook()
        wb.remove(wb.active)
        for sheet, *_ in importer.COLLECTIONS:
            wb.create_sheet(sheet).append(headers)
        sheet = wb['TFS']

        def add(**record):
            sheet.append([record.get(h) for h in headers])

        # Out-of-order workbook rows must still produce Edition 1, 2, 3.
        for i, (edition, levels) in enumerate([(3, 5), (2, 7), (1, 7), (2, 9)], 1):
            add(**{'Gameplay Group': f'TFS-G00{edition}', 'Applet Name': 'PoP',
                   'Screen Dimension': '240x320', 'Language': 'English',
                   'Size (Bytes)': 100, 'CRC32': f'{i:08X}', 'SHA-256': f'{i:064x}',
                   'Legacy Gameplay Group': f'TFS-G{10+i:03}', 'Campaign Levels': levels,
                   'Campaign Variant': f'TFS-GRID-{i:02}',
                   'Notes (general)': 'Unplayable' if i == 3 else ''})
        add(**{'Gameplay Group': '00000002', 'Source filenames': 'port.apk',
               'Device(s)': 'Android'})
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp) / 'source.xlsm', Path(tmp) / 'catalogue.json'
            wb.save(source)
            with contextlib.redirect_stdout(io.StringIO()):
                data = importer.convert(source, dest)
            families = data['families']
            self.assertEqual([f['id'] for f in families], ['TFS-G001', 'TFS-G002', 'TFS-G003'])
            self.assertEqual([f['count'] for f in families], [1, 2, 1])
            self.assertEqual([b['group'] for b in data['builds']],
                             ['TFS-G003-5', 'TFS-G002-7', 'TFS-G001-7', 'TFS-G002-9'])
            self.assertEqual([b['campaignClassification'] for b in data['builds']],
                             [b['group'] for b in data['builds']])
            self.assertEqual([b['legacyGroup'] for b in data['builds']],
                             [f'TFS-G{i:03}' for i in range(11, 15)])
            self.assertTrue(data['builds'][2]['unplayable'])
            self.assertEqual(data['relatedFiles'][0]['group'], 'TFS-G002-7')
            self.assertEqual(data['relatedFiles'][0]['relatedBuildCrc32s'], ['00000002'])
            # Invalid classifications cannot silently disappear from the overview.
            previous = dest.read_bytes()
            sheet['A2'] = 'TFS-G004'
            wb.save(source)
            with self.assertRaisesRegex(ValueError, 'unrecognized gameplay family'):
                importer.convert(source, dest)
            self.assertEqual(dest.read_bytes(), previous)
        wb.close()

    def test_live_catalogue_family_membership_and_previews(self):
        data = json.loads((ROOT / 'data/catalogue.json').read_text(encoding='utf-8'))
        builds = [b for b in data['builds'] if b['game'] == 'tfs']
        families = [f for f in data['families'] if f['game'] == 'tfs']
        self.assertTrue(builds)
        self.assertEqual([f['id'] for f in families], ['TFS-G001', 'TFS-G002', 'TFS-G003'])
        self.assertEqual(sum(f['count'] for f in families), len(builds))
        self.assertEqual({b['family'] for b in builds}, {f['id'] for f in families})
        for family in families:
            members = [b for b in builds if b['family'] == family['id']]
            self.assertEqual(family['buildIds'], [b['sha256'] for b in members])
            self.assertEqual(family['count'], len(members))
            self.assertTrue(all(b['group'].startswith(family['id'] + '-') for b in members))
            self.assertTrue((ROOT / family['image']).is_file())
