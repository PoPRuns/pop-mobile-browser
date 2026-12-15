package pl.zb3.freej2me.bridge.media;

/** Test-only substitute for the CheerpJ native calls; never packaged in the runtime. */
public class MidiBridge {
    public static final Object HANDLE = new Object();
    public static byte[] sequence;
    public static int plays, loads, stops, loop;
    public static boolean playing;
    public static double volume;
    public static Object getMidiPlayer() { return HANDLE; }
    public static int midiSetSequence(Object handle, byte[] data) {
        check(handle); loads++; sequence = data.clone(); playing = false; return 100;
    }
    public static void midiPlay(Object handle) { check(handle); plays++; playing = true; }
    public static void midiStop(Object handle) { check(handle); stops++; playing = false; }
    public static void midiLoop(Object handle, int count) { check(handle); loop = count; }
    public static int midiGetPosition(Object handle) { check(handle); return 0; }
    public static double midiSetVolume(Object handle, double value) {
        check(handle); volume = value; return volume;
    }
    public static void end() { playing = false; PlayerEventHandler.onPlayerStop(HANDLE); }
    private static void check(Object handle) {
        if (handle != HANDLE) throw new AssertionError("Unexpected MIDI device");
    }
}
