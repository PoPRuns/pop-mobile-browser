"""Other collection import and backward-compatible URL regression tests."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from openpyxl import Workbook
from tools.import_pop_workbook import COLLECTIONS, classify_other_type, convert


CASES = [
    ('Sega Master System Version (Emulator, Javagear Me v0.91)', 'Sega Master System Version'),
    ('NES Version (Emulator, Nescube)', 'NES Version'),
    ('GB / GBC Version (Emuator, GB)', 'Game Boy / Game Boy Color Version'),
    ('Game Boy Color Version', 'Game Boy Color Version'),
    ('Gameboy Version', 'Game Boy Version'),
    ('Unplayable (does not work anymore because questions are fetched from an online server Trivia)', 'Trivia Game'),
    ('A mod/Matrix-style reskin', 'Mod / Reskin'),
    ('', 'Other'),
]


class OtherCollectionTests(unittest.TestCase):
    def test_labels(self):
        for note, label in CASES:
            with self.subTest(note=note):
                self.assertEqual(classify_other_type(note), label)

    def test_import_both_tab_names(self):
        for tab in ('Other', 'Needs review'):
            with self.subTest(tab=tab), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                w = Workbook()
                w.remove(w.active)
                for name, slug, *_ in COLLECTIONS:
                    sheet = w.create_sheet(tab if slug == 'needs-review' else name)
                    if slug == 'needs-review':
                        sheet.append(['Applet Name', 'Notes (general)', 'Notes (gameplay)', 'Size (Bytes)', 'SHA-256'])
                        for i, (note, _) in enumerate(CASES, 1):
                            sheet.append([f'Build {i}', note, 'Limit FPS to 15', 100, f'{i:064x}'])
                    else:
                        sheet.append(['Gameplay Group', 'SHA-256'])
                path = root / 'sample.xlsx'
                w.save(path)
                w.close()
                with contextlib.redirect_stdout(io.StringIO()):
                    result = convert(path, root / 'catalogue.json')
                game = next(g for g in result['games'] if g['id'] == 'needs-review')
                self.assertEqual(game['title'], 'Others')
                self.assertEqual(game['sheet'], 'Other')
                self.assertTrue(game['ungrouped'])
                self.assertEqual(game['groups'], 0)
                self.assertEqual(game['count'], len(CASES))
                self.assertIn('Other', result['collections'])
                for b, (_, label) in zip(result['builds'], CASES):
                    self.assertEqual(b['otherType'], label)
                    self.assertTrue(b['unclassified'])
                    self.assertEqual(b['collection'], 'Other')
                    self.assertEqual(b['game'], 'needs-review')
                    self.assertEqual(b['fpsLimit'], 15)
                    self.assertEqual(b['unplayable'], label == 'Trivia Game')
                self.assertEqual(result['stats']['groups'], 0)
