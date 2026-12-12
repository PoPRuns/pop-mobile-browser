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

    public static void main(String[] args) throws Exception {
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
