"""Prevent reintroducing #89/#96 transformations retired after CheerpJ #248."""
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'vendor/freej2me-web/web'


class RetiredArrayWorkaroundsTests(unittest.TestCase):
    def test_retired_fingerprints_and_helpers_absent(self):
        source = (WEB / 'source-patches/pop-mobile-compat.patch').read_bytes()
        with zipfile.ZipFile(WEB / 'freej2me-web.jar') as jar:
            classes = b''.join(jar.read(name) for name in jar.namelist()
                               if name.startswith('org/recompile/mobile/')
                               and name.endswith('.class'))
        for marker in (
            b'7f6cb2beeceddfcf2974a6538c47f9e0bb6a3e03456fca09dd8e37969935bba9',
            b'c9c81657d00ad445c3a8398c9a707c679f7975e83b5126d3d8b80cd3fc414ab3',
            b'wrap2008Audio', b'trimOptionalAudio',
            b'Applied TfS #96 missing sprite guard',
        ):
            self.assertNotIn(marker, source)
            self.assertNotIn(marker, classes)
        # Shared helpers still contain unrelated fixes: WW #20 and Classic #71.
        for marker in (
            b'3132440d7fa147f48647468b39f0691beeb72bc6e0777a0d4b6bb1ca387a15da',
            b'2dcdfb486aab310a6b3827cad6b2f737fe8af484026478d03188ba07a9232578',
        ):
            self.assertIn(marker, source)
            self.assertIn(marker, classes)
