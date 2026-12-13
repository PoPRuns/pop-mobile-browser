import com.nttdocomo.device.gesturereader.RollData;
import com.nttdocomo.device.gesturereader.RollReader;
import com.nttdocomo.device.gesturereader.ShakeReader;
import javax.microedition.sensor.SensorManager;
import org.recompile.freej2me.Config;
import org.recompile.freej2me.ConfigScreen;
import org.recompile.mobile.MIDletLoader;
import org.recompile.mobile.Mobile;
import pl.zb3.freej2me.bridge.shell.KeyEvent;
import java.io.File;
import java.lang.reflect.Field;
import java.util.Map;
import java.util.HashSet;
import java.util.Set;

public class SensorLgTest {
    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    private static void keys() throws Exception {
        Mobile.lg = true;
        int[][] expected = {
            {KeyEvent.VK_F1, -202}, {KeyEvent.VK_Q, -202},
            {KeyEvent.VK_F2, -203}, {KeyEvent.VK_W, -203},
            {KeyEvent.VK_UP, -1}, {KeyEvent.VK_DOWN, -2},
            {KeyEvent.VK_LEFT, -3}, {KeyEvent.VK_RIGHT, -4},
            {KeyEvent.VK_ENTER, -5}, {KeyEvent.VK_5, 53}, {KeyEvent.VK_6, 54},
            {KeyEvent.VK_NUMPAD5, 53}, {KeyEvent.VK_NUMPAD6, 54}
        };
        for (int[] pair : expected) {
            check(Mobile.getMobileKey(pair[0]) == pair[1], "LG code " + pair[0]);
        }
        check(Mobile.normalizeKey(-202) == -6, "Left menu softkey");
        check(Mobile.normalizeKey(-203) == -7, "Right menu softkey");
        check(Mobile.normalizeKey(-5) == -5, "Fire");
        Set<Integer> indices = new HashSet<Integer>();
        for (int code : new int[]{-202, -203, -1, -2, -3, -4, -5, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 42, 35, 20, 21, 22, 23}) {
            int index = Mobile.getPressedKeyIndex(code);
            check(index >= 0 && index < 130 && indices.add(index), "Pressed-key collision " + code);
        }
        Mobile.lg = false;
        Mobile.nokia = true;
        check(Mobile.getMobileKey(KeyEvent.VK_F1) == -6, "Nokia left");
        check(Mobile.getMobileKey(KeyEvent.VK_F2) == -7, "Nokia right");
        check(Mobile.getMobileKey(KeyEvent.VK_ENTER) == -5, "Nokia fire");
        Mobile.nokia = false;
        Mobile.siemens = true;
        check(Mobile.getMobileKey(KeyEvent.VK_F1) == -1, "Siemens left");
        check(Mobile.getMobileKey(KeyEvent.VK_F2) == -4, "Siemens right");
        Mobile.siemens = false;
        Mobile.motorola = true;
        check(Mobile.getMobileKey(KeyEvent.VK_F1) == -21, "Motorola left");
        check(Mobile.getMobileKey(KeyEvent.VK_F2) == -22, "Motorola right");
        Mobile.motorola = false;
        Mobile.sonyEricsson = true;
        check(Mobile.getMobileKey(KeyEvent.VK_F1) == -6, "Sony Ericsson left");
        check(Mobile.getMobileKey(KeyEvent.VK_F2) == -7, "Sony Ericsson right");
        Mobile.sonyEricsson = false;
        check(Mobile.getMobileKey(KeyEvent.VK_UP) == 50, "Standard up");
        check(Mobile.getMobileKey(KeyEvent.VK_F1) == -6, "Standard left softkey");
        Field map = ConfigScreen.class.getDeclaredField("menuMap");
        map.setAccessible(true);
        Object[] profiles = (Object[]) ((Map<?, ?>) map.get(new ConfigScreen(new Config()))).get("phone");
        Set<String> names = new HashSet<String>();
        for (Object profile : profiles) {
            Field id = profile.getClass().getDeclaredField("id");
            id.setAccessible(true);
            names.add((String) id.get(profile));
        }
        check(names.size() == 6 && names.contains("LG") && names.contains("Nokia") && names.contains("Standard") && names.contains("Siemens") && names.contains("Motorola") && names.contains("SonyEricsson"), "Profile menu");
    }

    public static void main(String[] args) throws Exception {
        keys();
        try (MIDletLoader loader = MIDletLoader.getMIDletLoader(new File(args[0]))) {
            check(loader.loadClass("javax.microedition.sensor.SensorManager") == SensorManager.class, "SensorManager delegation");
            check(loader.loadClass("com.nttdocomo.device.gesturereader.RollReader") == RollReader.class, "RollReader delegation");
            check(loader.loadClass("com.nttdocomo.device.gesturereader.RollData") == RollData.class, "RollData delegation");
            check(loader.loadClass("com.nttdocomo.device.gesturereader.ShakeReader") == ShakeReader.class, "ShakeReader delegation");
        }
        check(SensorManager.findSensors(null, null).length == 0, "Empty sensor discovery");
        check(SensorManager.findSensors("sensor:acceleration").length == 0, "Empty URL discovery");
        RollReader reader = RollReader.getRollReader(0);
        reader.start();
        reader.recenter();
        for (float[] motion : new float[][]{reader.getRollData().getAccumulatedMotion(), reader.getRollData().getImmediateMotion()}) {
            check(motion.length == 2 && motion[0] == 0 && motion[1] == 0, "Stationary motion");
        }
        check(ShakeReader.getShakeReader(0) != null, "ShakeReader fallback");
        System.out.println("Sensor and LG compatibility checks passed");
    }
}
