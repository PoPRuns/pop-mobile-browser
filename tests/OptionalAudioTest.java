package org.recompile.mobile;

import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

public class OptionalAudioTest implements Opcodes {
    private static MethodNode fixture(int index) {
        MethodNode m = new MethodNode(ACC_PUBLIC | ACC_STATIC, "z", "()V", null, null);
        Label start = new Label(), end = new Label(), handler = new Label();
        Label optional = new Label(), optionalEnd = new Label(), optionalHandler = new Label();
        m.visitCode();
        m.visitTryCatchBlock(start, end, handler, "java/lang/Exception");
        m.visitTryCatchBlock(optional, optionalEnd, optionalHandler, "java/lang/Exception");
        m.visitLabel(start);
        m.visitInsn(ICONST_1);
        m.visitFieldInsn(PUTSTATIC, "f", "loaded", "I");
        m.visitLabel(end);
        m.visitJumpInsn(GOTO, optional);
        m.visitLabel(handler);
        m.visitInsn(POP);
        m.visitLabel(optional);
        m.visitFieldInsn(GETSTATIC, "f", "bU", "[[B");
        m.visitInsn(index);
        m.visitInsn(AALOAD);
        m.visitInsn(POP);
        m.visitLabel(optionalEnd);
        m.visitInsn(RETURN);
        m.visitLabel(optionalHandler);
        m.visitInsn(POP);
        m.visitInsn(RETURN);
        m.visitMaxs(2, 0);
        return m;
    }

    public static void main(String[] args) throws Exception {
        MethodNode m = fixture(ICONST_M1);
        T2TSchedulingCompat.trimOptionalAudio(m);
        if (m.tryCatchBlocks.size() != 1 || m.instructions.getLast().getOpcode() != RETURN)
            throw new AssertionError("Optional tail not removed");
        for (AbstractInsnNode n : m.instructions.toArray())
            if (n.getOpcode() == AALOAD) throw new AssertionError("Invalid access remains");
        try {
            T2TSchedulingCompat.trimOptionalAudio(fixture(ICONST_0));
            throw new AssertionError("Accepted different index");
        } catch (IllegalStateException expected) { }
        ClassWriter writer = new ClassWriter(0);
        writer.visit(V1_4, ACC_PUBLIC, "f", null, "java/lang/Object", null);
        writer.visitField(ACC_PUBLIC | ACC_STATIC, "loaded", "I", null, null).visitEnd();
        writer.visitField(ACC_PUBLIC | ACC_STATIC, "bU", "[[B", null, null).visitEnd();
        m.accept(writer);
        writer.visitEnd();
        final byte[] code = writer.toByteArray();
        ClassWriter unchanged = new ClassWriter(0);
        if (T2TSchedulingCompat.wrap(unchanged, new ClassReader(code)) != unchanged)
            throw new AssertionError("Unrelated fingerprint accepted");
        Class<?> c = new ClassLoader() {
            Class<?> load() { return defineClass("f", code, 0, code.length); }
        }.load();
        c.getMethod("z").invoke(null);
        if (c.getField("loaded").getInt(null) != 1)
            throw new AssertionError("Resource loading removed");
    }
}
