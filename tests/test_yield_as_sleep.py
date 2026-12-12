import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "vendor/freej2me-web/web"
JAR = WEB / "freej2me-web.jar"


class YieldAsSleepTests(unittest.TestCase):
    def test_obsolete_targeted_transformations_removed(self):
        source = (WEB / "source-patches/pop-mobile-compat.patch").read_text()
        with zipfile.ZipFile(JAR) as jar:
            classes = b"".join(jar.read(name) for name in jar.namelist()
                               if name.startswith(("org/recompile/mobile/BusyWaitCompat",
                                                   "org/recompile/mobile/T2TSchedulingCompat"))
                               and name.endswith(".class"))
            visitor = jar.read("org/recompile/mobile/MIDletLoader$ASMVisitor$ASMMethodVisitor.class")
        for fingerprint in (
                "d0d7fac06b626530a5507fedf702824e47c1eed47a631d271d6aec60c278f9fd",
                "f4090b89e0b2b56f8b4221be27333a2666d9b879aac02de046964c1e413786f5",
                "a83e5156394619f55656475650334a0f43de63fbdeefe751fed2feaf82f2116e",
                "12c261f0f5f671cdefd8056582d24864bffecc7e9857914055e81a0d24fec32d",
                "2df7227fcc8e9e3cf5dc8e4ade37a5e668789f3aef9c8c11ad460729615dc7bf",
                "9883636bd4167261f9eba2c74b2a017a456d5c4294ca33c81c6042094ab948d2",
                "72d1f8021547cb6344f72638ed4189ec53e4d2b2928b34af5a7653169d763fd8",
                "6a9de27f14f095167c732b929c8787925c14a8af43a8876552ac7cfb6d4a2cd8",
                "30cb7ca02bd90a397699f3bfea2af24373f3f88b162fee27e8cba48209a14152",
                "4cc6e94ebf655aa1c311bc8693540110cc07f68e6d3e81a63f864e39b27605c6",
                "9aae63cdfde1eae6535da5d961f4d04190784421ca742b8f93f330f29ae5a626"):
            self.assertNotIn(fingerprint, source)
            self.assertNotIn(fingerprint.encode(), classes)
        self.assertNotIn("pop48$sleep", source)
        self.assertNotIn(b"pop48$sleep", classes)
        for fingerprint in (
                "a3fe692bcc7c311647ab48f60f6fa22dc59ec57e4cddd6e8e7e9a4997a28b925",
                "05acd2da598413889a93fd8f58eb104b4282f53d73f481a03983d09027dc9d88",
                "2dcdfb486aab310a6b3827cad6b2f737fe8af484026478d03188ba07a9232578"):
            self.assertIn(fingerprint, source)
            self.assertIn(fingerprint.encode(), classes)
        self.assertIn(b"yieldAsSleep", visitor)

    def test_t2t_font_correction_preserved(self):
        source = (WEB / "source-patches/pop-mobile-compat.patch").read_text()
        with zipfile.ZipFile(JAR) as jar:
            font = jar.read("org/recompile/mobile/T2TFontCompat.class")
        for fingerprint in (
                "1ef0e7135a2be31dca2fa00271a4a94d93892c501f95bb032fde93d566524471",
                "280018a7c78b7c9d40ff12da93efaf1ffbd995af368b800b23c43b4005e71805",
                "448416d6092fc888efc6e428917c58cad595413603669a0b9cf93e24f8f22d85",
                "4ac3064fa14c7a4cfb1dc5268a1137d630041c27f95e27859206824605be29ba",
                "5171fa9230c6b72d67227112bc381b1a655dae7e99d61948e8cd3c2ee5ee29e2"):
            self.assertIn(fingerprint, source)
            self.assertIn(fingerprint.encode(), font)

    @unittest.skipUnless(shutil.which("java") and shutil.which("javac"), "JDK required")
    def test_java_loader(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["javac", "-cp", str(JAR), "-d", tmp,
                            str(ROOT / "tests/YieldAsSleepTest.java")], check=True)
            import os
            subprocess.run(["java", "-Xverify:all", "-cp", str(JAR) + os.pathsep + tmp,
                            "YieldAsSleepTest"], check=True)


if __name__ == "__main__":
    unittest.main()
