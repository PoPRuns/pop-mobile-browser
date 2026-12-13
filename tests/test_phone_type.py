"""Workbook phone hints and per-build phone selection through the shared hook."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server
from tools import import_pop_workbook as importer


class PhoneTypeTests(unittest.TestCase):
    def test_device_classifier(self):
        cases = {
            'Nokia Series 60': 'Nokia',
            'Nokia C3-00 and Nokia E71': 'Nokia',
            'SIEMENS handset (model unverified)': 'Siemens',
            'Motorola RAZR V3': 'Motorola',
            'Sony Ericsson T610': 'SonyEricsson',
            'SonyEricsson K800i': 'SonyEricsson',
            'Sony-Ericsson W810i': 'SonyEricsson',
            'Samsung SGH-F480': None,
            'LG KU990': 'LG',
            'lg KG800': 'LG',
            'LG KU800, KU970, KF510': 'LG',
            'LG KG800 and Samsung SGH-F480': None,
            'LG KG800 and Nokia 6300': None,
            'LG KG800 and LG KU990': 'LG',
            'notlg': None,
            'LG U880, SonyEricsson K700, K750i': None,
            'Samsung SGH-F480 and Nokia C2-03': None,
            'SonyEricsson SATIO, U5i Vivaz, Nokia 5800 Xpress Music': None,
            'Nokia and Alcatel': None,
            'Nokia and Motorola': None,
            'Nokia and Sony': None,
            'notnokia': None,
            '-': None,
            '': None,
            None: None,
        }
        for device, expected in cases.items():
            with self.subTest(device=device):
                self.assertEqual(importer.classify_device(device), expected)

    def test_explicit_phone_profile_note(self):
        self.assertEqual(importer.classify_phone_override(['Queue repaint calls; phone TYPE: siemens']), 'Siemens')
        self.assertEqual(importer.classify_phone_override(['Phone type: Nokia', 'Phone type: nokia']), 'Nokia')
        self.assertEqual(importer.classify_phone_override(['Phone type: lg']), 'LG')
        self.assertIsNone(importer.classify_phone_override(['Try phone type: Siemens']))
        with self.assertRaisesRegex(ValueError, 'conflicting phone types'):
            importer.classify_phone_override(['Phone type: Nokia', 'Phone type: Siemens'])
        with self.assertRaisesRegex(ValueError, 'unsupported phone type'):
            importer.classify_phone_override(['Phone type: unknown'])

    def test_lg_catalogue_defaults(self):
        builds = json.loads((ROOT / 'data/catalogue.json').read_text())['builds']
        lg_builds = [b for b in builds if importer.classify_device(b['device']) == 'LG']
        for b in lg_builds:
            with self.subTest(crc32=b['crc32']):
                override = importer.classify_phone_override([b[k] for k in ('notesGeneral', 'notesGameplay', 'notesGameplay2')])
                self.assertEqual(b['phoneType'], override or 'LG')

    @unittest.skipUnless(shutil.which('node'), 'Node.js required for bridge mock')
    def test_launcher_and_per_build_overrides(self):
        app = (ROOT / 'assets/app.js').read_text()
        code = re.search(r"    if \(Object.prototype.hasOwnProperty.call\(build, 'phoneType'\)\) \{[\s\S]*?\n    }", app).group(0)
        queued_code = re.search(r"    params.set\('queuedPaint'.*?;", app).group(0)
        yield_code = re.search(r"    params.set\('yieldAsSleep'.*?;", app).group(0)
        rotate_code = re.search(r"    params.set\('rotate'.*?;", app).group(0)
        fps_code = re.search(r"    if \(\[15, 30, 60\].*?\n    else params.set\('fpsLimit'.*?;", app).group(0)
        script = r'''
            const assert = require('node:assert/strict');
            function paramsFor(build) {
                const params = new URLSearchParams();
        ''' + code + queued_code + yield_code + rotate_code + fps_code + r'''
                return params;
            }
            assert.equal(paramsFor({phoneType:'Siemens'}).get('phoneType'), 'Siemens');
            assert.equal(paramsFor({phoneType:'LG'}).get('phoneType'), 'LG');
            assert.equal(paramsFor({phoneType:null}).get('phoneType'), 'Nokia');
            assert.equal(paramsFor({phoneType:'invalid'}).get('phoneType'), 'Nokia');
            assert.equal(paramsFor({}).has('phoneType'), false);

            assert.equal(paramsFor({queuedPaint:true}).get('queuedPaint'), 'on');
            assert.equal(paramsFor({queuedPaint:false}).get('queuedPaint'), 'off');
            assert.equal(paramsFor({}).get('queuedPaint'), 'off');
            assert.equal(paramsFor({queuedPaint:'true'}).get('queuedPaint'), 'off');
            assert.equal(paramsFor({yieldAsSleep:true}).get('yieldAsSleep'), 'on');
            assert.equal(paramsFor({yieldAsSleep:false}).get('yieldAsSleep'), 'off');
            assert.equal(paramsFor({}).get('yieldAsSleep'), 'off');
            assert.equal(paramsFor({yieldAsSleep:'true'}).get('yieldAsSleep'), 'off');
            assert.equal(paramsFor({rotate:true}).get('rotate'), 'on');
            assert.equal(paramsFor({rotate:false}).get('rotate'), 'off');
            assert.equal(paramsFor({}).get('rotate'), 'off');
            assert.equal(paramsFor({rotate:'on'}).get('rotate'), 'off');
            assert.equal(paramsFor({fpsLimit:60}).get('fpsLimit'), '60');
            assert.equal(paramsFor({fpsLimit:30}).get('fpsLimit'), '30');
            assert.equal(paramsFor({fpsLimit:15}).get('fpsLimit'), '15');
            assert.equal(paramsFor({fpsLimit:null}).get('fpsLimit'), '0');
            assert.equal(paramsFor({}).get('fpsLimit'), '0');
            assert.equal(paramsFor({fpsLimit:99}).get('fpsLimit'), '0');
            const A = 'a'.repeat(64), B = 'b'.repeat(64), C = 'c'.repeat(64);
            const phoneKey = sha => 'pop-mobile-phone-v1:' + sha;
            const queuedKey = sha => 'pop-mobile-queued-paint-v1:' + sha;
            const yieldKey = sha => 'pop-mobile-yield-as-sleep-v1:' + sha;
            const rotateKey = sha => 'pop-mobile-rotate-v1:' + sha;
            const sizeKey = sha => 'pop-mobile-resolution-v1:' + sha;
            const values = new Map();
            let blocked = false, wrap = false, reloads = 0;
            const localStorage = {
                getItem(k){if(blocked) throw Error('blocked');return values.get(k) ?? null;},
                setItem(k,v){if(blocked) throw Error('blocked');values.set(k,v);}
            };
            const location = {href:'',origin:'http://localhost:8000',reload(){reloads++;}};
            const history = {replaceState(a,b,url){location.href=url;}};
            const window = {parent:{postMessage(){}}};
            // Deliberately use one shared config for all three JARs.
            let disk = {phone:'Motorola',width:'128',height:'128',sound:'on',queuedPaint:'on',yieldAsSleep:'off',rotate:'off',fps:'0'};
            let saves = 0;
            class File { constructor(path){this.path=path;} async getName(){return 'game.jar';} }
            class Config {
                async init(){this.data={...disk};this.appSettings={
                    put:async(k,v)=>{this.data[k]=v;},
                    get:async(k)=>wrap?{toString:async()=>this.data[k]}:this.data[k]
                };}
                async getWidth(){return Number(this.data.width);}
                async getHeight(){return Number(this.data.height);}
                async saveConfig(){disk={...this.data};saves++;}
            }
            const lib = {java:{io:{File}},org:{recompile:{mobile:{MIDletLoader:{
                getMIDletLoader:async()=>({getAppId:async()=> 'Prince'})}},freej2me:{Config}}},
                pl:{zb3:{freej2me:{launcher:{LauncherUtil:{ensureAppId:async()=>{}}}}}}};
            async function launch(sha, phone, url, width=128, height=128, queued=null, fps=null, sleep=null, rotate=null) {
                const next=new URL('http://localhost:8000/emulator/run.html');
                next.searchParams.set('jar',sha+'.jar');
                if(phone!==null)next.searchParams.set('phoneType',phone);
                if(queued!==null)next.searchParams.set('queuedPaint',queued);
                if(fps!==null)next.searchParams.set('fpsLimit',fps);
                if(sleep!==null)next.searchParams.set('yieldAsSleep',sleep);
                if(rotate!==null)next.searchParams.set('rotate',rotate);
                if(width)next.searchParams.set('screenWidth',String(width));
                if(height)next.searchParams.set('screenHeight',String(height));
                location.href=url||next.href;
                const sp=new URL(location.href).searchParams;
                const args=['jar','/str/'+sha+'.jar'];
        ''' + server.EMULATOR_RESOLUTION_HOOK + r'''
            }
            async function restart() {
                const sp = new URL(location.href).searchParams;
                const natives = {
        ''' + server.EMULATOR_RESTART_REPLACEMENT + r'''
                };
                await natives.Java_pl_zb3_freej2me_bridge_shell_Shell_restart();
            }
            async function run() {
                await launch(A,'Siemens'); assert.equal(disk.phone,'Siemens');
                assert.equal(values.has(phoneKey(A)),false);
                await restart(); await launch(A,'Siemens',location.href);
                assert.equal(values.has(phoneKey(A)),false);
                disk.phone='Standard'; disk.width='96'; disk.height='96';
                await restart(); wrap=true;
                await launch(A,'Siemens',location.href); wrap=false;
                assert.equal(values.get(phoneKey(A)),'Standard');
                assert.deepEqual(JSON.parse(values.get(sizeKey(A))),{width:96,height:96});
                assert.equal(new URL(location.href).searchParams.has('popNativeRestart'),false);
                await launch(B,'Nokia'); assert.equal(disk.phone,'Nokia');
                assert.equal(disk.width,'128');
                await launch(A,'Siemens'); assert.equal(disk.phone,'Standard');
                assert.equal(disk.width,'96');
                await launch(B,'Nokia'); assert.equal(disk.phone,'Nokia');
                values.set(phoneKey(B),'bogus'); await launch(B,'Nokia');
                assert.equal(disk.phone,'Nokia');
                await launch(C,'SonyEricsson',undefined,0,0);
                assert.equal(disk.phone,'SonyEricsson');
                assert.equal(disk.sound,'on');
                const before=saves;
                await launch(C,null,undefined,0,0); assert.equal(saves,before);
                assert.equal(disk.phone,'SonyEricsson');
                blocked=true; await launch(A,'Siemens'); assert.equal(disk.phone,'Siemens');
                disk.phone='Motorola'; await restart();
                await launch(A,'Siemens',location.href);
                assert.equal(new URL(location.href).searchParams.get('phoneType'),'Motorola');
                assert.equal(disk.phone,'Motorola');
                assert.equal(reloads,3);
                blocked=false;
                await launch(A,'Nokia',undefined,128,128,'on');
                assert.equal(disk.queuedPaint,'on');
                await launch(B,'Nokia',undefined,128,128,'off');
                assert.equal(disk.queuedPaint,'off');
                await launch(A,'Nokia',undefined,128,128,'on');
                assert.equal(disk.queuedPaint,'on');
                disk.queuedPaint='off'; await restart(); wrap=true;
                await launch(A,'Nokia',location.href); wrap=false;
                assert.equal(values.get(queuedKey(A)),'off');
                await launch(A,'Nokia',undefined,128,128,'on');
                assert.equal(disk.queuedPaint,'off');
                assert.equal(values.has(queuedKey(B)),false);
                await launch(B,'Nokia',undefined,128,128,'off');
                disk.queuedPaint='on'; await restart(); blocked=true;
                await launch(B,'Nokia',location.href);
                assert.equal(disk.queuedPaint,'on');
                assert.equal(new URL(location.href).searchParams.get('queuedPaint'),'on');
                blocked=false;
                await launch(C,'Nokia',undefined,128,128,'invalid');
                assert.equal(disk.queuedPaint,'on');
                await launch(A,'Nokia',undefined,128,128,'on','60');
                assert.equal(disk.fps,'60');
                await launch(B,'Nokia',undefined,128,128,'off','15');
                assert.equal(disk.fps,'15');
                await launch(C,'Nokia',undefined,128,128,'off','30');
                assert.equal(disk.fps,'30');
                await launch(B,'Nokia',undefined,128,128,'off','0');
                assert.equal(disk.fps,'0');
                await launch(A,'Nokia',undefined,128,128,'on','60');
                assert.equal(disk.fps,'60');
                await launch(C,'Nokia',undefined,128,128,'off','bad');
                assert.equal(disk.fps,'60');
                await launch(A,'Nokia',undefined,128,128,'on','60','on');
                assert.equal(disk.yieldAsSleep,'on');
                await launch(B,'Nokia',undefined,128,128,'off','15','off');
                assert.equal(disk.yieldAsSleep,'off');
                await launch(A,'Nokia',undefined,128,128,'on','60','on');
                assert.equal(disk.yieldAsSleep,'on');
                disk.yieldAsSleep='off'; await restart(); wrap=true;
                await launch(A,'Nokia',location.href); wrap=false;
                assert.equal(values.get(yieldKey(A)),'off');
                await launch(A,'Nokia',undefined,128,128,'on','60','on');
                assert.equal(disk.yieldAsSleep,'off');
                assert.equal(values.has(yieldKey(B)),false);
                await launch(B,'Nokia',undefined,128,128,'off','15','off');
                disk.yieldAsSleep='on'; await restart(); blocked=true;
                await launch(B,'Nokia',location.href);
                assert.equal(disk.yieldAsSleep,'on');
                assert.equal(new URL(location.href).searchParams.get('yieldAsSleep'),'on');
                blocked=false;
                values.set(yieldKey(C),'invalid');
                await launch(C,'Nokia',undefined,128,128,'off','30','off');
                assert.equal(disk.yieldAsSleep,'off');
                const RA = 'e'.repeat(64), RB = 'f'.repeat(64);
                await launch(RA,'Nokia',undefined,240,400,null,null,null,'on');
                assert.equal(disk.rotate,'on');
                assert.equal(disk.width,'240'); assert.equal(disk.height,'400');
                await launch(RB,'Nokia',undefined,128,160,null,null,null,'off');
                assert.equal(disk.rotate,'off');
                await launch(RA,'Nokia',undefined,240,400,null,null,null,'on');
                assert.equal(disk.rotate,'on');
                disk.rotate='off'; await restart(); wrap=true;
                await launch(RA,'Nokia',location.href); wrap=false;
                assert.equal(values.get(rotateKey(RA)),'off');
                await launch(RA,'Nokia',undefined,240,400,null,null,null,'on');
                assert.equal(disk.rotate,'off');
                assert.equal(values.has(rotateKey(RB)),false);
                await launch(RB,'Nokia',undefined,128,160,null,null,null,'off');
                disk.rotate='on'; await restart(); blocked=true;
                await launch(RB,'Nokia',location.href);
                assert.equal(disk.rotate,'on');
                assert.equal(new URL(location.href).searchParams.get('rotate'),'on');
                blocked=false;
                values.set(rotateKey(RB),'invalid');
                await launch(RB,'Nokia',undefined,240,400,null,null,null,'off');
                assert.equal(disk.rotate,'off');
                const D = 'd'.repeat(64);
                await launch(D,'LG'); assert.equal(disk.phone,'LG');
                await launch(C,'Nokia'); assert.equal(disk.phone,'Nokia');
                disk.phone='LG'; await restart(); await launch(C,'Nokia',location.href);
                assert.equal(values.get(phoneKey(C)),'LG');
                assert.equal(disk.phone,'LG');
            }
            run().catch(e=>{console.error(e);process.exitCode=1;});
        '''
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
