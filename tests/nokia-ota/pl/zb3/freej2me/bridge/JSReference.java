package pl.zb3.freej2me.bridge;

/** Only the native identity function is needed by the real PlayerEventHandler. */
public class JSReference {
    public static long getWeakObjectId(Object object) { return System.identityHashCode(object); }
}
