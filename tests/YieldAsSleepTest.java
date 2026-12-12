import java.io.ByteArrayInputStream;
import java.io.File;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.jar.JarEntry;
import java.util.jar.JarOutputStream;
import java.nio.file.Files;
import org.objectweb.asm.ClassAdapter;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.MethodAdapter;
import org.objectweb.asm.MethodVisitor;
import org.objectweb.asm.Opcodes;
import org.recompile.freej2me.Config;
import org.recompile.mobile.MIDletLoader;

public class YieldAsSleepTest implements Opcodes {
    private static final String PROBE = "testgame/YieldProbe";
    private static final String THREAD = "java/lang/Thread";
    private static final String LOADER = "org/recompile/mobile/MIDletLoader";

    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static byte[] probeClass() {
        ClassWriter writer = new ClassWriter(0);
        writer.visit(V1_6, ACC_PUBLIC | ACC_SUPER, PROBE, null, "java/lang/Object", null);
        MethodVisitor method = writer.visitMethod(ACC_PUBLIC | ACC_STATIC, "yield", "()V", null, null);
        method.visitCode();
        method.visitInsn(RETURN);
        method.visitMaxs(0, 0);
        method.visitEnd();
        method = writer.visitMethod(ACC_PUBLIC | ACC_STATIC, "pause", "()V", null, null);
        method.visitCode();
        method.visitMethodInsn(INVOKESTATIC, THREAD, "yield", "()V");
        method.visitMethodInsn(INVOKESTATIC, PROBE, "yield", "()V");
        method.visitInsn(RETURN);
        method.visitMaxs(0, 0);
        method.visitEnd();
        method = writer.visitMethod(ACC_PUBLIC | ACC_STATIC, "sleep", "()V", null, null);
        method.visitCode();
        method.visitInsn(LCONST_0);
        method.visitMethodInsn(INVOKESTATIC, THREAD, "sleep", "(J)V");
        method.visitInsn(RETURN);
        method.visitMaxs(2, 0);
        method.visitEnd();
        writer.visitEnd();
        return writer.toByteArray();
    }

    private static List<String> calls(byte[] code) {
        final List<String> result = new ArrayList<>();
        new ClassReader(code).accept(new ClassAdapter(new ClassWriter(0)) {
            public MethodVisitor visitMethod(int access, String name, String desc, String signature, String[] exceptions) {
                return new MethodAdapter(super.visitMethod(access, name, desc, signature, exceptions)) {
                    public void visitMethodInsn(int opcode, String owner, String name, String desc) {
                        result.add(opcode + " " + owner + "." + name + desc);
                        super.visitMethodInsn(opcode, owner, name, desc);
                    }
                };
            }
        }, 0);
        return result;
    }

    private static void testSchedulingFallback() throws Exception {
        Class<?> compat = Class.forName("org.recompile.mobile.T2TSchedulingCompat");
        Method mode = compat.getDeclaredMethod("mode", String.class, String.class, boolean.class);
        mode.setAccessible(true);
        Object[][] cases = {
            {"f", "30cb7ca02bd90a397699f3bfea2af24373f3f88b162fee27e8cba48209a14152", 4, 0},
            {"b", "4cc6e94ebf655aa1c311bc8693540110cc07f68e6d3e81a63f864e39b27605c6", 3, 0},
            {"d", "9aae63cdfde1eae6535da5d961f4d04190784421ca742b8f93f330f29ae5a626", 3, 0},
            {"e", "53f10c3ca007cc11dc9d1fd326d32a9f0423f521f245f8b3178a8b3deb9372ac", 1, 1},
            {"c", "395f3fb58b2580d5697f83d0310473adf3b01d01c675ee21562453598916e7f0", 2, 2},
            {"h", "05acd2da598413889a93fd8f58eb104b4282f53d73f481a03983d09027dc9d88", 100, 100},
            {"g", "33e3de401e826d92b8e556faedebc82bea1cdd1978ac46b57cb5e89a3d816b55", 10, 10},
            {"f", "unmatched", 0, 0}
        };
        for (Object[] c : cases) {
            check(c[2].equals(mode.invoke(null, c[0], c[1], false)), "Unexpected fallback: " + c[1]);
            check(c[3].equals(mode.invoke(null, c[0], c[1], true)), "Unexpected enabled mode: " + c[1]);
        }
    }

    public static void main(String[] args) throws Exception {
        testSchedulingFallback();
        check("off".equals(new Config().appSettings.get("yieldAsSleep")), "Default must be off");
        byte[] code = probeClass();
        File jar = Files.createTempFile("yield-probe", ".jar").toFile();
        try {
            try (JarOutputStream out = new JarOutputStream(Files.newOutputStream(jar.toPath()))) {
                out.putNextEntry(new JarEntry(PROBE + ".class"));
                out.write(code);
                out.closeEntry();
            }
            Method instrument = MIDletLoader.class.getDeclaredMethod("instrument", java.io.InputStream.class);
            instrument.setAccessible(true);
            for (boolean enabled : new boolean[] {false, true}) {
                try (MIDletLoader loader = MIDletLoader.getMIDletLoader(jar)) {
                    if (enabled) loader.setYieldAsSleep(true);
                    byte[] transformed = (byte[]) instrument.invoke(loader, new ByteArrayInputStream(code));
                    String target = enabled ? LOADER + ".yieldAsSleep()V" : THREAD + ".yield()V";
                    check(calls(transformed).equals(Arrays.asList(
                        INVOKESTATIC + " " + target,
                        INVOKESTATIC + " " + PROBE + ".yield()V",
                        INVOKESTATIC + " " + THREAD + ".sleep(J)V")), "Unexpected calls, enabled=" + enabled);

                    Class<?> probe = loader.loadClass(PROBE.replace('/', '.'));
                    check(probe.getClassLoader() == loader, "Probe must use the MIDlet loader");
                    Method pause = probe.getMethod("pause");
                    pause.invoke(null);
                    check(!Thread.currentThread().isInterrupted(), "Unexpected interrupt");
                    Thread.currentThread().interrupt();
                    try {
                        pause.invoke(null);
                        check(Thread.currentThread().isInterrupted(), "Interrupt status lost");
                    } finally {
                        Thread.interrupted();
                    }
                }
            }
        } finally {
            Files.deleteIfExists(jar.toPath());
        }
        System.out.println("YieldAsSleepTest passed");
    }
}
