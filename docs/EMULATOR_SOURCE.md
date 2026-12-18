# Emulator source, build provenance and MIDI sound bank

This site bundles a reduced freej2me-web runtime, based on upstream commit [`c19416e75cbc15f9a27f7e967ee81cb108761e30`](https://github.com/zb3/freej2me-web/tree/c19416e75cbc15f9a27f7e967ee81cb108761e30). Its Java build uses upstream sources plus the cumulative runtime compatibility patch described below, and its media build uses upstream sources and tools; its MIDI module was rebuilt with an original synthesized SoundFont (to avoid using the runtime's old, Roland-identified MIDI sound bank). See the repository's [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and [`LICENSE`](../LICENSE) for applicable licenses and attributions.

## Base corresponding-source archive (v0.1.0)

[Download the base corresponding-source archive](https://github.com/PoPRuns/pop-mobile-browser/releases/download/v0.1.0/pop-mobile-emulator-corresponding-source-v1.tar.gz) (SHA-256: `ad711845e72f1fbbd0491c3642bd2e35b98f4dfd959444e580a88b331cc3fcd9`). The release bundle contains the pinned upstream FreeJ2ME source and Java build scripts, modified FluidSynth 2.4.0 source, the original generated SoundFont and its generator, FFmpeg 7.1.1, pinned x264 commit `fe9e4a7f39d7a9fd208e4592238f9809d5936439` and patch, corresponding WebAssembly build scripts, and this site's adapter sources. The media build specifies Emscripten SDK `3.1.67`; FFmpeg was built with GPL features and x264.

For the current runtime, use this base archive together with the consolidated Java source patch and current JavaScript bridge and catalogue adapter sources in this repository (as the archive alone predates the later compatibility fixes).

## Active runtime compatibility

The Java source patch contains the general emulator corrections and the remaining game-specific (by SHA-256 class fingerprints) class-load transformations. The JavaScript bridge and catalogue adapter changes are described separately below.

### General corrections and settings

The following general compatibility fixes and settings are included locally (some have also been submitted upstream):

| Reference | Local implementation |
|---|---|
| Upstream [#20](https://github.com/zb3/freej2me-web/pull/20), [#21](https://github.com/zb3/freej2me-web/pull/21), [#22](https://github.com/zb3/freej2me-web/pull/22) | The vendored `web/libjs/libcanvasgraphics.js` clamps non-positive clip dimensions to an empty region and treats negative arc dimensions as no-ops instead of passing them to Canvas ellipse operations. The vendored `web/src/main.js` maps mouse and touch events into a common canvas coordinate space using the display bounding rectangle, including mouse release on the document |
| [#3](https://github.com/PoPRuns/pop-mobile-browser/issues/3) | Decode Nokia `Sound.FORMAT_TONE` (OTA/OTT basic and temporary songs) into standard MIDI using GM bank 0, program 80. Reload each tone on playback to prevent stale sequences on the shared MIDI device. The existing original FM SoundFont is unchanged. Infinite OTA pattern repeats are rendered once; `Sound.play(0)` still loops the entire tone. |
| Upstream [#24](https://github.com/zb3/freej2me-web/pull/24) | Samsung AudioClip format array indexed with `type - 1` |
| Upstream [#25](https://github.com/zb3/freej2me-web/pull/25) | `GameCanvas.flushGraphics`: clip the requested height using `Math.min(getHeight()-y, height)` |
| Upstream [#28](https://github.com/zb3/freej2me-web/pull/28) | Optional `Sleep on thread yield`: replace static `Thread.yield()` calls in instrumented game classes with a 1 ms sleep, preserving interrupt status |
| [#79](https://github.com/PoPRuns/pop-mobile-browser/issues/79) | Normalize oversized indexed PNG palettes (1-, 2- and 4-bit indices) before `createImageBitmap()` by trimming excess `PLTE`, `tRNS` and `hIST` entries and recalculating chunk lengths and CRCs. Preserve pixel data, addressable colors and transparency; pass unaffected images through unchanged |
| [#84](https://github.com/PoPRuns/pop-mobile-browser/issues/84) | JSR-256 sensor discovery and DoCoMo gesture-reader compatibility stubs returning an empty sensor list and stationary motion, respectively |
| [#88](https://github.com/PoPRuns/pop-mobile-browser/issues/88) | LG phone profile with -202/-203 softkey codes and Nokia-style direction/fire keys |
| Rotated pointer compatibility | Invert the X coordinate after swapping axes to match `TRANS_ROT270` for all pointer events |
| [#95](https://github.com/PoPRuns/pop-mobile-browser/issues/95) | Add seven native display presets to reduce excessive fallback canvas area: 130×130, 220×176, 240×432, 320×480, 360×385, 400×240 and 480×640 |

For [#102](https://github.com/PoPRuns/pop-mobile-browser/issues/102), that was a Firefox-specific bug in CheerpJ (leaningtech/cheerpj-meta#248) which was fixed in nightly build 20261218_3949 

### Retained game-specific fixes

| Issue | Game | Fix |
|---|---|---|
| [#11](https://github.com/PoPRuns/pop-mobile-browser/issues/11) | Harem Adventures - Chapter 1 | Added a 1 ms sleep to frame-deadline polling in `prince/l` |
| [#13](https://github.com/PoPRuns/pop-mobile-browser/issues/13) | Harem Adventures | Added 1 ms sleeps to paused-state polling in `F.run()` and audio polling in `L.run()` |
| [#68](https://github.com/PoPRuns/pop-mobile-browser/issues/68) / [#69](https://github.com/PoPRuns/pop-mobile-browser/issues/69) | Harem Adventures - Alternate Edition (Siemens C55/M50) | Initialize the pending menu-transition sentinel to -1 before first paint and add an interruption-safe 1 ms sleep inside the frame-deadline polling loop for six JARs (CRC32 `A791260A`, `6A1A60CE`, `94AD1927`, `B654CC46`, `9586EB5D`, `11103A1F`). Original 100 ms frame deadline retained |
| [#6](https://github.com/PoPRuns/pop-mobile-browser/issues/6) | Sands of Time (Sharp GX10) | Remapped CJSP sound references in `pop2/e` to the Vodafone sound API. Startup works, but SMAF/MMF playback remains unsupported |
| [#7](https://github.com/PoPRuns/pop-mobile-browser/issues/7) | Sands of Time | Restored standard key callbacks and corrected inherited repaint method references in the CanvasPlus-based `pop2/e` class |
| [#8](https://github.com/PoPRuns/pop-mobile-browser/issues/8) | Sands of Time | Added a null fallback for the `MIDlet-Jar-URL` lookup in the verified `d.c()` method across three class fingerprints (four JAR builds) |
| [#17](https://github.com/PoPRuns/pop-mobile-browser/issues/17) | Warrior Within | Decode single-byte text in the verified German `c.class` decoder without relying on the default charset, preventing out-of-range font lookup indices |
| [#18](https://github.com/PoPRuns/pop-mobile-browser/issues/18) | Warrior Within | Insert an interruption-safe 1 ms sleep at the verified `d.run()` audio polling loop header (CRC32 `4505D84D`); the other two builds are addressed in #35 |
| [#20](https://github.com/PoPRuns/pop-mobile-browser/issues/20) | Warrior Within | Allocate the missing one-byte level-read buffer in the verified `Z.class` (CRC32 `97C913AD`) |
| [#21](https://github.com/PoPRuns/pop-mobile-browser/issues/21) | Warrior Within | Extend single-byte text decoding to the verified Czech `a.class` (CRC32 `5E9733BD`), retaining the issue #17 decoder mapping |
| [#22](https://github.com/PoPRuns/pop-mobile-browser/issues/22) | Warrior Within | Extend single-byte decoding to two verified `b.class` fingerprints, resolving text rendering for eight tested builds (CRC32 `1DC6D8D2`, `31A04206`, `C89A5F96`, `60B9E1C4`, `AB0D8D02`, `976D2BE3`, `6A257389`, `378A7FBD`). `BE544353` shares the first decoder |
| [#26](https://github.com/PoPRuns/pop-mobile-browser/issues/26) | Warrior Within | Extend single-byte text decoding to two verified Compact Edition `b.class` fingerprints, resolving rendering failures for CRC32 `1BC8A118`, `478F8CA8`, `4687C3CC`, `964095C9`, `AD433632` |
| [#35](https://github.com/PoPRuns/pop-mobile-browser/issues/35) | Warrior Within | Insert an interruption-safe 1 ms sleep at the verified `e.run()` audio polling back edge (CRC32 `BE81D1D7` and `421E90B1`) |
| [#42](https://github.com/PoPRuns/pop-mobile-browser/issues/42) | The Two Thrones | Fingerprint-specific audio queue lock, frame polling and serial callback scheduling fixes for 24 builds; Nokia softkey aliases for two mixed-mapping builds |
| [#44](https://github.com/PoPRuns/pop-mobile-browser/issues/44) / [#48](https://github.com/PoPRuns/pop-mobile-browser/issues/48) | The Two Thrones | Bitmap glyph atlas vertical alignment correction for eight builds (five class fingerprints). The scheduling workaround is superseded; see below. Keeping the following game-specific correction: the renderer uses an inclusive-bottom clip, whereas MIDP defines `BOTTOM` at the outer edge (`y - imageHeight`) |
| [#50](https://github.com/PoPRuns/pop-mobile-browser/issues/50) | The Two Thrones | Add an interruption-safe 1 ms sleep at the verified `e.run()` audio polling loop header (CRC32 `337769D5`) |
| [#70](https://github.com/PoPRuns/pop-mobile-browser/issues/70) | Classic (LG U8360) | Change the two 50 ms clock divisors in verified `e.run()` to 76 ms (CRC32 `3F3FA186`), matching the LG U880 reference in emulator tests. CRC32 `08598551` instead uses the `Queue repaint calls` compatibility setting |
| [#71](https://github.com/PoPRuns/pop-mobile-browser/issues/71) | Classic | Normalize Samsung AudioClip volume from 100 to 5 in verified `8AAF87CB`. The scheduling workaround for `893EE597` is superseded |
| [#73](https://github.com/PoPRuns/pop-mobile-browser/issues/73) | Classic | Restore the standard key callbacks and repaint owner in the verified JAM-adapted `b.class` of CRC32 `01A83997` |
| 2-in-1 Pack `7B67FCB6` (no issue raised) | Classic + T2T | Move the idle 100 ms sleep outside the verified `p.run()` audio queue monitor |
| [#87](https://github.com/PoPRuns/pop-mobile-browser/issues/87) | 2008 | Decode KOI8-R Russian text tables in the verified decoder class using `Koi8TextCompat` (CRC32 `A04B2D01`) |
| [#97](https://github.com/PoPRuns/pop-mobile-browser/issues/97) | The Forgotten Sands | Add numeric keycode aliases (48-57) to three verified QWERTY/QWERTZ key-mapping class fingerprints using `TFSKeypadCompat` (12 builds) |
| [#99](https://github.com/PoPRuns/pop-mobile-browser/issues/99) | The Forgotten Sands | Insert an interruption-safe 1 ms sleep before the `g.C` flag read in the verified `f.run()` audio polling loop using `BusyWaitCompat` (CRC32 `09FBCA5B`), resolving a startup hang |

### Retired array-access workarounds

The game-specific workarounds for [#89](https://github.com/PoPRuns/pop-mobile-browser/issues/89) (2008, CRC32 `DC54AE4E`) and [#96](https://github.com/PoPRuns/pop-mobile-browser/issues/96) (The Forgotten Sands, CRC32 `780EEE60`) were removed after the fix for [CheerpJ #248](https://github.com/leaningtech/cheerpj-meta/issues/248), a Firefox-specific array exception handling defect. Both unmodified game builds passed the original reproductions with their respective workaround disabled on nightly `20261218_3949` and reproduced the original failures on `20260317_2978`. [#102](https://github.com/PoPRuns/pop-mobile-browser/issues/102) was also resolved by the same upstream fix.

## Rebuild the Java emulator

All Java source changes are consolidated into [`pop-mobile-compat.patch`](../vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch). With Git, Python 3, OpenJDK 17 and Apache Ant installed, run the rebuild helper from the root of the PoP Mobile Browser repository:

```sh
python3 tools/rebuild_emulator.py
```

The helper clones the pinned upstream revision into a temporary directory, checks and applies the cumulative patch, builds the Java runtime, verifies native display-size parity with the browser and runs the synthetic Nokia OTA regression, and replaces the vendored JAR and refreshes its fingerprint and service-worker cache version only after successful validation.

For a manual source-only checkout and build:

```sh
SITE_ROOT="$(pwd)"
PATCH="$SITE_ROOT/vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch"
cd ..
git clone --config core.autocrlf=false https://github.com/zb3/freej2me-web.git freej2me-web-pop-build
cd freej2me-web-pop-build
git checkout --detach c19416e75cbc15f9a27f7e967ee81cb108761e30
git -c core.whitespace=cr-at-eol apply --check --ignore-space-change "$PATCH"
git -c core.whitespace=cr-at-eol apply --ignore-space-change "$PATCH"
ant -Dant.build.javac.source=1.8
```

Use the rebuild helper above to install a rebuilt JAR into the site and refresh its metadata.

## Published binary fingerprints

| Component | SHA-256 |
| --- | --- |
| `vendor/freej2me-web/web/freej2me-web.jar` | `0de8f730b44b088fe20275a2c53b0a6e5b992052d1937c227dc9d8e0609ed97f` |
| `vendor/freej2me-web/web/libmidi/libmidi.wasm` | `cfe6a6910c54d5a292b1edf6810f895d588f6c0c2841c7c4c78297097ead1d98` |
| `vendor/freej2me-web/web/libmedia/transcode/transcode.wasm` | `a8831d65180feea3ad3a05911c5197a4ce7fd34e0b5d14e5db038ea9c45c0d5b` |
| Generated `gm.sf2` within source bundle | `5b1f4a3873294197ee492a182ec955780b495db2ddfeb9635a4faef278cad34e` |

The base archive predates the Java compatibility fixes. Use the cumulative patch above and the current adapter sources when reproducing the bundled runtime.

## Original FM General MIDI SoundFont

The *PoP Mobile Original FM GM* SoundFont and generated PCM samples are licensed GPL-3.0-or-later by PoP Mobile contributors. Source: [`tools/generate_fm_soundfont.py`](../tools/generate_fm_soundfont.py).
The generator creates its samples mathematically using FM/noise synthesis; it uses no third-party sample recordings. Its output covers 128 GM melodic programs and 47 supported drum notes. It is intentionally retro/synthetic, not an acoustic instrument emulation. To regenerate the `.sf2` from the repository root:

```sh
python3 tools/generate_fm_soundfont.py PoP-Mobile-FM-GM.sf2
sha256sum PoP-Mobile-FM-GM.sf2
```

The expected output SHA-256 is the `gm.sf2` fingerprint above. The SoundFont is compiled into `libmidi.wasm` using generated `gm.h`. Its Emscripten/FluidSynth build inputs are included in the release source archive.

## Pages build and validation

`tools/build_pages.py` generates the browser-ready `emulator/src/main.js` from the vendored `web/src/main.js` using resolution, phone profile, FPS and numpad hooks defined in `server.py`. The repository README, source-only `docs/` directory and research workbook are intentionally excluded from the Pages artifact. The released site includes the required license/third-party notices and links to the corresponding-source release above.

Run the regression tests and static build from the repository root (requires Python 3, openpyxl, Node.js and a JDK for the Java checks):

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
for test in tests/*.cjs; do
    node "$test" || exit 1
done
python3 tools/build_pages.py
```

The JavaScript loop runs all top-level regression suites, including newly added `.cjs` tests. The Nokia OTA regression is also run from the Python suite; with Node.js available it checks non-silent PCM using the bundled `libmidi.wasm`. The generated static site is written to `_site/` by default.
