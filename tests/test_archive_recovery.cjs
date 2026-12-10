const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const source = fs.readFileSync(path.join(__dirname,'../server.py'),'utf8');
const helper = source.split('EMULATOR_CACHED_JAR_HELPER = r"""')[1].split('\n"""')[0];
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const originalPrefix = Buffer.from('PK\x03\x04 intact test payload','binary');
const original = Buffer.concat([originalPrefix,Buffer.from('appended test payload')]);
const sha = hash(original);
function fixture(payload = original, prefixSha = hash(originalPrefix), cacheHeaders = {}) {
    const added = [];
    let fetches = 0;
    let cacheReads = 0;
    const url = `https://example.test/project/emulator/jar/${sha}.jar`;
    const ctx = vm.createContext({URL, Request, Response, Uint8Array, crypto:crypto.webcrypto,
        location:{href:'https://example.test/project/emulator/run.html'}, console:{info(){}},
        fetch:async request => {fetches++; assert.equal(request.url,url); return new Response(payload)},
        caches:{open:async name=>{assert.equal(name,'pop-mobile-verified-jars-v1'); return {match:async request=>{
            cacheReads++; assert.equal(request.url,url); return new Response(payload,{headers:{'X-PoP-Verified-SHA256':sha,'X-PoP-JAR-Size':String(original.length),...cacheHeaders}});
        }}}},
        cheerpOSAddStringFile:(filename,bytes)=>added.push([filename,Buffer.from(bytes)])});
    const api = vm.runInContext(helper+'\n({popGameJarPath,popJarRecoveries})',ctx);
    // Synthetic fixture, not a game JAR. Exercise the same recovery branch.
    api.popJarRecoveries.set(sha,{size:original.length,prefixSize:originalPrefix.length,prefixSha});
    const run = (source, size=original.length, filename=sha+'.jar') => api.popGameJarPath(new URLSearchParams({jar:filename,jarSource:source,jarSize:String(size)}),'/app/emulator');
    return {api,run,added,counts:()=>[fetches,cacheReads]};
}
for (const mode of ['local','cache']) {
    test(`recovery verifies original and prefix for ${mode}`,async()=>{
        const f=fixture();
        assert.equal(await f.run(mode),'/str/'+sha+'.jar');
        assert.deepEqual(f.added,[['/str/'+sha+'.jar',originalPrefix]]);
        assert.deepEqual(f.counts(), mode==='local'?[1,0]:[0,1]);
        const tampered=Buffer.from(original); tampered[tampered.length-1]^=1;
        const t=fixture(tampered); await assert.rejects(t.run(mode),/SHA-256 mismatch/); assert.equal(t.added.length,0);
        const p=fixture(original,'0'.repeat(64)); await assert.rejects(p.run(mode),/Recovered JAR SHA-256 mismatch/); assert.equal(p.added.length,0);
        await assert.rejects(f.run(mode,original.length-1),/identity/);
    });
}
test('ordinary JARs stay unchanged, cached metadata is checked',async()=>{
    const f=fixture(); f.api.popJarRecoveries.delete(sha);
    assert.equal(await f.run('local'),'/app/emulator/jar/'+sha+'.jar');
    assert.deepEqual(f.counts(),[0,0]);
    assert.equal(await f.run('cache'),'/str/'+sha+'.jar');
    assert.deepEqual(f.added,[['/str/'+sha+'.jar',original]]);
    const bad=fixture(original,hash(originalPrefix),{'X-PoP-Verified-SHA256':'wrong'});
    await assert.rejects(bad.run('cache'),/missing from browser storage/);
    assert.equal(bad.added.length,0);
});
