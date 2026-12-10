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
