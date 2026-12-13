"""Regression guard for the partial-flush backport and removal of the #67 workaround."""
from pathlib import Path
import re
import subprocess
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "vendor/freej2me-web/web"


class GameCanvasFlushTests(unittest.TestCase):
    def test_partial_flush_height(self):
        code = subprocess.check_output([
            "javap", "-c", "-classpath", str(WEB / "freej2me-web.jar"),
            "javax.microedition.lcdui.game.GameCanvas",
        ], text=True)
        method = code.split("public void flushGraphics(int, int, int, int);", 1)[1]
        instructions = re.findall(r"^\s*\d+:\s+(.*)$", method, re.MULTILINE)
        instructions = [" ".join(i.split()) for i in instructions if i.strip() != "nop"]
        self.assertRegex(instructions[1], r"^invokevirtual #\d+ // Method getHeight:\(\)I$")
        self.assertEqual(instructions[2:5], ["iload_2", "isub", "iload 4"])
        self.assertRegex(instructions[5], r"^invokestatic #\d+ // Method java/lang/Math\.min:\(II\)I$")
        self.assertEqual(instructions[6], "istore 4")
        source = (WEB / "source-patches/pop-mobile-compat.patch").read_text()
        self.assertIn("+\t\theight = Math.min(getHeight()-y, height);", source)

    def test_obsolete_gb4me_workaround_removed(self):
        source = (WEB / "source-patches/pop-mobile-compat.patch").read_text()
        with zipfile.ZipFile(WEB / "freej2me-web.jar") as jar:
            self.assertFalse(any("GB67" in name for name in jar.namelist()))
            loader = jar.read("org/recompile/mobile/MIDletLoader.class")
        self.assertNotIn(b"GB67", loader)
        self.assertNotIn("GB67", source)
        self.assertIn("return SiemensHACompat.apply(writer.toByteArray(), reader);", source)
        for helper in ("SiemensHACompat", "BusyWaitCompat", "T2TSchedulingCompat",
                       "T2TSoftkeyCompat", "T2TFontCompat", "LevelLoadingCompat",
                       "TextEncodingCompat", "JarUrlCompat", "CanvasInputCompat",
                       "CjspSoundCompat"):
            self.assertIn(helper.encode(), loader)


if __name__ == "__main__":
    unittest.main()
