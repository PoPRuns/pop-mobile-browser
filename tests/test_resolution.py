"""Screen-size integration checks for the no-rebuild emulator bridge."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server

UPSTREAM_FIXTURE = '''const sp = new URLSearchParams(location.search);
const keyRepeatManager = new KeyRepeatManager();
function setListeners() {
    function handleKeyEvent(e) {
        const isDown = e.type === 'keydown';
        if (codeMap[e.code]) {
            keyRepeatManager.post(isDown, e.code, {
                symbol: e.key.length == 1 ? e.key.charCodeAt(0) : '\x00',
                ctrlKey: e.ctrlKey,
                shiftKey: e.shiftKey
            })
        }
        e.preventDefault();
    }
}
const natives = {
            ...canvasGraphicsNatives,
            async Java_pl_zb3_freej2me_bridge_shell_Shell_restart(lib) {
                location.reload();
            },
};
async function init() {
    const lib = await cheerpjRunLibrary("/app/freej2me-web.jar");
    const FreeJ2ME = await lib.org.recompile.freej2me.FreeJ2ME;
    let args;
    if (!sp.has('app')) {
        args = ['jar', cheerpjWebRoot+"/jar/" + (sp.get('jar') || "game.jar")];
    }
    FreeJ2ME.main(args).catch(e => {
        e.printStackTrace();
    });
}
'''


class ResolutionTests(unittest.TestCase):
    def test_injection_before_java_launch(self):
        patched = server.inject_resolution_hook(UPSTREAM_FIXTURE)
        self.assertIn('await config.saveConfig()', patched)
        self.assertIn('await LauncherUtil.ensureAppId(', patched)
        self.assertLess(patched.index('await config.saveConfig()'), patched.index('FreeJ2ME.main(args)'))
        self.assertEqual(patched.count('PoP Mobile: apply the catalogue-selected'), 1)
        self.assertIn("next.searchParams.set('popNativeRestart', '1')", patched)
        self.assertNotIn('await popRememberResolution()', patched)
        self.assertLess(patched.index('await popGameJarPath(sp, cheerpjWebRoot)'), patched.index('await new File(args[1])'))
        self.assertLess(patched.index('await new File(args[1])'), patched.index('FreeJ2ME.main(args)'))
        self.assertEqual(UPSTREAM_FIXTURE.count('pop-mobile:'), 0)

    def test_reject_unknown_upstream_source(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported freej2me-web'):
            server.inject_resolution_hook('const FreeJ2ME = await lib.org.recompile.freej2me.FreeJ2ME;')

    def test_http_emulator_launcher_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            emulator = Path(tmp)
            (emulator / 'src').mkdir()
            script = emulator / 'src' / 'main.js'
            script.write_text(UPSTREAM_FIXTURE)
            with mock.patch.object(server, 'EMULATOR_ROOT', emulator):
                web = server.ThreadingHTTPServer(('127.0.0.1', 0), server.AppHandler)
                base = f'http://127.0.0.1:{web.server_port}'
                thread = threading.Thread(target=web.serve_forever, daemon=True)
                thread.start()
                try:
                    with urllib.request.urlopen(base + '/emulator/src/main.js') as r:
                        output = r.read().decode()
                        self.assertEqual(r.status, 200)
                        self.assertIn('no-store', r.headers.get('Cache-Control'))
                        self.assertIn('text/javascript', r.headers.get('Content-Type'))
                        self.assertIn('await config.saveConfig()', output)
                        self.assertIn('const popCode = popMapNumpadKey(e)', output)
                    # No changes are written back into the upstream checkout.
                    self.assertEqual(script.read_text(), UPSTREAM_FIXTURE)
                    with urllib.request.urlopen(urllib.request.Request(
                        base + '/emulator/src/main.js', method='HEAD')) as r:
                        self.assertEqual(r.status, 200)
                        self.assertEqual(r.read(), b'')
                    script.write_text('invalid source')
                    with self.assertRaises(urllib.error.HTTPError) as err:
                        urllib.request.urlopen(base + '/emulator/src/main.js')
                    self.assertEqual(err.exception.code, 502)
                finally:
                    web.shutdown()
                    web.server_close()
                    thread.join(timeout=3)

    @unittest.skipUnless(shutil.which('node'), 'Node.js optional: browser logic checked when available')
    def test_browser_selection_and_emulator_bridge_mocks(self):
        # Test the real browser function, not a hand-reimplemented Python algorithm.
        app = (ROOT / 'assets' / 'app.js').read_text()
        match = re.search(r'  const SCREEN_PRESETS = Object.freeze\([\s\S]*?(?=  const jarLibrary)', app)
        self.assertIsNotNone(match)
        code = match.group(0)
        runner = r'''
            const assert = require('node:assert/strict');
            const resolutions = JSON.parse(process.argv[1]);
            const catalogue = resolutions.map(s => [s, chooseEmulatorResolution(s)]);
            const expected = {
                '96x65':'96x65','90x96':'96x96','101x80':'104x80','101x64':'104x80','101x96':'128x128',
                '128x128':'128x128','128x140':'128x160',
                '128x151':'128x160','128x160':'128x160',
                '128x189':'176x208','176x208':'176x208','176x220':'176x220'
            };
            for (const [catalogued, chosen] of catalogue) {
                const actual = `${chosen.width}x${chosen.height}`;
                assert.equal(actual, expected[catalogued]);
                assert.ok(chosen.width >= Number(catalogued.split('x')[0]));
                assert.ok(chosen.height >= Number(catalogued.split('x')[1]));
            }
            assert.equal(chooseEmulatorResolution('bad'), null);
            assert.equal(chooseEmulatorResolution('0x0'), null);
            assert.equal(chooseEmulatorResolution('2048x8192'), null);
            console.log(JSON.stringify(catalogue));
        '''
        catalogue = json.loads((ROOT / 'data' / 'catalogue.json').read_text())
        res = sorted({build['resolution'] for build in catalogue['builds'] if build['collection'] == 'Harem Adventures' and build['resolution']})
        result = subprocess.run(['node', '-e', code + runner, json.dumps(res)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js required for launcher mock')
    def test_rotation_modes_launch_dimensions(self):
        app = (ROOT / 'assets/app.js').read_text()
        screen_code = re.search(r'  const SCREEN_PRESETS = Object.freeze\([\s\S]*?(?=  const jarLibrary)', app).group(0)
        launch_code = re.search(r'  function restartPlayer\(\) \{[\s\S]*?(?=  async function load\()', app).group(0)
        script = r"""
            const assert = require('node:assert/strict');
            const saved = new Map();
            const localStorage = {getItem: key => saved.get(key) ?? null};
            const sha = 'a'.repeat(64);
            let frame;
            const document = {baseURI: 'https://example.test/', createElement: () => ({setAttribute(){}})};
            const $ = () => ({replaceChildren: child => {frame = child;}});
            const numpadMode = 'phone';
            const state = {selectedPlay: sha, readyPlaySha: sha, readyPlaySource: 'local', buildMap: new Map()};
        """ + screen_code + launch_code + r"""
            function launch(resolution, flags, expected) {
                state.buildMap.set(sha, {sha256:sha, size:123, resolution, ...flags});
                restartPlayer();
                const params = new URL(frame.src).searchParams;
                assert.deepEqual(['rotate', 'screenWidth', 'screenHeight'].map(k => params.get(k)), expected);
            }
            launch('240x320', {}, ['off','240','320']);
            launch('240x320', {rotate:true}, ['on','240','320']);
            launch('240x320', {rotate:true,swapResolution:true}, ['on','320','240']);
            launch('400x240', {}, ['off','400','240']);
            launch('480x320', {rotate:true,swapResolution:true}, ['on','320','480']);
            launch('400x240', {rotate:true,swapResolution:true}, ['on','240','400']);
            launch('240x400', {rotate:true}, ['on','240','400']);
            launch('320x240', {swapResolution:true}, ['off','320','240']);
            launch('128x128', {rotate:true,swapResolution:true}, ['on','128','128']);
            launch('140x101', {rotate:true,swapResolution:true}, ['on','128','160']);
            launch('unknown', {rotate:true,swapResolution:true}, ['on',null,null]);
            const size = chooseEmulatorResolution('400x240', true);
            assert.equal(size.original, '400x240');
            assert.equal(size.exact, true);
            saved.set('pop-mobile-resolution-v1:' + sha, JSON.stringify({width:176,height:220}));
            launch('400x240', {rotate:true,swapResolution:true}, ['on','176','220']);
            launch('400x240', {rotate:true,swapResolution:true}, ['on','176','220']);
        """
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js optional: browser logic checked when available')
    def test_hook_runs_with_mocked_cheerpj_java_bridge(self):
        # The hook is executed in Node against a small fake CheerpJ object graph;
        # real CheerpJ/game execution still requires the user's Firefox runtime.
        script = r'''
            const assert = require('node:assert/strict');
            let writes = [];
            let parentMessages = [];
            const window = {parent: {postMessage: (message) => parentMessages.push(message)}};
            const location = {origin:'http://127.0.0.1:8000'};
            const cheerpjWebRoot = '/app/emulator';
            class File {constructor(path) {this.path = path;} async getName(){return 'test.jar';}}
            class Config {
              constructor() {this.appSettings = {put: async (key,val) => writes.push([key,val])};}
              async init(path) {writes.push(['init',path]);}
              async saveConfig() {writes.push(['save',true]);}
            }
            const lib = {
              java:{io:{File:Promise.resolve(File)}},
              org:{recompile:{mobile:{MIDletLoader:Promise.resolve({getMIDletLoader:async(file)=>{assert.equal(file.path, '/str/test.jar'); return {getAppId:async()=> 'Prince'};}})},
                 freej2me:{Config:Promise.resolve(Config)}}},
              pl:{zb3:{freej2me:{launcher:{LauncherUtil:Promise.resolve({ensureAppId:async()=>{}})}}}}
            };
            async function run() {
              const sp = new URLSearchParams('?jar=test.jar&screenWidth=128&screenHeight=160');
              const args = ['jar', '/str/test.jar'];
        '''
        script += server.EMULATOR_RESOLUTION_HOOK
        script += r'''
            }
            run().then(() => {
                assert.deepEqual(writes, [['init','./Prince'],['width','128'],['height','160'],['save',true]]);
                assert.equal(parentMessages.length,1);
                assert.equal(parentMessages[0].ok,true);
                console.log('hook completed');
            }).catch(e=>{console.error(e);process.exitCode=1});
        '''
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('hook completed', result.stdout)

    @unittest.skipUnless(shutil.which('node'), 'Node.js optional: browser logic checked when available')
    def test_cached_jar_launch_without_service_worker(self):
        # Run the actual injected cache helper and launch branch using real
        # Web Crypto/Request/Response, with an in-memory Cache Storage mock.
        # No HTTP request may be made even if the cache entry is missing.
        script = r'''
            const assert = require('node:assert/strict');
            const crypto = require('node:crypto').webcrypto;
            const normal = Buffer.from([80,75,3,4,5,6,7,8]);
            const prefix = Buffer.from('Content-Type: application/x-zip-compressed\r\n\r\n');
            const bytes = new Uint8Array(process.argv[1] === 'mime' ? Buffer.concat([prefix,normal]) : normal);
            const sha = require('node:crypto').createHash('sha256').update(bytes).digest('hex');
            const filename = sha + '.jar';
            const path = '/str/' + filename;
            const location = {href:'https://example.com/pop-mobile-browser/emulator/run.html?x=1',
                origin:'https://example.com'};
            const cheerpjWebRoot = '/app/pop-mobile-browser/emulator';
            let entry = 'valid', mounted = new Map(), launches = [], messages = [];
            const window = {parent:{postMessage(message, origin){
                assert.equal(origin, location.origin); messages.push(message);
            }}};
            const loading = {textContent:''};
            const document = {getElementById(id){assert.equal(id,'loading');return loading;}};
            const fetch = ()=>{throw new Error('Unexpected HTTP request');};
            const caches = {async open(name){
                assert.equal(name,'pop-mobile-verified-jars-v1');
                return {async match(request){
                    assert.equal(request.url, `https://example.com/pop-mobile-browser/emulator/jar/${filename}`);
                    if(entry === 'missing') return undefined;
                    const payload = bytes.slice();
                    if(entry === 'corrupt') payload[payload.length-1] ^= 1;
                    return new Response(payload,{headers:{
                        'X-PoP-Verified-SHA256':sha,'X-PoP-JAR-Size':String(bytes.length)
                    }});
                }};
            }};
            function cheerpOSAddStringFile(name, data){mounted.set(name, data.slice());}
        ''' + server.EMULATOR_CACHED_JAR_HELPER + r'''
            async function launch(sp){
                let args;
        ''' + server.EMULATOR_JAR_ARGS_REPLACEMENT + r'''
                launches.push(args);
            }
            async function run(){
                const params = new URLSearchParams({jar:filename,jarSource:'cache',jarSize:bytes.length});
                await launch(params);
                assert.deepEqual(launches.at(-1), ['jar',path]);
                assert.deepEqual(mounted.get(path),bytes);
                // A native reload clears /str/, then must remount the same data.
                mounted.clear(); await launch(params);
                assert.deepEqual(mounted.get(path),bytes);
                assert.equal(launches.length,2);
                // Never fall back to the missing /app/ HTTP path for cache mode.
                entry='missing'; mounted.clear(); await launch(params);
                assert.equal(launches.length,2); assert.equal(mounted.size,0);
                assert.equal(messages.at(-1).type,'pop-mobile:jar-error');
                entry='corrupt'; await launch(params);
                assert.equal(launches.length,2); assert.match(messages.at(-1).error,/SHA-256 mismatch/);
                const local = new URLSearchParams({jar:filename,jarSource:'local'});
                await launch(local);
                assert.deepEqual(launches.at(-1),['jar',cheerpjWebRoot+'/jar/'+filename]);
            }
            run().catch(e=>{console.error(e);process.exitCode=1;});
        '''
        for variant in ('normal', 'mime'):
            with self.subTest(variant=variant):
                result = subprocess.run(['node', '-e', script, variant], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js optional: browser logic checked when available')
    def test_resolution_override_survives_native_and_site_restart(self):
        # Model the real Java Config API: distinct instances read the same saved
        # file. Two different JARs deliberately share the same MIDlet app ID.
        script = r'''
            const assert = require('node:assert/strict');
            const values = new Map();
            let blocked = false;
            const localStorage = {
                getItem(key) {if (blocked) throw Error('blocked'); return values.get(key) ?? null;},
                setItem(key,val) {if (blocked) throw Error('blocked'); values.set(key,val);}
            };
            const A = 'a'.repeat(64), B = 'b'.repeat(64), C = 'c'.repeat(64);
            const key = sha => 'pop-mobile-resolution-v1:' + sha;
            let location, sp, reloads = 0, reports = [];
            const history = {replaceState(_state,_title,url){location.href = url;}};
            const window = {parent:{postMessage(msg){reports.push(msg);}}};
            const cheerpjWebRoot = '/app/emulator';
            let disk = {width:240,height:320};
            let inNative = false;
            class File {constructor(path){this.path=path;} async getName(){return this.path.split('/').pop();}}
            class Config {
                async init(path){assert.equal(inNative,false,'Java bridge reentry during native restart'); assert.equal(path,'./Prince'); this.current={...disk};
                    this.appSettings={put:async(k,v)=>{this.current[k]=Number(v);}};}
                async saveConfig(){disk={...this.current};}
                async getWidth(){return this.current.width;}
                async getHeight(){return this.current.height;}
            }
            const lib = {
                java:{io:{File:Promise.resolve(File)}},
                org:{recompile:{mobile:{MIDletLoader:Promise.resolve({getMIDletLoader:async()=>({getAppId:async()=> 'Prince'})})},
                   freej2me:{Config:Promise.resolve(Config)}}},
                pl:{zb3:{freej2me:{launcher:{LauncherUtil:Promise.resolve({ensureAppId:async()=>{}})}}}}
            };
            async function launch(sha, width, height, url) {
                location = {origin:'https://example.com', href: url || `https://example.com/emulator/run.html?jar=${sha}.jar` +
                    (width ? `&screenWidth=${width}&screenHeight=${height}` : ''), reload(){reloads++;}};
                sp = new URL(location.href).searchParams;
                const args = ['jar', '/str/' + sp.get('jar')];
        ''' + server.EMULATOR_RESOLUTION_HOOK + r'''
            }
            const natives = {
        ''' + server.EMULATOR_RESTART_REPLACEMENT + r'''
            };
            const restart = async () => {
                inNative=true;
                try {await natives.Java_pl_zb3_freej2me_bridge_shell_Shell_restart(
                    new Proxy({}, {get(){throw Error('Do not call Java during native restart');}}));}
                finally {inNative=false;}
                assert.equal(new URL(location.href).searchParams.get('popNativeRestart'),'1');
            };
            async function select(width,height){const config = new Config(); await config.init('./Prince');
                await config.appSettings.put('width',String(width)); await config.appSettings.put('height',String(height));
                await config.saveConfig();}
            async function run(){
                await launch(A,128,128);
                assert.deepEqual(disk,{width:128,height:128});
                assert.equal(values.has(key(A)),false);
                await restart(); // ordinary restart must not turn defaults into an override
                await launch(A,128,128,location.href);
                assert.equal(values.has(key(A)),false);
                await select(208,208); await restart();
                assert.equal(values.has(key(A)),false); // native does not read Java
                // Adopt saved settings on the fresh boot, before any config writes.
                await launch(A,128,128,location.href);
                assert.deepEqual(JSON.parse(values.get(key(A))),{width:208,height:208});
                assert.equal(new URL(location.href).searchParams.has('popNativeRestart'),false);
                assert.deepEqual(disk,{width:208,height:208});
                assert.equal(reports.at(-1).width,208);
                // Fresh JAR, same app ID: own catalogue default, never A's override.
                await launch(B,176,220);
                assert.deepEqual(disk,{width:176,height:220});
                await select(240,320); await restart();
                await launch(B,176,220,location.href);
                await launch(A,128,128); // website Restart / reopen / new document
                assert.deepEqual(disk,{width:208,height:208});
                await launch(B,176,220);
                assert.deepEqual(disk,{width:240,height:320});
                // An unknown catalogue resolution can also gain an override.
                await launch(C); await select(96,96); await restart();
                await launch(C,0,0,location.href);
                await launch(C); assert.deepEqual(disk,{width:96,height:96});
                // Corruption and disabled storage do not prevent launch or restart.
                values.set(key(A),'bad JSON'); await launch(A,128,128);
                assert.deepEqual(disk,{width:128,height:128});
                values.set(key(A),JSON.stringify({width:0,height:99999})); await launch(A,128,128);
                assert.deepEqual(disk,{width:128,height:128});
                blocked=true; await launch(A,128,128); await select(208,208); await restart();
                await launch(A,128,128,location.href);
                assert.equal(new URL(location.href).searchParams.get('screenWidth'),'208');
                assert.equal(new URL(location.href).searchParams.has('popNativeRestart'),false);
                await launch(A,128,128,location.href);
                assert.deepEqual(disk,{width:208,height:208});
                assert.equal(reloads,5);
            }
            run().catch(e=>{console.error(e);process.exitCode=1;});
        '''
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
