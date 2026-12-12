"""Regression guard for the partial-flush backport and removal of the #67 workaround."""
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "vendor/freej2me-web/web"


class GameCanvasFlushTests(unittest.TestCase):
    def test_partial_flush_height(self):
        # getHeight() - y, requested height, nop, nop, Math.min(), store height.
        # This checks the exact two-byte incremental patch in the pinned binary.
        with zipfile.ZipFile(WEB / "freej2me-web.jar") as jar:
            code = jar.read("javax/microedition/lcdui/game/GameCanvas.class")
        self.assertIn(bytes.fromhex("2a b6 00 21 1c 64 15 04 00 00 b8 00 25 36 04"), code)
        self.assertNotIn(bytes.fromhex("2a b6 00 21 1c 64 15 04 1c 64 b8 00 25 36 04"), code)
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
