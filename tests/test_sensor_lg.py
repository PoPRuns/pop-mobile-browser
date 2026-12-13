"""Exercise the bundled compatibility classes and LG profile against a synthetic JAR."""
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / 'vendor/freej2me-web/web/freej2me-web.jar'


class SensorLgTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('java') and shutil.which('javac'), 'JDK required')
    def test_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            probe = Path(tmp) / 'probe.jar'
            with zipfile.ZipFile(probe, 'w') as archive:
                archive.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\nMIDlet-Name: Probe\nMIDlet-1: Probe,,Probe\n\n')
            subprocess.run(['javac', '-cp', str(JAR), '-d', tmp,
                            str(ROOT / 'tests/SensorLgTest.java')], check=True)
            java = Path(shutil.which('javac')).resolve().with_name('java')
            subprocess.run([str(java) if java.is_file() else 'java', '-Xverify:all', '-cp',
                            str(JAR) + os.pathsep + tmp, 'SensorLgTest', str(probe)], check=True)
