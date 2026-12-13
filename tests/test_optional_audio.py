"""Exercise the #89 optional-audio tail transformation with synthetic bytecode."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / 'vendor/freej2me-web/web/freej2me-web.jar'


class OptionalAudioTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('java') and shutil.which('javac'), 'JDK required')
    def test_optional_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['javac', '-cp', str(JAR), '-d', tmp,
                            str(ROOT / 'tests/OptionalAudioTest.java')], check=True)
            java = Path(shutil.which('javac')).resolve().with_name('java')
            subprocess.run([str(java) if java.is_file() else 'java', '-Xverify:all', '-cp',
                            str(JAR) + os.pathsep + tmp,
                            'org.recompile.mobile.OptionalAudioTest'], check=True)
