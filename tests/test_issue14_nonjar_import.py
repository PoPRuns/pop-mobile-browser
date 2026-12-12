"""Issue #14: unified workbook columns preserve reviewed non-JAR metadata."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from tools.import_pop_workbook import COLLECTIONS, convert


class NonJarImportTests(unittest.TestCase):
    def test_legacy_and_unified_layouts_produce_same_catalogue(self):
        # sheet, group, filename, platform, actual game, unified device/name
        cases = [
            ('SoT', 'SoT-NJ01', 'SoT_176x208_for_6600.sis',
             'Symbian S60 2nd Edition', 'Prince of Persia: The Sands of Time', '', ''),
            ('2008', '2008-NJ01', '2K8_176x208 (Nokia N91).sis',
             'Symbian S60 3rd Edition', 'Prince of Persia HD (2009)',
             'Symbian S60 3rd Edition', 'Prince of Persia HD (2009)'),
            ('2008', '2008-NJ02', '2K8_480x400 (HTC HD2, Leo).CAB',
             'Windows Mobile', 'Prince of Persia Zero', '', 'Prince of Persia Zero'),
            ('2008', '2008-G099', '2K8_480x800 (Nexus One).apk',
             'Android', 'Prince of Persia (2008)', '', 'Prince of Persia (2008)'),
            ('TFS', 'TFS-G015', 'TFS_320x240 (Samsung SGH-i617).CAB',
             'Windows Mobile', 'Prince of Persia: The Forgotten Sands', 'Windows Mobile', ''),
            ('TFS', 'TFS-NJ01', 'TFS_320x480 (SonyEricsson Xperia X8).apk',
             'Android', 'Prince of Persia: The Forgotten Sands', 'Android', ''),
            ('TFS', 'TFS-G019', 'TFS_480x800 (ZTE Skate).apk',
             'Android', 'Prince of Persia: The Forgotten Sands', '', ''),
        ]
        base = ['Gameplay Group', 'Applet Name', 'Device(s)',
                'File name (according to old zip)', 'Notes (general)',
                'Size (Bytes)', 'SHA-256']
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'workbook.xlsx'
            output = Path(tmp) / 'catalogue.json'
            results = []
            for legacy in (True, False):
                wb = Workbook()
                wb.remove(wb.active)
                for sheet, *_ in COLLECTIONS:
                    headers = base + (['Platform', 'Actual Game'] if legacy or sheet == 'Other' else [])
                    wb.create_sheet(sheet).append(headers)
                # A normal JAR still interprets Applet Name and Device(s) as before.
                jar = ['2008-G099', 'JAR name', 'Nokia', 'test.jar', '', 100, 'a' * 64]
                wb['2008'].append(jar)
                for sheet, group, filename, platform, title, device, name in cases:
                    row = [group, name, device, filename, 'Research note', None, None]
                    if legacy:
                        # Conflicting ordinary columns must not override explicit metadata.
                        row[1:3] = ['Old applet name', 'Old device description']
                        row += [platform, title]
                    wb[sheet].append(row)
                wb.save(source)
                wb.close()
                with contextlib.redirect_stdout(io.StringIO()):
                    results.append(convert(source, output))
            self.assertEqual(results[0], results[1])
            related = {r['filename']: r for r in results[1]['relatedFiles']}
            self.assertEqual(len(related), len(cases))
            for sheet, group, filename, platform, title, *_ in cases:
                with self.subTest(filename=filename):
                    r = related[filename]
                    self.assertEqual((r['collection'], r['group'], r['platform'], r['actualGame']),
                                     (sheet, group, platform, title))
            self.assertEqual(len(results[1]['builds']), 1)
            self.assertEqual(results[1]['builds'][0]['phoneType'], 'Nokia')
            self.assertEqual(results[1]['builds'][0]['name'], 'JAR name')

    def test_related_crc_references_follow_group_classification(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'workbook.xlsx'
            output = Path(tmp) / 'catalogue.json'
            wb = Workbook()
            wb.remove(wb.active)
            headers = ['Gameplay Group', 'Applet Name', 'Device(s)',
                       'File name (according to old zip)', 'Size (Bytes)', 'CRC32', 'SHA-256']
            for sheet, *_ in COLLECTIONS:
                wb.create_sheet(sheet).append(headers)
            sheet = wb['2008']
            # Related row precedes its referenced JARs
            sheet.append(['07bc5c65; 72001488', 'PoP', 'Android', 'port.apk'])
            sheet.append(['2008-G001', 'PoP', '', 'a.jar', 100, '07BC5C65', 'a' * 64])
            sheet.append(['2008-G001', 'PoP', '', 'b.jar', 100, '72001488', 'b' * 64])
            def run():
                wb.save(source)
                with contextlib.redirect_stdout(io.StringIO()):
                    return convert(source, output)
            for group in ('2008-G001', '2008-G042'):
                sheet['A3'] = sheet['A4'] = group
                related = run()['relatedFiles'][0]
                self.assertEqual(related['group'], group)
                self.assertEqual(related['relatedBuildCrc32s'], ['07BC5C65', '72001488'])
            sheet['A4'] = '2008-G043'
            with self.assertRaisesRegex(ValueError, 'different groups'):
                run()
            sheet['F4'] = 'AAAAAAAA'
            with self.assertRaisesRegex(ValueError, 'missing or ambiguous'):
                run()
            sheet['F4'] = '07BC5C65'
            with self.assertRaisesRegex(ValueError, 'missing or ambiguous'):
                run()
            wb.close()
