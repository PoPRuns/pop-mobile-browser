import java.lang.reflect.Field;
import java.util.Map;
import org.recompile.freej2me.Config;
import org.recompile.freej2me.ConfigScreen;

public class DisplaySizesTest {
    public static void main(String[] args) throws Exception {
        Field map = ConfigScreen.class.getDeclaredField("menuMap");
        map.setAccessible(true);
        Object[] sizes = (Object[]) ((Map<?, ?>) map.get(new ConfigScreen(new Config()))).get("size");
        for (Object size : sizes) {
            Field id = size.getClass().getDeclaredField("id");
            id.setAccessible(true);
            System.out.println(id.get(size));
        }
    }
}
