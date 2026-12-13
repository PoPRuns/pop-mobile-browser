import java.lang.reflect.*;
import org.recompile.freej2me.FreeJ2ME;
import org.recompile.mobile.Mobile;
import org.recompile.mobile.MobilePlatform;
import pl.zb3.freej2me.bridge.shell.InputListener;
import pl.zb3.freej2me.bridge.shell.PointerEvent;
import sun.misc.Unsafe;

public class RotatedPointerTest {
    static class Platform extends MobilePlatform {
        int x, y, kind;
        Platform() { super("", 240, 400); }
        public void pointerPressed(int x, int y) { record(x, y, 1); }
        public void pointerDragged(int x, int y) { record(x, y, 2); }
        public void pointerReleased(int x, int y) { record(x, y, 3); }
        void record(int x, int y, int kind) { this.x=x; this.y=y; this.kind=kind; }
    }

    static void set(Object o, String name, Object value) throws Exception {
        Field f = o.getClass().getDeclaredField(name);
        f.setAccessible(true);
        f.set(o, value);
    }

    static void check(Platform p, int x, int y, int kind) {
        if (p.x != x || p.y != y || p.kind != kind)
            throw new AssertionError("Expected " + x + "," + y + " got " + p.x + "," + p.y);
    }

    public static void main(String[] args) throws Exception {
        // Bypass constructors that require browser-native graphics.
        Field f = Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        Unsafe u = (Unsafe) f.get(null);
        FreeJ2ME app = (FreeJ2ME) u.allocateInstance(FreeJ2ME.class);
        Platform p = (Platform) u.allocateInstance(Platform.class);
        Mobile.setPlatform(p);
        Constructor<?> c = Class.forName("org.recompile.freej2me.FreeJ2ME$3").getDeclaredConstructor(FreeJ2ME.class);
        c.setAccessible(true);
        InputListener listener = (InputListener) c.newInstance(app);
        for (int[] size : new int[][] {{240,400},{360,640},{400,240}}) {
            int w=size[0], h=size[1];
            set(app,"lcdWidth",w);
            set(app,"lcdHeight",h);
            for (boolean rotate : new boolean[] {false,true}) {
                set(app,"rotateDisplay",rotate);
                for (int[] xy : new int[][] {{0,0},{w-1,0},{0,h-1},{w-1,h-1},{37,81},{-2,h+3}}) {
                    int x=xy[0], y=xy[1];
                    PointerEvent e = new PointerEvent(rotate ? y : x, rotate ? w-1-x : y);
                    listener.pointerPressed(e); check(p,x,y,1);
                    listener.pointerDragged(e); check(p,x,y,2);
                    listener.pointerReleased(e); check(p,x,y,3);
                }
            }
        }
        System.out.println("Rotated pointer checks passed");
    }
}
