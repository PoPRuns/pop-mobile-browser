"""Issue #3: synthetic OTA decoding, Sound API playback, and real MIDI rendering."""
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'vendor/freej2me-web/web'


class NokiaOtaTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'JDK required')
    def test_nokia_ota(self):
        command = [sys.executable, str(ROOT / 'tests/nokia-ota/run.py'),
                   str(WEB / 'freej2me-web.jar')]
        if shutil.which('node'):
            command.extend(['--renderer', str(WEB / 'libmidi')])
        subprocess.run(command, check=True)
