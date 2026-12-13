from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / 'vendor/freej2me-web/web/freej2me-web.jar'


class RotatedPointerTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'JDK required')
    def test_pointer_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['javac', '-cp', str(JAR), '-d', tmp,
                            str(ROOT / 'tests/RotatedPointerTest.java')], check=True)
            subprocess.run(['java', '-cp', f'{tmp}:{JAR}', 'RotatedPointerTest'], check=True)
