package org.recompile.mobile;

import java.io.*;
import java.nio.charset.Charset;
import org.objectweb.asm.*;

public class Koi8TextTest implements Opcodes {
    public static void main(String[] args) throws Exception {
        byte[] all = new byte[256];
        for (int i = 0; i < all.length; i++) all[i] = (byte)i;
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        DataOutputStream out = new DataOutputStream(buf);
        out.writeShort(all.length);
        out.write(all);
        String decoded = Koi8TextCompat.readKoi8(new DataInputStream(new ByteArrayInputStream(buf.toByteArray())));
        if (!decoded.equals(new String(all, Charset.forName("KOI8-R")))) throw new AssertionError("KOI8-R mapping");
        buf.reset(); out.writeUTF("ordinary UTF: \u0410\u00e9\000");
        String unchanged = Koi8TextCompat.readText(new DataInputStream(new ByteArrayInputStream(buf.toByteArray())), new byte[] {1});
        if (!unchanged.equals("ordinary UTF: \u0410\u00e9\000")) throw new AssertionError("Unrelated table changed");
        try {
            Koi8TextCompat.readKoi8(new DataInputStream(new ByteArrayInputStream(new byte[] {0, 2, 1})));
            throw new AssertionError("Truncated input accepted");
        } catch (EOFException expected) { }
        ClassWriter writer = new ClassWriter(0);
        writer.visit(V1_4, ACC_PUBLIC, "c", null, "java/lang/Object", null);
        writer.visitEnd();
        ClassReader reader = new ClassReader(writer.toByteArray());
        if (TextEncodingCompat.remap(reader) != reader) throw new AssertionError("Unrelated class changed");
    }
}
