"""Issue #46: workbook-driven campaign classifications and uncertainty."""
import json
from pathlib import Path
import tempfile
import unittest
from openpyxl import Workbook
from tools import import_pop_workbook as importer

ROOT = Path(__file__).resolve().parents[1]
BASE_HEADERS = ['Gameplay Group', 'Applet Name', 'Title Screen Name', 'Applet Version', 'Applet Author',
                'CLDC', 'MIDP', 'Screen Dimension', 'Language', 'About section Name', 'About section Version',
                'About section Author', 'Source filenames', 'File name (according to old zip)', 'Archive paths',
                'Internet Archive URLs', 'Device(s)', 'Notes (general)', 'Notes (gameplay)', 'Notes #2 (gameplay)',
                'Size (Bytes)', 'CRC32', 'SHA-1', 'SHA-256']

class CampaignTests(unittest.TestCase):
    def test_import_migrated_workbook_and_future_edits(self):
        wb = Workbook(); wb.remove(wb.active)
        headers = BASE_HEADERS + list(importer.CAMPAIGN_FIELDS.values())
        for name, *_ in importer.COLLECTIONS:
            wb.create_sheet(name).append(headers)
        def add(sheet, group, legacy, levels, cluster, status, sha, t2t=None):
            record = {'Gameplay Group': group, 'Applet Name': 'PoP', 'SHA-256': f'{sha:064x}',
                      'Size (Bytes)': 12345, 'Legacy Gameplay Group': legacy, 'Campaign Levels': levels,
                      'Campaign Variant': cluster, 'Campaign Status': status,
                      'Campaign Verification': 'Stored maps only', 'T2T Campaign Levels': t2t,
                      'Notes #2 (gameplay)': 'Limit FPS to 30; Queue repaint calls'}
            wb[sheet].append([record.get(h) for h in headers])
        add('T2T', 'T2T-G01', 'T2T-G01-a', 7, 'GRID-01', 'No known issue', 1)
        add('T2T', 'T2T-G01', 'T2T-G01-b', 9, 'GRID-02', 'Broken level 9', 2)
        add('T2T', 'T2T-G01', 'T2T-G01-c', None, '', '', 3)
        add('Classic + T2T', 'C+T2T-G01', 'C+T2T-G01', 14, 'CL-01', '', 4, 9)
        with tempfile.TemporaryDirectory() as d:
            source, output = Path(d)/'input.xlsm', Path(d)/'catalogue.json'
            wb.save(source); result=importer.convert(source, output)
            builds=result['builds']; self.assertEqual([x['group'] for x in builds[:3]], ['T2T-G01-7','T2T-G01-9','T2T-G01-unknown'])
            self.assertEqual([x['legacyGroup'] for x in builds[:3]], ['T2T-G01-a','T2T-G01-b','T2T-G01-c'])
            self.assertIsNone(builds[2]['campaignLevels']); self.assertFalse(builds[1]['unplayable'])
            self.assertEqual(builds[1]['campaignStatus'], 'Broken level 9')
            self.assertEqual(builds[0]['fpsLimit'],30); self.assertTrue(builds[0]['queuedPaint'])
            self.assertEqual(builds[3]['campaignClassification'],'C+T2T-G01-14+9')
            self.assertEqual(builds[3]['t2tCampaignLevels'],9)
            wb['T2T']['Z2']=6; wb.save(source)
            result=importer.convert(source, output)
            self.assertEqual(result['builds'][0]['group'],'T2T-G01-6')
            self.assertEqual(result['builds'][0]['legacyGroup'],'T2T-G01-a')
            wb['T2T']['Z2']='7 or 8'; wb.save(source)
            previous=output.read_bytes()
            with self.assertRaisesRegex(ValueError,'positive whole number'):
                importer.convert(source, output)
            self.assertEqual(output.read_bytes(),previous)

    def test_single_campaign_control_and_sidebar_order(self):
        html = (ROOT / 'catalogue.html').read_text()
        js = (ROOT / 'assets/app.js').read_text()
        self.assertEqual(html.count('id="filter-campaign"'), 1)
        self.assertLess(html.index('id="filter-search"'), html.index('id="filter-campaign"'))
        self.assertLess(html.index('id="filter-campaign"'), html.index('id="filter-resolution"'))
        self.assertNotIn('campaign-options', html)
        self.assertNotIn('campaign-options', js)
        self.assertNotIn('data-campaign=', js)

    def test_no_content_cluster_disclaimer(self):
        html = (ROOT / 'catalogue.html').read_text()
        self.assertIn('id="filter-content"', html)
        self.assertNotIn('Research identifiers are provisional', html)
        self.assertNotIn('not verified gameplay equivalence', html)

    def test_live_audit_integrity(self):
        data=json.loads((ROOT/'data/catalogue.json').read_text())
        # Research classifications are expected to change. Check their shape
        # and component fields, not particular historical CRCs or level counts.
        builds = data['builds']
        self.assertEqual(len(builds), data['stats']['builds'])
        self.assertEqual(len({b['sha256'] for b in builds}), len(builds))
        self.assertTrue(all(b['t2tCampaignLevels'] is None or b['game'] == 'classic-two-thrones'
                            for b in builds))
        self.assertTrue(all(b['campaignLevels'] is None or
                            isinstance(b['campaignLevels'], int) and b['campaignLevels'] > 0
                            for b in builds))
        missing = [b for b in data['builds']
                   if not b.get('unclassified') and b['campaignLevels'] is None]
        self.assertTrue(all(b['campaignStatus'] in ('Unknown', 'Extraction incomplete')
                            for b in missing))
