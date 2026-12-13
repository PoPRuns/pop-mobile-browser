"""Workbook-driven Harem family, playback-hint and static asset regressions."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server
from tools import import_pop_workbook as importer

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None


class FamilyTests(unittest.TestCase):
    def test_note_classifier(self):
        self.assertEqual(importer.classify_notes(['', 'Limit FPS to 15', '']), (False, 15))
        self.assertEqual(importer.classify_notes(['UNPLAYABLE: broken text', 'limit fps to 30', '']), (True, 30))
        self.assertEqual(importer.classify_notes(['', '', 'limit FPS to 60']), (False, 60))
        self.assertEqual(importer.classify_notes(['Playable', 'No speed limitation']), (False, None))
        with self.assertRaisesRegex(ValueError, 'conflicting FPS'):
            importer.classify_notes(['Limit FPS to 15', 'Limit FPS to 30'])

    def test_queued_paint_classifier(self):
        for notes in (['Queue repaint calls'], ['', 'queue REPAINT calls', ''],
                      ['', '', 'Limit FPS to 15; Queue repaint calls'],
                      ['', 'Other note\nQueue repaint calls', '']):
            self.assertTrue(importer.classify_queued_paint(notes))
        for notes in ([''], ['Do not queue repaint calls'], ['Queue repaint calls does not help']):
            self.assertFalse(importer.classify_queued_paint(notes))

    def test_yield_as_sleep_classifier(self):
        for notes in (['Sleep on thread yield', '', ''],
                      ['', 'sleep ON THREAD yield', ''],
                      ['', '', 'Limit FPS to 15; Sleep on thread yield'],
                      ['Other note\nSleep on thread yield', '', '']):
            self.assertTrue(importer.classify_yield_as_sleep(notes))
        for notes in (['', '', ''], ['Do not sleep on thread yield'],
                      ['Sleep on thread yield does not help']):
            self.assertFalse(importer.classify_yield_as_sleep(notes))

    def test_rotate_classifier(self):
        for notes in (['rotate', '', ''], ['', ' ROTATE ', ''],
                      ['', '', 'Limit FPS to 15; rotate'], ['Other note\nrotate'],
                      ['Rotate: on'], ['rotate : ON']):
            self.assertTrue(importer.classify_rotate(notes))
            self.assertFalse(importer.classify_swap_resolution(notes))
        for notes in (['rotate & swap', '', ''], ['', ' ROTATE & SWAP ', ''],
                      ['', '', 'Limit FPS to 15; rotate & swap'], ['Other note\nrotate & swap']):
            self.assertTrue(importer.classify_rotate(notes))
            self.assertTrue(importer.classify_swap_resolution(notes))
        for notes in ([''], ['Rotate: off'], ['Try rotate'], ['Do not rotate & swap'],
                      ['Rotate: on does not help'], ['rotate & swap does not help']):
            self.assertFalse(importer.classify_rotate(notes))
            self.assertFalse(importer.classify_swap_resolution(notes))

    @unittest.skipIf(Workbook is None, 'openpyxl not installed')
    def test_workbook_to_families_with_individual_flags(self):
        wb = Workbook()
        wb.remove(wb.active)
        for sheet, *_ in importer.COLLECTIONS:
            ws = wb.create_sheet(sheet)
            headers = [
                'Gameplay Group (experimental)', 'Applet Name', 'Title Screen Name',
                'Applet Version', 'Applet Author', 'CLDC', 'MIDP', 'Screen Dimension',
                'Language', 'About section Name', 'About section Version',
                'About section Author', 'Source filenames',
                'File name (according to old zip)', 'Archive paths',
                'Internet Archive URLs', 'Device(s)', 'Notes (general)',
                'Notes (gameplay)', 'Notes #2 (gameplay)', 'Size (Bytes)',
                'CRC32', 'SHA-1', 'SHA-256'
            ]
            ws.append(headers)
        ws = wb['Harem Adventures']
        for i, (group, notes) in enumerate([
            ('HA-G01-a', ['', '', '']),
            ('HA-G01-b', ['', 'Limit FPS to 15', 'Queue repaint calls; Phone type: Siemens; Sleep on thread yield; rotate']),
            ('HA-G02', ['', 'Unplayable, text broken; Sleep on thread yield', '']),
            ('HA-G03', ['Limit FPS to 30; Sleep on thread yield; rotate & swap', '', '']),
        ], 1):
            record = [''] * 24
            record[0] = group
            record[1] = 'Prince of Persia'
            record[3:5] = ['1.0', 'Gameloft']
            record[7:9] = ['400x240' if i == 4 else '128x128', 'English']
            record[16] = ['Siemens S55', 'Nokia Series 60', 'LG U880', 'Sony Ericsson T610'][i-1]
            record[17:20] = notes
            record[20] = 89208.0
            record[23] = f'{i:064x}'
            ws.append(record)
        with tempfile.TemporaryDirectory() as d:
            workbook = Path(d) / 'research.xlsm'
            output = Path(d) / 'catalogue.json'
            wb.save(workbook)
            result = importer.convert(workbook, output)
            self.assertEqual(len(result['families']), 3)
            self.assertEqual([g['count'] for g in result['families']], [2, 1, 1])
            self.assertEqual([b['family'] for b in result['builds']], ['HA-G01','HA-G01','HA-G02','HA-G03'])
            self.assertEqual([b['variant'] for b in result['builds']], ['a','b','',''])
            self.assertEqual([b['phoneType'] for b in result['builds']], ['Siemens','Siemens','LG','SonyEricsson'])
            self.assertEqual(result['builds'][0]['device'], 'Siemens S55')
            self.assertEqual([b['fpsLimit'] for b in result['builds']], [None,15,None,30])
            self.assertEqual([b.get('queuedPaint', False) for b in result['builds']], [False,True,False,False])
            self.assertEqual([b.get('yieldAsSleep', False) for b in result['builds']], [False,True,True,True])
            self.assertEqual([b.get('rotate', False) for b in result['builds']], [False,True,False,True])
            self.assertEqual([b.get('swapResolution', False) for b in result['builds']], [False,False,False,True])
            self.assertEqual(result['builds'][3]['resolution'], '400x240')
            self.assertEqual([b['unplayable'] for b in result['builds']], [False,False,True,False])
            self.assertEqual(json.loads(output.read_text())['families'][0]['count'], 2)

    def test_ui_and_assets(self):
        page = (ROOT / 'catalogue.html').read_text()
        js = (ROOT / 'assets/app.js').read_text()
        for marker in ('id="families"', 'id="filter-unplayable"', 'id="family-back"'):
            self.assertIn(marker, page)
        self.assertIn('families: (entire.families || [])', js)
        self.assertIn('params.set(\'fpsLimit\'', js)
        self.assertIn('b.unplayable &&', js)
        self.assertIn('renderFamilyCard', js)
        for img in ('harem-g01.png', 'harem-g02.png', 'harem-g03.png'):
            self.assertGreater((ROOT / 'assets' / 'previews' / img).stat().st_size, 1000)

    def test_injected_native_fps_setting_without_vendor_modification(self):
        upstream = (ROOT / 'vendor/freej2me-web/web/src/main.js').read_text()
        adapted = server.inject_numpad_hook(server.inject_resolution_hook(upstream))
        self.assertNotIn('popFps', upstream)
        self.assertIn("await config.appSettings.put('fps', popFps)", adapted)
        self.assertNotIn('popFpsNatives', adapted)


if __name__ == '__main__':
    unittest.main()
