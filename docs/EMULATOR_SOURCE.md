# Emulator source, build provenance and MIDI sound bank

This site bundles a reduced freej2me-web runtime, based on upstream commit [`c19416e75cbc15f9a27f7e967ee81cb108761e30`](https://github.com/zb3/freej2me-web/tree/c19416e75cbc15f9a27f7e967ee81cb108761e30). Its Java build uses upstream sources plus the cumulative runtime compatibility patch described below, and its media build uses upstream sources and tools; its MIDI module was rebuilt with an original synthesized SoundFont (to avoid using the runtime's old, Roland-identified MIDI sound bank). See the repository's [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and [`LICENSE`](../LICENSE) for applicable licenses and attributions.

## Corresponding source for v0.1.0

[Download the complete corresponding-source archive](https://github.com/PoPRuns/pop-mobile-browser/releases/download/v0.1.0/pop-mobile-emulator-corresponding-source-v1.tar.gz) (SHA-256: `ad711845e72f1fbbd0491c3642bd2e35b98f4dfd959444e580a88b331cc3fcd9`). The release bundle contains the pinned upstream FreeJ2ME source and Java build scripts, modified FluidSynth 2.4.0 source, the original generated SoundFont and its generator, FFmpeg 7.1.1, pinned x264 commit `fe9e4a7f39d7a9fd208e4592238f9809d5936439` and patch, corresponding WebAssembly build scripts, and this site's adapter sources. The media build specifies Emscripten SDK `3.1.67`; FFmpeg was built with GPL features and x264.

## Active runtime compatibility

The Java source patch contains the general emulator corrections and the remaining game-specific class-load transformations. Exact SHA-256 class fingerprints restrict the latter to known class implementations; original game JARs are unchanged. The JavaScript bridge and catalogue adapter changes are described separately below.

### General corrections and settings

| Upstream change | Local implementation |
|---|---|
| [#20](https://github.com/zb3/freej2me-web/pull/20), [#21](https://github.com/zb3/freej2me-web/pull/21), [#22](https://github.com/zb3/freej2me-web/pull/22) | JavaScript clip, arc and pointer-coordinate fixes (see below). |
| [#24](https://github.com/zb3/freej2me-web/pull/24) | Samsung AudioClip format array indexed with `type - 1`. |
| [#25](https://github.com/zb3/freej2me-web/pull/25) | `GameCanvas.flushGraphics`: clip the requested height using `Math.min(getHeight()-y, height)`. |
| [#28](https://github.com/zb3/freej2me-web/pull/28) | Optional `Sleep on thread yield`: replace static `Thread.yield()` calls in instrumented game classes with a 1 ms sleep, preserving interrupt status. Disabled by default. |

### Retained game-specific fixes

| Issue | Game | Fix |
|---|---|---|
| [#11](https://github.com/PoPRuns/pop-mobile-browser/issues/11) | Harem Adventures – Chapter 1 | Added a 1 ms sleep to frame-deadline polling in `prince/l`. |
| [#13](https://github.com/PoPRuns/pop-mobile-browser/issues/13) | Harem Adventures | Added 1 ms sleeps to paused-state polling in `F.run()` and audio polling in `L.run()`. |
| [#68](https://github.com/PoPRuns/pop-mobile-browser/issues/68) / [#69](https://github.com/PoPRuns/pop-mobile-browser/issues/69) | Harem Adventures – Alternate Edition (Siemens C55/M50) | Initialize the pending menu-transition sentinel to -1 before first paint and add an interruption-safe 1 ms sleep inside the frame-deadline polling loop for six JARs (CRC32 `A791260A`, `6A1A60CE`, `94AD1927`, `B654CC46`, `9586EB5D`, `11103A1F`). Original 100 ms frame deadline retained. |
| [#6](https://github.com/PoPRuns/pop-mobile-browser/issues/6) | Sands of Time (Sharp GX10) | Remapped CJSP sound references in `pop2/e` to the Vodafone sound API. Startup works; SMAF/MMF playback remains unsupported. |
| [#7](https://github.com/PoPRuns/pop-mobile-browser/issues/7) | Sands of Time | Restored standard key callbacks and corrected inherited repaint method references in the CanvasPlus-based `pop2/e` class. |
| [#8](https://github.com/PoPRuns/pop-mobile-browser/issues/8) | Sands of Time | Added a null fallback for the `MIDlet-Jar-URL` lookup in the verified `d.c()` method across three class fingerprints (four JAR builds). |
| [#17](https://github.com/PoPRuns/pop-mobile-browser/issues/17) | Warrior Within | Decode single-byte text in the verified German `c.class` decoder without relying on the default charset, preventing out-of-range font lookup indices. |
| [#18](https://github.com/PoPRuns/pop-mobile-browser/issues/18) | Warrior Within | Insert an interruption-safe 1 ms sleep at the verified `d.run()` audio polling loop header (CRC32 `4505D84D`); the other two builds are addressed in #35. |
| [#20](https://github.com/PoPRuns/pop-mobile-browser/issues/20) | Warrior Within | Allocate the missing one-byte level-read buffer in the verified `Z.class` (CRC32 `97C913AD`), preserving bytecode offsets and original level resources. |
| [#21](https://github.com/PoPRuns/pop-mobile-browser/issues/21) | Warrior Within | Extend single-byte text decoding to the verified Czech `a.class` (CRC32 `5E9733BD`), retaining the issue #17 decoder mapping. |
| [#22](https://github.com/PoPRuns/pop-mobile-browser/issues/22) | Warrior Within | Extend single-byte decoding to two verified `b.class` fingerprints, resolving text rendering for eight tested builds (CRC32 `1DC6D8D2`, `31A04206`, `C89A5F96`, `60B9E1C4`, `AB0D8D02`, `976D2BE3`, `6A257389`, `378A7FBD`). `BE544353` shares the first decoder; issue #36 confirmed its original directional controls work without an additional emulator patch. |
| [#26](https://github.com/PoPRuns/pop-mobile-browser/issues/26) | Warrior Within | Extend single-byte text decoding to two verified Compact Edition `b.class` fingerprints, resolving rendering failures for CRC32 `1BC8A118`, `478F8CA8`, `4687C3CC`, `964095C9`, `AD433632`. |
| [#35](https://github.com/PoPRuns/pop-mobile-browser/issues/35) | Warrior Within | Insert an interruption-safe 1 ms sleep at the verified `e.run()` audio polling back edge (CRC32 `BE81D1D7` and `421E90B1`). |
| [#42](https://github.com/PoPRuns/pop-mobile-browser/issues/42) | The Two Thrones | Fingerprint-specific audio queue lock, frame polling and serial callback scheduling fixes for 24 builds; Nokia softkey aliases for two mixed-mapping builds. A separate SHA-specific Motorola phone profile corrects one additional build. |
| [#44](https://github.com/PoPRuns/pop-mobile-browser/issues/44) / [#48](https://github.com/PoPRuns/pop-mobile-browser/issues/48) | The Two Thrones | Bitmap glyph atlas vertical alignment correction for eight builds (five class fingerprints). The scheduling workaround is superseded; see below. Keep the game-specific correction: the renderer uses an inclusive-bottom clip, whereas MIDP defines `BOTTOM` at the outer edge (`y - imageHeight`). |
| [#50](https://github.com/PoPRuns/pop-mobile-browser/issues/50) | The Two Thrones | Add an interruption-safe 1 ms sleep at the verified `e.run()` audio polling loop header (CRC32 `337769D5`), leaving frame timing unchanged. |
| [#70](https://github.com/PoPRuns/pop-mobile-browser/issues/70) | Classic (LG U8360) | Change the two 50 ms clock divisors in verified `e.run()` to 76 ms (CRC32 `3F3FA186`), matching the LG U880 reference in emulator tests. CRC32 `08598551` instead uses the workbook `Queue repaint calls` setting. |
| [#71](https://github.com/PoPRuns/pop-mobile-browser/issues/71) | Classic | Normalize Samsung AudioClip volume from 100 to 5 in verified `8AAF87CB`. The scheduling workaround for `893EE597` is superseded. |
| [#73](https://github.com/PoPRuns/pop-mobile-browser/issues/73) | Classic | Restore the standard key callbacks and repaint owner in the verified JAM-adapted `b.class` of CRC32 `01A83997`. |
| 2-in-1 Pack `7B67FCB6` | Classic + T2T | Move the idle 100 ms sleep outside the verified `p.run()` audio queue monitor. |

Six #42 T2T builds and the #13 HA build still froze with the generic yield setting enabled. Their extra polling/locking fixes remain. The #70 fix intentionally adjusts a frame interval; precise timing equivalence has not been established for the scheduling fixes.

### Superseded game-specific workarounds

The following builds now use catalogue compatibility settings instead of targeted bytecode changes. Historical implementations remain in Git history, not in the active patch.

| Issue | CRC32 | Setting |
|---|---|---|
| [#5](https://github.com/PoPRuns/pop-mobile-browser/issues/5), [#31](https://github.com/PoPRuns/pop-mobile-browser/issues/31), [#9](https://github.com/PoPRuns/pop-mobile-browser/issues/9) | `0EF5CEC7`, `2EEAAC68`, `6E013D91`, `79090C1C`, `CFBBE441` | Sleep on thread yield |
| [#15](https://github.com/PoPRuns/pop-mobile-browser/issues/15), [#25](https://github.com/PoPRuns/pop-mobile-browser/issues/25) | `8445B410`, `F97F4761`, `7DABC0BA` | Sleep on thread yield |
| [#44](https://github.com/PoPRuns/pop-mobile-browser/issues/44) / [#48](https://github.com/PoPRuns/pop-mobile-browser/issues/48) | `0D51BB51`, `0A5883C7` | Sleep on thread yield; font fix retained |
| [#64](https://github.com/PoPRuns/pop-mobile-browser/issues/64), [#71](https://github.com/PoPRuns/pop-mobile-browser/issues/71) | `80B1E13B`, `D13D0727`, `CF079A77`, `BC17162F`, `893EE597` | Sleep on thread yield; unrelated #71 volume fix retained |
| [#67](https://github.com/PoPRuns/pop-mobile-browser/issues/67) | `3F298FFB` | Queue repaint calls + general height fix; retain Limit FPS to 60 |

`D4CF9C40` shares a former #44/#48 frame-polling fingerprint but ran in the upstream development build with sleep compatibility disabled. Only its font fix is needed based on that test. The three remaining #44/#48 polling fingerprints and fallback have been removed; no additional spreadsheet annotation is needed.

The 15 yield-enabled builds above passed tests on the upstream development build. The importer recognizes `Sleep on thread yield` in workbook columns R, S or T, including semicolon- or newline-separated notes, and emits `yieldAsSleep: true` for matching builds only. The player supplies `on` or `off`; manual overrides persist per JAR SHA-256 and changes require a restart. Manual repaint overrides can likewise supersede the workbook default.

## Rebuild the Java emulator

The active Java changes are consolidated into [`pop-mobile-compat.patch`](../vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch). Apply only this cumulative patch. Historical issue patches and removed workarounds are available in Git history.

Use a fresh checkout of the pinned upstream revision, OpenJDK 17 and Apache Ant. Run the following from the root of the PoP Mobile Browser repository (the clone will be created in a new sibling directory):

```sh
SITE_ROOT="$(pwd)"
PATCH="$SITE_ROOT/vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch"
cd ..
git clone --config core.autocrlf=false https://github.com/zb3/freej2me-web.git freej2me-web-pop-build
cd freej2me-web-pop-build
git checkout --detach c19416e75cbc15f9a27f7e967ee81cb108761e30
git apply --check "$PATCH"
git apply "$PATCH"
ant -Dant.build.javac.source=1.8
```

If the source patch check fails solely because of upstream CRLF/LF differences, use `git apply --check --ignore-space-change "$PATCH"` followed by `git apply --ignore-space-change "$PATCH"`. Do not bypass other patch failures.

To use the rebuilt Java emulator in a local site checkout, copy the resulting JAR (this replaces the vendored Java binary):

```sh
cp web/freej2me-web.jar "$SITE_ROOT/vendor/freej2me-web/web/freej2me-web.jar"
```

### Current Java binary provenance

The current JAR is an incremental update of `d85627e72c97f852f0aae8b7b5e0636ce6198ed02f84259b2efccbf696f5a295`, recompiling the `MIDletLoader` and `T2TSchedulingCompat` class families with `javac --release 8`. All unrelated JAR entries are unchanged. The earlier #67 helper sources were reconstructed, then removed along with the binary helpers after queued repaint plus upstream PR #25 was verified. The height backport remains the original two-byte incremental correction, with equivalent source in the cumulative patch. Historical binary changes are recorded in Git history; accepted historical fingerprints are retained by the public snapshot verifier.

The cumulative patch applies cleanly to the pinned revision and builds with Ant (tested on OpenJDK 21). A disassembly comparison of the 46 patched class files found only the expected two `nop` instructions in the shipped GameCanvas and two unused local constant loads in the Ant build of T2TSchedulingCompat. Archive hashes can differ due to compiler and ZIP metadata; full binary equivalence is not claimed. A Java rebuild does not rebuild the media or MIDI WebAssembly components. The v0.1.0 corresponding-source archive predates the cumulative Java changes; use it together with the current source patch and adapter sources.

## Published binary fingerprints

| Component | SHA-256 |
| --- | --- |
| `vendor/freej2me-web/web/freej2me-web.jar` | `de9bc5ef7ef4ace3940f3a45a5441ceac5095f7f6ae181dc2a56c9d6c7be2fd5` |
| `vendor/freej2me-web/web/libmidi/libmidi.wasm` | `cfe6a6910c54d5a292b1edf6810f895d588f6c0c2841c7c4c78297097ead1d98` |
| `vendor/freej2me-web/web/libmedia/transcode/transcode.wasm` | `a8831d65180feea3ad3a05911c5197a4ce7fd34e0b5d14e5db038ea9c45c0d5b` |
| Generated `gm.sf2` within source bundle | `5b1f4a3873294197ee492a182ec955780b495db2ddfeb9635a4faef278cad34e` |

The base archive predates the Java compatibility fixes. Use the cumulative patch above and the current adapter sources when reproducing the bundled runtime. The original upstream media binary has documented source/build inputs but has not been independently reproduced by this project.

## Original FM General MIDI SoundFont

The *PoP Mobile Original FM GM* SoundFont and generated PCM samples are licensed GPL-3.0-or-later by PoP Mobile contributors. Source: [`tools/generate_fm_soundfont.py`](../tools/generate_fm_soundfont.py).
The generator creates its samples mathematically using FM/noise synthesis; it uses no third-party sample recordings. Its output covers 128 GM melodic programs and 47 supported drum notes. It is intentionally retro/synthetic, not an acoustic instrument emulation. To regenerate the `.sf2` from the repository root:

```sh
python3 tools/generate_fm_soundfont.py PoP-Mobile-FM-GM.sf2
sha256sum PoP-Mobile-FM-GM.sf2
```

The expected output SHA-256 is the `gm.sf2` fingerprint above. The SoundFont is compiled into `libmidi.wasm` using generated `gm.h`; it is not downloaded at runtime. Its Emscripten/FluidSynth build inputs are included in the release source archive. Running the Python generator alone does not rebuild Wasm. The rebuilt MIDI module was tested in Firefox. The earlier Roland-identified MIDI binary and SoundFont must not be published, including through Git history.

## Phone profile selection

The catalogue importer derives a `phoneType` hint from the workbook's `Device(s)` column. Recognized single-manufacturer entries select Nokia, Siemens, Motorola or SonyEricsson; unknown, unsupported and mixed entries use the emulator's Nokia default. This is a compatibility hint, not full hardware emulation. The original device text remains unchanged.

The player's manual phone profile override is saved in browser storage per JAR SHA-256. Existing catalogues without `phoneType` retain the emulator's previous behavior until reimported. Older manual settings are not automatically migrated because they may be shared by multiple builds.

## Classic graphics and input compatibility (#59/#60)

The vendored JavaScript bridge ignores negative `drawArc` dimensions and non-positive `fillArc` dimensions as required by MIDP. Pointer press, drag and release (mouse and touch) share the same canvas-relative coordinate conversion using client coordinates and the bounding rectangle. These are frontend changes; no Java or MIDI binary rebuild is required.

For CRC32 `86C839F8`, use `Queue repaint calls; Phone type: Siemens` in the workbook notes. The explicit `Phone type:` directive accepts Nokia, Siemens, Motorola and SonyEricsson, overrides automatic device inference, and preserves the historical device column. Manual per-JAR profile overrides remain available.

## Classic empty clipping regions (#58)

The JavaScript graphics bridge clamps negative clip width and height to zero before constructing the HTML Canvas clipping path. MIDP requires a zero or negative dimension to produce an empty clip. In the affected Classic menu, a background restoration draw with clip `(102400, 102400, -204800, -204800)` would otherwise overwrite the entire menu. The correction retains the game’s original incremental rendering and animation logic, and does not change the Java or MIDI binaries.

## Pages build and validation

`tools/build_pages.py` generates the browser-ready `emulator/src/main.js` from the vendored `web/src/main.js` using resolution, phone profile, FPS and numpad hooks defined in `server.py`. The source-only `docs/` directory is intentionally excluded from the Pages artifact. The released site includes the required license/third-party notices and links to the corresponding-source release above.

Test locally with `python3 -m unittest discover -s tests -p 'test_*.py'`, `node tests/test_jar_library.cjs`, `node tests/test_pages_sw.cjs`, and `python3 tools/build_pages.py`. A browser audio acceptance test is still useful after future binary changes.
