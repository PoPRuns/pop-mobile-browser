package com.nokia.mid.sound;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import javax.sound.midi.MetaMessage;
import javax.sound.midi.MidiEvent;
import javax.sound.midi.MidiMessage;
import javax.sound.midi.MidiSystem;
import javax.sound.midi.Sequence;
import javax.sound.midi.ShortMessage;
import javax.sound.midi.Track;
import org.recompile.mobile.Mobile;
import pl.zb3.freej2me.bridge.media.MidiBridge;

/** Synthetic OTA fixtures: no game resources are distributed. */
public class NokiaOtaTest {
    private static final class Bits {
        final ByteArrayOutputStream out = new ByteArrayOutputStream();
        int accumulator, count;
        Bits put(int value, int width) {
            for (int i = width - 1; i >= 0; i--) {
                accumulator = (accumulator << 1) | ((value >>> i) & 1);
                if (++count == 8) { out.write(accumulator); accumulator = count = 0; }
            }
            return this;
        }
        Bits align() { if (count != 0) put(0, 8-count); return this; }
        Bits pattern(int id, int repeat, int instructions) {
            return put(0,3).put(id,2).put(repeat,4).put(instructions,8);
        }
        Bits note(int pitch, int duration, int modifier) {
            return put(1,3).put(pitch,4).put(duration,3).put(modifier,2);
        }
        Bits scale(int scale) { return put(2,3).put(scale,2); }
        Bits style(int style) { return put(3,3).put(style,2); }
        Bits tempo(int tempo) { return put(4,3).put(tempo,5); }
        Bits volume(int volume) { return put(5,3).put(volume,4); }
        byte[] finish() { align().put(0,8); return out.toByteArray(); }
    }
    private static Bits song(boolean basic, boolean unicode, int patterns) {
        Bits b = new Bits().put(unicode ? 3 : 2,8).put(0x25,7).align();
        if (unicode) b.put(0x22,7).align();
        b.put(0x1d,7).put(basic ? 1 : 2,3);
        if (basic) b.put(1,4).put(unicode ? 0x03a9 : 65,unicode ? 16 : 8);
        return b.put(patterns,8);
    }
    private static byte[] oneNote(int pitch) {
        return song(false,false,1).pattern(0,0,1).note(pitch,2,0).finish();
    }
    private static Sequence midi(byte[] ota) throws Exception {
        return MidiSystem.getSequence(new ByteArrayInputStream(NokiaOtaDecoder.toMidi(ota)));
    }
    private static void equal(Object expected, Object actual) {
        if (!expected.equals(actual)) throw new AssertionError("Expected " + expected + ", got " + actual);
    }
    private static void ok(boolean value, String message) { if (!value) throw new AssertionError(message); }
    private static List<String> notes(Sequence sequence) {
        List<String> notes = new ArrayList<>();
        for (Track track: sequence.getTracks()) for (int i=0; i<track.size(); i++) {
            MidiEvent e=track.get(i); MidiMessage msg=e.getMessage();
            if (!(msg instanceof ShortMessage)) continue;
            ShortMessage m=(ShortMessage)msg;
            if (m.getCommand()==0x90 || m.getCommand()==0x80) {
                notes.add(e.getTick()+":"+m.getCommand()+":"+m.getData1());
            }
        }
        return notes;
    }
    private static void malformed(byte[] ota) throws Exception {
        try { NokiaOtaDecoder.toMidi(ota); throw new AssertionError("Accepted malformed OTA"); }
        catch (IOException expected) { }
    }
    private static void decoder() throws Exception {
        Sequence def=midi(oneNote(1));
        equal(96,def.getResolution()); equal(96L,def.getTickLength());
        equal(Arrays.asList("0:144:72","91:128:72"),notes(def));
        equal(952380L,def.getMicrosecondLength());
        byte[] fixture=song(true,true,4)
                .pattern(0,1,7).tempo(14).scale(0).style(2).volume(15)
                .note(10,2,1).note(0,5,2).note(1,5,3)
                .pattern(1,0,2).style(1).note(12,4,0)
                .pattern(0,0,0)
                .pattern(2,0,2).volume(0).note(2,2,0).finish();
        Sequence s=midi(fixture);
        equal(Arrays.asList("0:144:69","72:128:69","165:144:60","169:128:60",
                "173:144:69","245:128:69","338:144:60","342:128:60",
                "346:144:71","370:128:71","370:144:69","442:128:69",
                "535:144:60","539:128:60"),notes(s));
        equal(639L,s.getTickLength());
        // Infinite pattern repetition is bounded to one pass in SMF output.
        equal(96L,midi(song(false,false,1).pattern(0,15,1).note(1,2,0).finish()).getTickLength());
        malformed(new byte[0]); malformed(new byte[]{2,0,0});
        malformed(song(false,false,1).pattern(1,0,0).finish());
        malformed(song(false,false,1).pattern(0,0,1).put(7,3).finish());
        malformed(song(false,false,1).pattern(0,0,1).note(1,7,0).finish());
        byte[] simple=oneNote(1);
        // All truncations through the final instruction are rejected; terminal zero is optional.
        for (int i=0;i<simple.length-1;i++) malformed(Arrays.copyOf(simple,i));
        byte[] invalid=Arrays.copyOf(simple,simple.length+1); invalid[invalid.length-1]=1; malformed(invalid);
        // Repeated decoding has no retained state from the previous Unicode/volume/scale settings.
        equal(notes(def),notes(midi(oneNote(1))));
        Track t=def.getTracks()[0]; boolean program=false, tempo=false;
        for(int i=0;i<t.size();i++) {
            MidiMessage msg=t.get(i).getMessage();
            if(msg instanceof ShortMessage) { ShortMessage m=(ShortMessage)msg;
                if(m.getCommand()==0xc0) {equal(80,m.getData1()); program=true;}
                if(m.getCommand()==0xb0 && (m.getData1()==0 || m.getData1()==32)) equal(0,m.getData2());
            }
            if(msg instanceof MetaMessage && ((MetaMessage)msg).getType()==0x51) tempo=true;
        }
        ok(program && tempo,"Missing program or default tempo");
    }
    private static void playback() throws Exception {
        Mobile.sound=true;
        byte[] first=oneNote(1), second=oneNote(10);
        Sound a=new Sound(first,Sound.FORMAT_TONE), b=new Sound(second,Sound.FORMAT_TONE);
        equal(0,MidiBridge.loads); equal(Sound.SOUND_STOPPED,a.getState());
        a.resume(); equal(0,MidiBridge.plays); // never played
        a.play(1); equal(Sound.SOUND_PLAYING,a.getState()); equal(1,MidiBridge.plays);
        ok(Arrays.equals(NokiaOtaDecoder.toMidi(first),MidiBridge.sequence),"Wrong first sound");
        a.stop(); equal(Sound.SOUND_STOPPED,a.getState());
        a.resume(); equal(2,MidiBridge.plays); equal(Sound.SOUND_PLAYING,a.getState());
        // Playing another Nokia tone preempts the first and replaces the shared MIDI data.
        b.play(1); equal(Sound.SOUND_STOPPED,a.getState()); equal(Sound.SOUND_PLAYING,b.getState());
        ok(Arrays.equals(NokiaOtaDecoder.toMidi(second),MidiBridge.sequence),"Wrong second sound");
        double volume=MidiBridge.volume; a.setGain(0); equal(volume,MidiBridge.volume);
        int stops=MidiBridge.stops; a.stop(); equal(stops,MidiBridge.stops);
        a.play(1); equal(Sound.SOUND_STOPPED,b.getState()); equal(0.0,MidiBridge.volume);
        ok(Arrays.equals(NokiaOtaDecoder.toMidi(first),MidiBridge.sequence),"A/B/A reused stale MIDI");
        a.setGain(255); equal(1.0,MidiBridge.volume);
        int plays=MidiBridge.plays; a.play(2); equal(plays+1,MidiBridge.plays);
        MidiBridge.end(); equal(plays+2,MidiBridge.plays); equal(Sound.SOUND_PLAYING,a.getState());
        MidiBridge.end(); equal(Sound.SOUND_STOPPED,a.getState());
        a.play(0); equal(-1,MidiBridge.loop); a.stop(); a.play(1); equal(0,MidiBridge.loop);
        a.init(second,Sound.FORMAT_TONE); equal(Sound.SOUND_STOPPED,a.getState());
        a.play(1); ok(Arrays.equals(NokiaOtaDecoder.toMidi(second),MidiBridge.sequence),"Reinit retained old MIDI");
        a.release(); equal(Sound.SOUND_UNINITIALIZED,a.getState()); b.release();
        plays=MidiBridge.plays;
        Sound corrupt=new Sound(new byte[]{2},Sound.FORMAT_TONE); corrupt.play(1); corrupt.release();
        equal(plays,MidiBridge.plays);
        Mobile.sound=false;
        Sound muted=new Sound(first,Sound.FORMAT_TONE); muted.play(1); muted.release();
        Sound wav=new Sound(new byte[0],Sound.FORMAT_WAV); wav.play(1); wav.release();
        equal(plays,MidiBridge.plays); Mobile.sound=true;
    }
    public static void main(String[] args) throws Exception {
        decoder(); playback();
        if(args.length==1) Files.write(Paths.get(args[0]),NokiaOtaDecoder.toMidi(oneNote(1)));
        System.out.println("Nokia OTA decoder and Sound lifecycle tests passed");
    }
}
