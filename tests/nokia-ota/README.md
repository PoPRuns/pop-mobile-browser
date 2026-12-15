# Nokia OTA regression

Tests build original synthetic tone data (basic and temporary song, Unicode title,
pattern reuse, repetition, notes/rests, modifiers, tempo, scale, style, volume),
validate standard MIDI events with the JDK, and exercise the real Sound and
BasePlayer classes using test-only substitutes for the CheerpJ native calls.
No copyrighted game resources or native doubles are packaged in the runtime.

From the FreeJ2ME-Web checkout after building the Java JAR:

```sh
python3 tests/nokia-ota/run.py web/freej2me-web.jar
```

Optional: when the compiled MIDI WASM is available, Node.js can run the real
AudioWorklet processor offline and check non-silent PCM:

```sh
python3 tests/nokia-ota/run.py web/freej2me-web.jar --renderer web/libmidi
```

This does not replace a browser/CheerpJ playback test.
