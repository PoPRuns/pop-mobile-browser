const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const zlib = require('node:zlib');

const source = fs.readFileSync(path.join(__dirname, '../vendor/freej2me-web/web/libjs/libcanvasgraphics.js'), 'utf8');
const signature = Buffer.from([137,80,78,71,13,10,26,10]);
// Independent table-based CRC implementation; avoids sharing the production
// bit-by-bit implementation.
const table = Array.from({length: 256}, (_, n) => {
    for (let j = 0; j < 8; j++) n = (n >>> 1) ^ ((n & 1) ? 0xedb88320 : 0);
    return n >>> 0;
});
function crc32(bytes) {
    let c = 0xffffffff;
    for (const b of bytes) c = (c >>> 8) ^ table[(c ^ b) & 255];
    return (c ^ 0xffffffff) >>> 0;
}
function chunk(type, data) {
    const head = Buffer.alloc(8), tail = Buffer.alloc(4);
    head.writeUInt32BE(data.length); head.write(type, 4, 4, 'ascii');
    tail.writeUInt32BE(crc32(Buffer.concat([head.subarray(4), data])));
    return Buffer.concat([head, data, tail]);
}
function png(depth, entries, alphaCount = entries, extra = []) {
    const ihdr = Buffer.alloc(13);
    ihdr.writeUInt32BE(1); ihdr.writeUInt32BE(1, 4);
    ihdr[8] = depth; ihdr[9] = 3;
    const palette = Buffer.from(Array.from({length: entries * 3}, (_, i) => i & 255));
    const alpha = Buffer.from(Array.from({length: alphaCount}, (_, i) => i === 0 ? 0 : 255));
    return Buffer.concat([signature, chunk('IHDR', ihdr), chunk('PLTE', palette),
        ...(alphaCount ? [chunk('tRNS', alpha)] : []), ...extra,
        chunk('IDAT', zlib.deflateSync(Buffer.from([0, 0]))), chunk('IEND', Buffer.alloc(0))]);
}
function parse(bytes) {
    const chunks = {};
    let pos = 8;
    while (pos + 12 <= bytes.length) {
        const n = bytes.readUInt32BE(pos), type = bytes.toString('ascii', pos + 4, pos + 8);
        assert.equal(bytes.readUInt32BE(pos + 8 + n), crc32(bytes.subarray(pos + 4, pos + 8 + n)));
        chunks[type] = bytes.subarray(pos + 8, pos + 8 + n);
        pos += n + 12;
    }
    assert.equal(pos, bytes.length);
    return chunks;
}
async function decoder(input) {
    let delivered;
    const natives = vm.runInNewContext(source.replace('export default {', '({') + ')', {
        document: {createElement: () => ({getContext: () => ({canvas: {}})})},
        Blob,
        createImageBitmap: async blob => {
            delivered = Buffer.from(await blob.arrayBuffer());
            return {width: 1, height: 1};
        }
    });
    const result = [0, 0];
    await natives.Java_pl_zb3_freej2me_bridge_graphics_CanvasImage_bitmapFromBytes(null, input, result);
    assert.deepEqual(result, [1, 1]);
    return delivered;
}

test('oversized indexed PNG palettes retain all usable colors, alpha and IDAT', async () => {
    for (const depth of [1, 2, 4]) {
        const max = 1 << depth;
        const original = png(depth, 256, 256);
        const before = parse(original);
        // Test a signed view at a nonzero offset, as used by the Java bridge.
        const padded = Buffer.concat([Buffer.alloc(7), original, Buffer.alloc(9)]);
        const input = new Int8Array(padded.buffer, padded.byteOffset + 7, original.length);
        const normalized = await decoder(input);
        const after = parse(normalized);
        assert.deepEqual(after.PLTE, before.PLTE.subarray(0, max * 3));
        assert.deepEqual(after.tRNS, before.tRNS.subarray(0, max));
        assert.equal(after.tRNS[0], 0);
        assert.deepEqual(after.IDAT, before.IDAT);
        assert.deepEqual(after.IHDR, before.IHDR);
        assert.deepEqual(Buffer.from(input.buffer, input.byteOffset, input.byteLength), original);
        assert.deepEqual(await decoder(normalized), normalized);
    }
});

test('valid PNGs and unrelated malformed data pass through without alteration', async () => {
    const badCRC = Buffer.from(png(4, 256)); badCRC[50] ^= 1;
    const truncated = png(4, 256).subarray(0, -4);
    const invalidBackground = png(4, 256, 256, [chunk('bKGD', Buffer.from([20]))]);
    const invalidTransparency = png(4, 32, 33);
    for (const input of [png(4, 16), png(8, 256), png(2, 4, 0), badCRC, truncated,
        invalidBackground, invalidTransparency, Buffer.from('not a PNG')]) {
        assert.deepEqual(await decoder(input), input);
    }
});

test('short or absent transparency and palette histogram are handled', async () => {
    const histogram = Buffer.alloc(512, 3);
    const extras = [chunk('hIST', histogram), chunk('bKGD', Buffer.from([1]))];
    for (const alphaCount of [0, 2, 256]) {
        const original = png(4, 256, alphaCount, extras);
        const after = parse(await decoder(original));
        assert.equal(after.PLTE.length, 48);
        assert.deepEqual(after.hIST, histogram.subarray(0, 32));
        assert.deepEqual(after.bKGD, Buffer.from([1]));
        assert.equal(after.tRNS?.length || 0, Math.min(alphaCount, 16));
    }
});

async function strictDecoder(input) {
    const attempts = [];
    const natives = vm.runInNewContext(source.replace('export default {', '({') + ')', {
        document: {createElement: () => ({getContext: () => ({canvas: {}})})},
        Blob,
        createImageBitmap: async blob => {
            const bytes = Buffer.from(await blob.arrayBuffer());
            attempts.push(bytes);
            parse(bytes); // simulate a decoder rejecting CRC-invalid PNGs
            return {width: 1, height: 1};
        }
    });
    const dimensions = [0, 0];
    const bitmap = await natives.Java_pl_zb3_freej2me_bridge_graphics_CanvasImage_bitmapFromBytes(null, input, dimensions);
    return {attempts, bitmap, dimensions};
}
function chunkPosition(bytes, kind) {
    for (let pos = 8; pos + 12 <= bytes.length; pos += bytes.readUInt32BE(pos) + 12) {
        if (bytes.toString('ascii', pos + 4, pos + 8) === kind) return pos;
    }
    throw new Error('Missing chunk ' + kind);
}

test('recolored indexed PNG retries with only the stale palette CRC corrected', async () => {
    for (const depth of [1, 2, 4, 8]) {
        const original = png(depth, 1 << depth, 1);
        const changed = Buffer.from(original);
        const plte = chunkPosition(changed, 'PLTE');
        changed[plte + 8 + 3] ^= 0xff; // change one palette color as a MIDlet does
        const padded = Buffer.concat([Buffer.alloc(5), changed, Buffer.alloc(7)]);
        const input = new Int8Array(padded.buffer, padded.byteOffset + 5, changed.length);
        const {attempts, bitmap, dimensions} = await strictDecoder(input);
        assert.ok(bitmap);
        assert.deepEqual(dimensions, [1, 1]);
        assert.equal(attempts.length, 2);
        assert.deepEqual(attempts[0], changed);
        const crcOffset = plte + 8 + changed.readUInt32BE(plte);
        const expected = Buffer.from(changed);
        expected.writeUInt32BE(crc32(expected.subarray(plte + 4, crcOffset)), crcOffset);
        assert.deepEqual(attempts[1], expected);
        assert.deepEqual(parse(attempts[1]).IDAT, parse(original).IDAT);
        assert.deepEqual(Buffer.from(input.buffer, input.byteOffset, input.byteLength), changed);
    }
});

test('palette CRC fallback does not retry valid PNGs or unrelated corruption', async () => {
    const valid = png(8, 48, 48);
    const good = await strictDecoder(valid);
    assert.ok(good.bitmap);
    assert.equal(good.attempts.length, 1);
    const badIDAT = Buffer.from(valid);
    badIDAT[chunkPosition(badIDAT, 'IDAT') + 8] ^= 1;
    const both = Buffer.from(badIDAT);
    both[chunkPosition(both, 'PLTE') + 8] ^= 1;
    const oversized = png(4, 256);
    oversized[chunkPosition(oversized, 'PLTE') + 8] ^= 1;
    for (const input of [badIDAT, both, oversized, valid.subarray(0, -4)]) {
        const result = await strictDecoder(input);
        assert.equal(result.bitmap, null);
        assert.equal(result.attempts.length, 1);
        assert.deepEqual(result.dimensions, [0, 0]);
    }
});
