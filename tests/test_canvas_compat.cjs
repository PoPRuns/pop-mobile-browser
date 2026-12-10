const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '../vendor/freej2me-web/web');

test('MIDP invalid arcs are no-ops; valid and zero-width draw arcs are retained', async () => {
    const source = fs.readFileSync(path.join(root, 'libjs/libcanvasgraphics.js'), 'utf8');
    const natives = vm.runInNewContext(source.replace('export default {', '({') + ')', {
        document: {createElement: () => ({getContext: () => ({canvas: {}})})}
    });
    const calls = [];
    const ctx = new Proxy({}, {get: (_, key) => (...args) => { calls.push([key, ...args]); }});
    const draw = natives.Java_pl_zb3_freej2me_bridge_graphics_CanvasGraphics_drawArc;
    const fill = natives.Java_pl_zb3_freej2me_bridge_graphics_CanvasGraphics_fillArc;
    for (const [w,h] of [[-1,2],[2,-1],[-1,-1]]) {
        await draw(null,ctx,1,2,w,h,0,360);
        await fill(null,ctx,1,2,w,h,0,360);
    }
    await fill(null,ctx,1,2,0,5,0,360);
    await fill(null,ctx,1,2,5,0,0,360);
    assert.deepEqual(calls, []);
    await draw(null,ctx,1,2,0,5,0,360);
    assert.deepEqual(calls.map(x=>x[0]), ['beginPath','ellipse','stroke']);
    calls.length=0;
    await fill(null,ctx,1,2,8,6,0,360);
    assert.deepEqual(calls.map(x=>x[0]), ['beginPath','moveTo','ellipse','moveTo','fill']);
    assert.deepEqual(calls[2].slice(1,5), [5,5,4,3]);
});

test('all six pointer handlers share canvas-relative coordinates', () => {
    const src = fs.readFileSync(path.join(root,'src/main.js'),'utf8');
    const helper = src.slice(src.indexOf('function pointerCoordinates('),src.indexOf('function setListeners('));
    const display = {width:240,height:400,getBoundingClientRect:()=>({left:164,top:40,width:360,height:600})};
    const fn = vm.runInNewContext(helper+'\npointerCoordinates', {display});
    const check = (e,x,y) => assert.equal(JSON.stringify(fn(e)),JSON.stringify({x,y}));
    check({clientX:321.5,clientY:272.5,offsetX:999},105,155);
    check({changedTouches:[{clientX:321.5,clientY:272.5}]},105,155);
    check({clientX:161,clientY:37},-2,-2);
    assert.equal((src.match(/\.\.\.pointerCoordinates\(e\)/g)||[]).length,6);
    assert.equal(src.includes('display.currentCSSZoom'),false);
});

test('MIDP empty clipping regions do not become reversed Canvas rectangles', async () => {
    const source = fs.readFileSync(path.join(root, 'libjs/libcanvasgraphics.js'), 'utf8');
    const natives = vm.runInNewContext(source.replace('export default {', '({') + ')', {
        document: {createElement: () => ({getContext: () => ({canvas: {}})})}
    });
    const setState = natives.Java_pl_zb3_freej2me_bridge_graphics_CanvasGraphics_setFullState;
    const calls = [];
    const ctx = new Proxy({canvas:{width:240,height:320}}, {
        get: (obj, key) => key in obj ? obj[key] : (...args) => {calls.push([key, ...args]);}
    });
    async function check(clip, expected, translation=[3,-5]) {
        calls.length = 0;
        await setState(null,ctx,'12px sans-serif',false,0,0,0,255,...clip,...translation);
        assert.deepEqual(calls.filter(x=>['restore','save','beginPath','rect','clip','translate'].includes(x[0])), [
            ['restore'], ['save'], ...(expected ? [['beginPath'], ['rect',...expected], ['clip']] : []), ['translate',...translation]
        ]);
    }
    await check([102400,102400,-204800,-204800],[102400,102400,0,0]);
    await check([10,10,-20,15],[10,10,0,15]);
    await check([10,10,20,-15],[10,10,20,0]);
    await check([10,10,0,15],[10,10,0,15]);
    await check([10,10,20,0],[10,10,20,0]);
    await check([10,10,20,15],[10,10,20,15]);
    await check([0,0,240,320],null);
});
