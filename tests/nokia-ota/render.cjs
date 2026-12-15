// Exercise the actual AudioWorklet MIDI processor and FluidSynth WASM in Node.
// A minimal AudioWorklet host is enough to observe rendered PCM without speakers.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const [root, ...files] = process.argv.slice(2);
assert.ok(root && files.length, 'Usage: node render.cjs <libmidi-dir> <midi-file> ...');
const processors = {};
const context = vm.createContext({console: {log(){}}, WebAssembly, Uint8Array, Float32Array,
    sampleRate: 44100, currentFrame: 0,
    AudioWorkletProcessor: class { constructor() { this.port = {postMessage(){}}; } },
    registerProcessor(name, impl) { processors[name] = impl; }
});
vm.runInContext(fs.readFileSync(path.join(root,'worklet.js'),'utf8') +
    '\nasync function setup(module) {glue=new Glue(); await glue.init(module);}',context);
(async () => {
    await context.setup(await WebAssembly.compile(fs.readFileSync(path.join(root,'libmidi.wasm'))));
    const player = new processors['midi-player']();
    try {
        for (const file of files) {
            const midi = fs.readFileSync(file);
            const result = player.setSequence(midi.buffer.slice(midi.byteOffset,midi.byteOffset+midi.byteLength));
            assert.ok(result.duration > 0, 'MIDI has no duration: ' + file);
            player.loop(0);
            player.play();
            const out = [[new Float32Array(128),new Float32Array(128)]];
            let peak=0;
            for (let i=0;i<44100*3/128;i++) {
                player.process([],out);
                context.currentFrame+=128;
                for (const channel of out[0]) for (const sample of channel) {
                    assert.ok(Number.isFinite(sample), 'Invalid PCM: ' + file);
                    peak=Math.max(peak,Math.abs(sample));
                }
            }
            assert.ok(peak > 0.0001, 'Silent PCM: ' + file);
            console.log(path.basename(file) + ': non-zero PCM, peak=' + peak.toFixed(5));
            player.stop();
        }
    } finally { player.stop(); }
})().catch(err => {console.error(err); process.exitCode=1;});
