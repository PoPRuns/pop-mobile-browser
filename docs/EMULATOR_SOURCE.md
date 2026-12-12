# Emulator source, build provenance and MIDI sound bank

This site bundles a reduced freej2me-web runtime, based on upstream commit [`c19416e75cbc15f9a27f7e967ee81cb108761e30`](https://github.com/zb3/freej2me-web/tree/c19416e75cbc15f9a27f7e967ee81cb108761e30). Its Java build uses upstream sources plus the cumulative runtime compatibility patch described below, and its media build uses upstream sources and tools; its MIDI module was rebuilt with an original synthesized SoundFont (to avoid using the runtime's old, Roland-identified MIDI sound bank). See the repository's [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and [`LICENSE`](../LICENSE) for applicable licenses and attributions.

## Corresponding source for v0.1.0

[Download the complete corresponding-source archive](https://github.com/PoPRuns/pop-mobile-browser/releases/download/v0.1.0/pop-mobile-emulator-corresponding-source-v1.tar.gz) (SHA-256: `ad711845e72f1fbbd0491c3642bd2e35b98f4dfd959444e580a88b331cc3fcd9`). The release bundle contains the pinned upstream FreeJ2ME source and Java build scripts, modified FluidSynth 2.4.0 source, the original generated SoundFont and its generator, FFmpeg 7.1.1, pinned x264 commit `fe9e4a7f39d7a9fd208e4592238f9809d5936439` and patch, corresponding WebAssembly build scripts, and this site's adapter sources. The media build specifies Emscripten SDK `3.1.67`; FFmpeg was built with GPL features and x264.

## Runtime compatibility patch

The bundled Java emulator includes the following compatibility fixes to address playback and performance issues:

| Issue | Game | Fix |
|---|---|---|
| [#11](https://github.com/PoPRuns/pop-mobile-browser/issues/11) | Harem Adventures – Chapter 1 | Added a 1 ms sleep to frame-deadline polling in `prince/l`. |
| [#5](https://github.com/PoPRuns/pop-mobile-browser/issues/5) | Sands of Time | CRC32 `0EF5CEC7`, `2EEAAC68`, `6E013D91`: use `Sleep on thread yield`; the targeted audio yield replacement is removed. |
| [#13](https://github.com/PoPRuns/pop-mobile-browser/issues/13) | Harem Adventures | Added 1 ms sleeps to paused-state polling in `F.run()` and audio polling in `L.run()`. |
| [#6](https://github.com/PoPRuns/pop-mobile-browser/issues/6) | Sands of Time (Sharp GX10) | Remapped CJSP sound references in `pop2/e` to the Vodafone sound API. Startup works; SMAF/MMF playback remains unsupported. |
| [#7](https://github.com/PoPRuns/pop-mobile-browser/issues/7) | Sands of Time | Restored standard key callbacks and corrected inherited repaint method references in the CanvasPlus-based `pop2/e` class. |
| [#31](https://github.com/PoPRuns/pop-mobile-browser/issues/31) | Sands of Time | CRC32 `79090C1C`: use `Sleep on thread yield`; the targeted audio yield replacement is removed. |
| [#8](https://github.com/PoPRuns/pop-mobile-browser/issues/8) | Sands of Time | Added a null fallback for the `MIDlet-Jar-URL` lookup in the verified `d.c()` method across three class fingerprints (four JAR builds). |
| [#9](https://github.com/PoPRuns/pop-mobile-browser/issues/9) | Sands of Time | CRC32 `CFBBE441`: use `Sleep on thread yield` (upstream PR #28); the targeted audio yield replacement is removed. |
| [#15](https://github.com/PoPRuns/pop-mobile-browser/issues/15) | Warrior Within | CRC32 `8445B410`: use `Sleep on thread yield`; the targeted audio yield replacement is removed. |
| [#17](https://github.com/PoPRuns/pop-mobile-browser/issues/17) | Warrior Within | Decode single-byte text in the verified German `c.class` decoder without relying on the default charset, preventing out-of-range font lookup indices. |
| [#18](https://github.com/PoPRuns/pop-mobile-browser/issues/18) | Warrior Within | Insert an interruption-safe 1 ms sleep at the verified `d.run()` audio polling loop header (CRC32 `4505D84D`); the other two builds are addressed in #35. |
| [#35](https://github.com/PoPRuns/pop-mobile-browser/issues/35) | Warrior Within | Insert an interruption-safe 1 ms sleep at the verified `e.run()` audio polling back edge (CRC32 `BE81D1D7` and `421E90B1`). |
| [#20](https://github.com/PoPRuns/pop-mobile-browser/issues/20) | Warrior Within | Allocate the missing one-byte level-read buffer in the verified `Z.class` (CRC32 `97C913AD`), preserving bytecode offsets and original level resources. |
| [#21](https://github.com/PoPRuns/pop-mobile-browser/issues/21) | Warrior Within | Extend single-byte text decoding to the verified Czech `a.class` (CRC32 `5E9733BD`), retaining the issue #17 decoder mapping. |
| [#22](https://github.com/PoPRuns/pop-mobile-browser/issues/22) | Warrior Within | Extend single-byte decoding to two verified `b.class` fingerprints, resolving text rendering for eight tested builds (CRC32 `1DC6D8D2`, `31A04206`, `C89A5F96`, `60B9E1C4`, `AB0D8D02`, `976D2BE3`, `6A257389`, `378A7FBD`). `BE544353` shares the first decoder; issue #36 confirmed its original directional controls work without an additional emulator patch. |
| [#25](https://github.com/PoPRuns/pop-mobile-browser/issues/25) | Warrior Within | CRC32 `F97F4761`, `7DABC0BA`: use `Sleep on thread yield`; the targeted startup yield replacement is removed. |
| [#26](https://github.com/PoPRuns/pop-mobile-browser/issues/26) | Warrior Within | Extend single-byte text decoding to two verified Compact Edition `b.class` fingerprints, resolving rendering failures for CRC32 `1BC8A118`, `478F8CA8`, `4687C3CC`, `964095C9`, `AD433632`. |
| [#42](https://github.com/PoPRuns/pop-mobile-browser/issues/42) | The Two Thrones | Fingerprint-specific audio queue lock, frame polling and serial callback scheduling fixes for 24 builds; Nokia softkey aliases for two mixed-mapping builds. A separate SHA-specific Motorola phone profile corrects one additional build. |
| [#44](https://github.com/PoPRuns/pop-mobile-browser/issues/44) / [#48](https://github.com/PoPRuns/pop-mobile-browser/issues/48) | The Two Thrones | Fingerprint-specific bitmap font vertical alignment correction for eight builds remains. CRC32 `0D51BB51`, `0A5883C7` use `Sleep on thread yield` instead of targeted polling replacements; the old #44/#48 polling fingerprints remain as a fallback when the option is off for unverified builds. |
| [#50](https://github.com/PoPRuns/pop-mobile-browser/issues/50) | The Two Thrones | Add an interruption-safe 1 ms sleep at the verified `e.run()` audio polling loop header (CRC32 `337769D5`), leaving frame timing unchanged. |
| [#67](https://github.com/PoPRuns/pop-mobile-browser/issues/67) | Classic (GB4ME) | CRC32 `3F298FFB`: use the workbook `Queue repaint calls` setting together with the general partial-flush height fix (upstream PR #25). The former fingerprint-specific direct-flush workaround has been removed after successful testing of the original game on rebuilt upstream. |
| [#68](https://github.com/PoPRuns/pop-mobile-browser/issues/68) / [#69](https://github.com/PoPRuns/pop-mobile-browser/issues/69) | Harem Adventures – Alternate Edition (Siemens C55/M50) | Initialize the pending menu-transition sentinel to -1 before first paint and add an interruption-safe 1 ms sleep inside the frame-deadline polling loop for six JARs (CRC32 `A791260A`, `6A1A60CE`, `94AD1927`, `B654CC46`, `9586EB5D`, `11103A1F`). Original 100 ms frame deadline retained. |
| [#70](https://github.com/PoPRuns/pop-mobile-browser/issues/70) | Classic (LG U8360) | Change the two 50 ms clock divisors in verified `e.run()` to 76 ms (CRC32 `3F3FA186`), matching the LG U880 reference in emulator tests. CRC32 `08598551` instead uses the workbook `Queue repaint calls` setting. |
| [#64](https://github.com/PoPRuns/pop-mobile-browser/issues/64) | Classic | CRC32 `80B1E13B`, `D13D0727`, `CF079A77`, `BC17162F`: use `Sleep on thread yield`; the targeted audio yield replacement is removed. |
| [#71](https://github.com/PoPRuns/pop-mobile-browser/issues/71) | Classic | For `893EE597`, use `Sleep on thread yield` instead of targeted audio/frame yield replacement. For `8AAF87CB`, retain the verified Samsung AudioClip volume normalization from 100 to 5. The shared Samsung format lookup uses `type - 1`. |
| [#73](https://github.com/PoPRuns/pop-mobile-browser/issues/73) | Classic | Restore the standard key callbacks and repaint owner in the verified JAM-adapted `b.class` of CRC32 `01A83997`. |
| 2-in-1 Pack `7B67FCB6` | Classic + T2T | Move the idle 100 ms sleep outside the verified `p.run()` audio queue monitor. |

Game-specific fixes are applied at class load time using exact SHA-256 class fingerprints. The Samsung AudioClip format correction and GameCanvas partial-flush height correction apply emulator-wide. Original game JARs and MIDI/media binaries remain unchanged; #70 intentionally adjusts a frame interval target. Precise timing equivalence has not been established.

## Rebuild the Java emulator

All 18 previously separate source patches have been consolidated into [`pop-mobile-compat.patch`](../vendor/freej2me-web/web/source-patches/pop-mobile-compat.patch). The cumulative patch preserves the Java source of the original ordered patch chain and includes subsequent compatibility fixes. The individual issue patches remain available in Git history; do not apply them in addition to the cumulative patch. The issue table above records the individual compatibility fixes.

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

The issue #50 binary update was built incrementally from the distributed JAR using the updated `T2TSchedulingCompat.java` source and `javac --release 8`; only that class and its nested classes were replaced. The full pinned-source Ant build remains the documented reproduction method.

The issue #68/#69 binary update was built incrementally from the distributed issue #50 JAR with the new `SiemensHACompat.java` helper and the matching `MIDletLoader` instrumentation hook. The full pinned-source Ant build remains the documented reproduction method. No experimental GB4ME changes are included.

The issue #70 binary update replaces only `T2TSchedulingCompat` and its nested classes in the supplied runtime (`e0ef3f43eaaa24289fd8d1b32b7e7c085a66c3158f623e34c5cfd04c8b48de81`), compiled with `javac --release 8`. That historical runtime also contained the then-undocumented #67 GB4ME helper classes and hook. These were preserved in #70, subsequently documented, and have now been removed as described below.

The #64/#71 update replaces only `T2TSchedulingCompat` and its nested classes (compiled with `javac --release 8`) and `com.samsung.util.AudioClip` (the tested ASM index correction). The corresponding source patch includes both changes. At the time of this update the #67 source gap remained. Audio distortion was observed in experimental gameplay tests and is not claimed fixed.

The #73 update replaces only `T2TSchedulingCompat` and its nested classes (`javac --release 8`). It restores the three verified bytecode differences in the affected canvas rather than distributing any game class. At the time of this update the #67 source gap remained.

The [upstream PR #25](https://github.com/zb3/freej2me-web/pull/25) backport changes only two instruction bytes in `GameCanvas.class` (replacing the extra `iload_2; isub` with two `nop` instructions to preserve code offsets). The source patch implements the equivalent one-line correction: `height = Math.min(getHeight()-y, height);`. All other JAR entries are unchanged. The input JAR SHA-256 was `5e5e7bc07b995ac6caebed260792891c612a5c3c20cc5562b467cb89c0cac5eb`.

The previous maintenance update reconstructed the missing #67 helper sources and loader hook from the shipped bytecode. On December 12, 2026, testing of the original GB4ME JAR (`3F298FFB`) on a locally rebuilt upstream emulator confirmed that queued repaint plus PR #25 renders the introduction and gameplay, including the HUD. See [upstream issue #26](https://github.com/zb3/freej2me-web/issues/26). The custom `GB67Flush` and `GB67RenderCompat` sources, compiled classes and `MIDletLoader` hook have therefore been removed. The #67 cleanup recompiled only `MIDletLoader.class` from the cumulative patch using `javac --release 8` against the previous JAR (`6e41225c38306134c45ebbae9f6ebb73caf146a1f27e59e1b9eed352d196ee5d`), removed the two helper classes, and preserved every other JAR entry byte-for-byte, including the three nested loader classes and the corrected `GameCanvas.class`. Normalized loader disassembly confirms that only the obsolete helper invocation and its argument load were removed; `SiemensHACompat` and the other instrumentation hooks remain.

For `3F298FFB`, retain the workbook `Queue repaint calls` directive alongside `Limit FPS to 60` and regenerate the catalogue (`queuedPaint: true`). A saved manual repaint override can take precedence over the catalogue default; enable queued repaint explicitly if necessary.

## Sleep on thread yield (upstream PR #28)

The workbook importer recognizes `Sleep on thread yield` as a standalone directive in any of the three notes columns (R, S or T), including semicolon- or newline-separated notes. The catalogue emits `yieldAsSleep: true` only for matching builds. The player explicitly supplies `on` or `off`, and the setting can be changed through the Compatibility menu (restart required). Manual overrides are stored per JAR SHA-256, like queued repaint.

[Upstream PR #28](https://github.com/zb3/freej2me-web/pull/28) replaces static calls to `Thread.yield()` in instrumented game classes with an interruption-safe 1 ms sleep when enabled. Fifteen original JARs were tested successfully on the upstream development build. The redundant #5, #9, #15, #25, #31, #64 and #71 polling transformations have been removed. The #44/#48 targeted polling transformations are bypassed when the option is on; the original fallback remains for unverified builds. Six #42 builds and the #13 Harem Adventures build remained frozen in upstream tests with the option enabled, so their existing targeted fixes remain. The #71 volume normalization and #48 font correction are unchanged. The cumulative source patch was applied to the pinned upstream revision and the full Ant build succeeded on OpenJDK 21. The shipped JAR and loader regression test were also verified separately. Exact gameplay timing equivalence and browser regression testing on the updated PoP runtime remain outstanding.

This incremental build recompiles the `MIDletLoader`, `BusyWaitCompat` and `T2TSchedulingCompat` class families with `javac --release 8` against the previous JAR (`73b5a7a9e4f26c1581a22867e53fc830f34aff8cd563790c966b103c109fbd15`). All other JAR entries, including the GameCanvas height fix, Samsung AudioClip correction and T2T bitmap font correction, remain byte-for-byte unchanged. Regenerate the catalogue from the updated workbook before deploying this emulator.

A local build may have a different archive hash, for example due to compiler or ZIP metadata. The published-binary fingerprint checks below still refer to the distributed JAR; replacing it for a new release requires the usual binary validation and release metadata updates. Rebuilding the Java component does not rebuild the media or MIDI WebAssembly modules.

The v0.1.0 corresponding-source archive, cumulative patch and current site adapter sources document the runtime changes, including the removal of the obsolete #67 workaround noted above. The previous helper sources remain available in Git history. Complete rebuild equivalence remains to be verified.

## Published binary fingerprints

| Component | SHA-256 |
| --- | --- |
| `vendor/freej2me-web/web/freej2me-web.jar` | `d85627e72c97f852f0aae8b7b5e0636ce6198ed02f84259b2efccbf696f5a295` |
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
