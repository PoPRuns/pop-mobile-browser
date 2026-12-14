# Emulator source, build provenance and MIDI sound bank

This site bundles a reduced freej2me-web runtime, based on upstream commit [`c19416e75cbc15f9a27f7e967ee81cb108761e30`](https://github.com/zb3/freej2me-web/tree/c19416e75cbc15f9a27f7e967ee81cb108761e30). Its Java build uses upstream sources plus the cumulative runtime compatibility patch described below, and its media build uses upstream sources and tools; its MIDI module was rebuilt with an original synthesized SoundFont (to avoid using the runtime's old, Roland-identified MIDI sound bank). See the repository's [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and [`LICENSE`](../LICENSE) for applicable licenses and attributions.

## Corresponding source for v0.1.0

[Download the complete corresponding-source archive](https://github.com/PoPRuns/pop-mobile-browser/releases/download/v0.1.0/pop-mobile-emulator-corresponding-source-v1.tar.gz) (SHA-256: `ad711845e72f1fbbd0491c3642bd2e35b98f4dfd959444e580a88b331cc3fcd9`). The release bundle contains the pinned upstream FreeJ2ME source and Java build scripts, modified FluidSynth 2.4.0 source, the original generated SoundFont and its generator, FFmpeg 7.1.1, pinned x264 commit `fe9e4a7f39d7a9fd208e4592238f9809d5936439` and patch, corresponding WebAssembly build scripts, and this site's adapter sources. The media build specifies Emscripten SDK `3.1.67`; FFmpeg was built with GPL features and x264.

## Active runtime compatibility

The Java source patch contains the general emulator corrections and the remaining game-specific (by SHA-256 class fingerprints) class-load transformations. The JavaScript bridge and catalogue adapter changes are described separately below.

### General corrections and settings

Some fixes made were universal and are upstream pull requests, in addition to fixes deployed to pop-mobile-browser itself:

| Upstream change | Local implementation |
|---|---|
| [#20](https://github.com/zb3/freej2me-web/pull/20), [#21](https://github.com/zb3/freej2me-web/pull/21), [#22](https://github.com/zb3/freej2me-web/pull/22) | JavaScript clip, arc and pointer-coordinate fixes (see below) |
| [#24](https://github.com/zb3/freej2me-web/pull/24) | Samsung AudioClip format array indexed with `type - 1` |
| [#25](https://github.com/zb3/freej2me-web/pull/25) | `GameCanvas.flushGraphics`: clip the requested height using `Math.min(getHeight()-y, height)` |
| [#28](https://github.com/zb3/freej2me-web/pull/28) | Optional `Sleep on thread yield`: replace static `Thread.yield()` calls in instrumented game classes with a 1 ms sleep, preserving interrupt status. Disabled by default |

### Sensor and LG compatibility (#84, #88)

The follow-up [`sensor-lg-compat.patch`](../vendor/freej2me-web/web/source-patches/sensor-lg-compat.patch) adds JSR-256 `SensorManager` discovery returning an empty sensor list and minimal DoCoMo gesture-reader fallbacks returning stationary motion. The DoCoMo namespace delegates to the runtime loader. These are compatibility stubs, not physical motion sensor implementations. Startup was verified with `8B0BDFED`, `6A52CA77`, `330DB980`, and `6940B262`; the last build logged one audio-related exception during the diagnostic test. The ten missing-JAD builds are not repaired by these changes.

The LG profile uses -202/-203 for left/right softkeys, Nokia-style direction/fire keys and separate pressed-key slots for the LG softkeys. Internal menus normalize the softkeys to the existing menu codes. The catalogue automatically selects LG for unambiguous LG device entries (original device metadata retained); mixed manufacturers remain ambiguous. Explicit `Phone type: ...` workbook overrides take precedence. LG is also selectable in the emulator menu. The combined runtime was verified locally with all four sensor builds and `B93B6965`; other automatically selected LG builds still require gameplay regression testing. No game JARs or Wasm binaries are modified.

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
| 2-in-1 Pack `7B67FCB6` | Classic + T2T | Move the idle 100 ms sleep outside the verified `p.run()` audio queue monitor |

**PoP 2008 #89 (`DC54AE4E`):** The fingerprinted `f.z()` method completes resource loading, then accesses `bU[-1]` in an optional audio block. A conforming JVM catches the resulting exception and returns; the CheerpJ trace unexpectedly proceeds past the negative access and freezes. The compatibility transformer removes only that optional block, preserving all resource extraction and cleanup. The traced workaround passed Firefox gameplay; the final class-load integration is pending local confirmation. No original game JAR is changed.

**PoP 2008 #87 (`A04B2D01`):** The Russian text tables use KOI8-R instead of modified UTF-8. `Koi8TextCompat` redirects the exact decoder class and checks the original table fingerprints before decoding KOI8-R. Other tables retain `readUTF()`; no game data is bundled or altered.

**TfS #97:** `TFSKeypadCompat` adds numeric keycode aliases (48–57) to the existing QWERTY/QWERTZ key-mapping switch in three exact class fingerprints (12 builds). The original letter, directional and softkey mappings remain intact. Both key press and release use the same mapping. No catalogue setting, emulator menu option or modification of the original game JAR is required.

**TfS #99 (`09FBCA5B`):** `BusyWaitCompat` inserts an interruption-safe 1 ms sleep before the `g.C` flag read in the fingerprinted `f.run()` audio polling loop. The backward branch can otherwise bypass the existing yield during startup. The frame-timing loop remains unchanged; the audio-only diagnostic resolved the Firefox startup hang. No original JAR or catalogue setting is changed.

**TfS #96 (`780EEE60`):** `LevelLoadingCompat` matches the exact `g.class` SHA-256 and replaces the invalid `sprites[-1]` access in the step 71 null guard with `null`, so the existing branch skips the missing sprite. The two-byte change preserves branch targets and all remaining loading code. The diagnostic passed level 1 gameplay; no original JAR or catalogue setting is changed.

### Superseded game-specific workarounds

The following builds now use catalogue compatibility settings instead of targeted, game-specific changes:

| Issue | CRC32 | Setting |
|---|---|---|
| [#5](https://github.com/PoPRuns/pop-mobile-browser/issues/5), [#31](https://github.com/PoPRuns/pop-mobile-browser/issues/31), [#9](https://github.com/PoPRuns/pop-mobile-browser/issues/9) | `0EF5CEC7`, `2EEAAC68`, `6E013D91`, `79090C1C`, `CFBBE441` | Sleep on thread yield |
| [#15](https://github.com/PoPRuns/pop-mobile-browser/issues/15), [#25](https://github.com/PoPRuns/pop-mobile-browser/issues/25) | `8445B410`, `F97F4761`, `7DABC0BA` | Sleep on thread yield |
| [#44](https://github.com/PoPRuns/pop-mobile-browser/issues/44) / [#48](https://github.com/PoPRuns/pop-mobile-browser/issues/48) | `0D51BB51`, `0A5883C7` | Sleep on thread yield; font fix retained |
| [#64](https://github.com/PoPRuns/pop-mobile-browser/issues/64), [#71](https://github.com/PoPRuns/pop-mobile-browser/issues/71) | `80B1E13B`, `D13D0727`, `CF079A77`, `BC17162F`, `893EE597` | Sleep on thread yield; unrelated #71 volume fix retained |
| [#67](https://github.com/PoPRuns/pop-mobile-browser/issues/67) | `3F298FFB` | Queue repaint calls + general height fix |

The [rotated pointer correction](../vendor/freej2me-web/web/source-patches/rotated-pointer.patch) inverts the X coordinate after swapping axes to match `TRANS_ROT270` for all pointer events.

### Native display sizes (#95)

The [display-size preset patch](../vendor/freej2me-web/web/source-patches/display-size-presets.patch) adds seven selectable sizes to reduce excessive fallback canvas area: 130x130, 220x176, 240x432, 320x480, 360x385, 400x240 and 480x640. The 130x130 preset also covers 120x130 (+8.33% area), and 360x385 covers 360x384 (+0.26% area). The catalogue typo 240x230 for CRC32 72E57907 should be corrected to 240x320 in the workbook and regenerated catalogue. The browser preset array matches the native menu; its selection algorithm is unchanged. The Harem Adventures 101x64 records are intentionally excluded: these builds need a larger canvas for the grey bar and should use the existing 128x128 preset via corrected workbook dimensions. The runtime JAR was updated by a targeted bytecode edit of ConfigScreen$1; the source patch expresses the equivalent changes for the next full upstream rebuild.

## Rebuild the Java emulator

The base Java changes are consolidated into [`pop-mobile-compat.patch`](../vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch). Apply the sensor/LG, rotated pointer and display-size follow-up patches after it. Use a fresh checkout of the pinned upstream revision, OpenJDK 17 and Apache Ant. Run the following from the root of the PoP Mobile Browser repository (the clone will be created in a new sibling directory):

```sh
SITE_ROOT="$(pwd)"
PATCH="$SITE_ROOT/vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch"
cd ..
git clone --config core.autocrlf=false https://github.com/zb3/freej2me-web.git freej2me-web-pop-build
cd freej2me-web-pop-build
git checkout --detach c19416e75cbc15f9a27f7e967ee81cb108761e30
git apply --check "$PATCH"
git apply "$PATCH"
git apply --check "$SITE_ROOT/vendor/freej2me-web/web/source-patches/sensor-lg-compat.patch"
git apply "$SITE_ROOT/vendor/freej2me-web/web/source-patches/sensor-lg-compat.patch"
git -c core.whitespace=cr-at-eol apply "$SITE_ROOT/vendor/freej2me-web/web/source-patches/rotated-pointer.patch"
git apply --check "$SITE_ROOT/vendor/freej2me-web/web/source-patches/display-size-presets.patch"
git apply "$SITE_ROOT/vendor/freej2me-web/web/source-patches/display-size-presets.patch"
ant -Dant.build.javac.source=1.8
```

If the source patch check fails solely because of upstream CRLF/LF differences, use `git apply --check --ignore-space-change "$PATCH"` followed by `git apply --ignore-space-change "$PATCH"`

To use the rebuilt Java emulator in a local site checkout, copy the resulting JAR (this replaces the vendored Java binary):

```sh
cp web/freej2me-web.jar "$SITE_ROOT/vendor/freej2me-web/web/freej2me-web.jar"
```

## Published binary fingerprints

| Component | SHA-256 |
| --- | --- |
| `vendor/freej2me-web/web/freej2me-web.jar` | `e452cecc5405dfdc945cd21aa7f6609e0cb44bffa54dd2f73247ebe7c153688e` |
| `vendor/freej2me-web/web/libmidi/libmidi.wasm` | `cfe6a6910c54d5a292b1edf6810f895d588f6c0c2841c7c4c78297097ead1d98` |
| `vendor/freej2me-web/web/libmedia/transcode/transcode.wasm` | `a8831d65180feea3ad3a05911c5197a4ce7fd34e0b5d14e5db038ea9c45c0d5b` |
| Generated `gm.sf2` within source bundle | `5b1f4a3873294197ee492a182ec955780b495db2ddfeb9635a4faef278cad34e` |

The base archive predates the Java compatibility fixes. Use the patches above and the current adapter sources when reproducing the bundled runtime. The original upstream media binary has documented source/build inputs but has not been independently reproduced by this project.

## Original FM General MIDI SoundFont

The *PoP Mobile Original FM GM* SoundFont and generated PCM samples are licensed GPL-3.0-or-later by PoP Mobile contributors. Source: [`tools/generate_fm_soundfont.py`](../tools/generate_fm_soundfont.py).
The generator creates its samples mathematically using FM/noise synthesis; it uses no third-party sample recordings. Its output covers 128 GM melodic programs and 47 supported drum notes. It is intentionally retro/synthetic, not an acoustic instrument emulation. To regenerate the `.sf2` from the repository root:

```sh
python3 tools/generate_fm_soundfont.py PoP-Mobile-FM-GM.sf2
sha256sum PoP-Mobile-FM-GM.sf2
```

The expected output SHA-256 is the `gm.sf2` fingerprint above. The SoundFont is compiled into `libmidi.wasm` using generated `gm.h`; it is not downloaded at runtime. Its Emscripten/FluidSynth build inputs are included in the release source archive. Running the Python generator alone does not rebuild Wasm. The rebuilt MIDI module was tested in Firefox. The earlier Roland-identified MIDI binary and SoundFont must not be published, including through Git history.

## Indexed PNG palette compatibility (#79)

The shared JavaScript image decoder normalizes oversized palettes in indexed PNGs with 1-, 2- or 4-bit pixel indices before calling `createImageBitmap()`. Excess `PLTE` entries and corresponding `tRNS` values (and `hIST` entries, if present) are removed and modified chunk lengths and CRCs are recalculated. The compressed pixel data and addressable palette colors and alpha values remain intact. Ordinary PNGs, non-PNGs and files with unrelated CRC errors are passed through. This fixes the opaque magenta logos observed in Prince of Persia 2008 (`CC50E27D`, `6A4E2F52` verified in Firefox); no game-specific fingerprints, catalogue settings or Java/MIDI binary changes are required.

## Pages build and validation

`tools/build_pages.py` generates the browser-ready `emulator/src/main.js` from the vendored `web/src/main.js` using resolution, phone profile, FPS and numpad hooks defined in `server.py`. The source-only `docs/` directory is intentionally excluded from the Pages artifact. The released site includes the required license/third-party notices and links to the corresponding-source release above. Test locally with `python3 -m unittest discover -s tests -p 'test_*.py'`, `node tests/test_jar_library.cjs`, `node tests/test_pages_sw.cjs`, and `python3 tools/build_pages.py`.
