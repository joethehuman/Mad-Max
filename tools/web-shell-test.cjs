/* Test the actual web/player event handlers and WASM against a deterministic DOM,
 * clock and storage fixture. This is not a WebKit/Chrome or audio timing test.
 * Usage: node tools/web-shell-test.cjs "build/Mad Max.gbc" ["build/Mad Max.noi"]
 */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const romPath = path.resolve(process.argv[2]);
const rom = fs.readFileSync(romPath);
const sym = Object.fromEntries([...fs.readFileSync(process.argv[3] || romPath.replace(/\.gbc$/i, '.noi'), 'utf8')
  .matchAll(/^DEF _(\S+) 0x(\w+)$/gm)].map(m => [m[1], parseInt(m[2],16)]));
const config = JSON.parse(fs.readFileSync(path.join(root, 'web/gbstudio.json'), 'utf8'));
const wasmBinary = fs.readFileSync(path.join(root, 'web/js/binjgb.wasm'));
const loadBinjgb = require(path.join(root, 'web/js/binjgb.js'));
const wrapper = fs.readFileSync(path.join(root, 'web/js/script.js'), 'utf8');

function events() {
  const listeners = new Map();
  const out = {
    addEventListener(type, fn) {
      if (!listeners.has(type)) listeners.set(type, new Set());
      listeners.get(type).add(fn);
    },
    removeEventListener(type, fn) {
      listeners.get(type)?.delete(fn);
    },
    fire(type, data = {}) {
      const event = {currentTarget:out, type, preventDefault() {}, ...data};
      for (const fn of Array.from(listeners.get(type) || [])) fn(event);
    },
  };
  return out;
}

function makeEl(id, video) {
  const classes = new Set();
  return Object.assign(events(), {
    id, style:{}, hidden:false, textContent:'', setAttribute() {},
    getBoundingClientRect: () => ({left:0, top:0, width:100, height:100}),
    classList: {
      add: key => classes.add(key), remove: key => classes.delete(key),
      toggle(key, on){ if (on) classes.add(key); else classes.delete(key); },
      contains: key => classes.has(key),
    },
    getContext: () => ({
      createImageData: (w,h) => ({data:new Uint8ClampedArray(w*h*4)}),
      putImageData(){ video.frames++; }, drawImage(){},
    }),
  });
}

async function boot(values = {}, initialStorage = {}) {
  const storage = new Map(Object.entries(values));
  const policy = {...initialStorage};
  const elements = new Map();
  const notices = [];
  const intervals = new Map();
  const video = {frames:0};
  let raf = null, serial = 0, time = 0;
  const el = id => {
    if (!elements.has(id)) elements.set(id, makeEl(id.replace(/^#/,''),video));
    return elements.get(id);
  };
  const navigator = { pads:[], userAgent:'iPhone', getGamepads(){return this.pads;} };
  const win = Object.assign(events(), {location:{href:''}, navigator});
  const doc = Object.assign(events(), {
    hidden:false, hasFocus:()=>true, documentElement:{ontouchstart:null}, querySelector:el,
    body:{append(e){notices.push(e);}}, createElement: tag => makeEl(tag,video),
  });
  class AudioContext {
    constructor(){this.sampleRate=48000;this.destination={};this.state='suspended';Object.assign(this,events());}
    get currentTime(){return time/1000;}
    createBuffer(channels,frames) {
      const data=Array.from({length:channels},()=>new Float32Array(frames));
      return {getChannelData:i=>data[i]};
    }
    createBufferSource(){return {connect(){},start(){}};}
    async suspend(){this.state='suspended';this.fire('statechange');}
    async resume(){this.state='running';this.fire('statechange');}
  }
  const context = {
    window:win, document:doc, navigator, console, AudioContext,
    Binjgb: options => loadBinjgb(options),
    // Explicit fixture routes only. Never substitute the ROM for a missing file.
    fetch: async file => {
      if(file === 'gbstudio.json')return {ok:true,json:async()=>config};
      const bytes = file === config.rom ? rom : file === 'js/binjgb.wasm' ? wasmBinary : null;
      return bytes ? {ok:true,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.length)}
                   : {ok:false,status:404};
    },
    localStorage: {
      getItem(k){ if(policy.denyRead) throw new Error('Fixture: denied');
        return storage.has(k) ? storage.get(k) : null; },
      setItem(k,v){ if(policy.denyWrite) throw new Error('Fixture: quota');
        storage.set(k,String(v)); },
    },
    setInterval(f){ intervals.set(++serial,f); return serial; },
    clearInterval(id){ intervals.delete(id); },
    requestAnimationFrame(f){ raf=f; return ++serial; },
    cancelAnimationFrame(){raf=null;},
  };
  vm.createContext(context);
  try {
    new vm.Script(wrapper+'\n;globalThis.fixture={getEmu:()=>emulator, vm};').runInContext(context);
    for(let i=0; !context.fixture.getEmu() && i<120; i++)
      await new Promise(resolve=>setTimeout(resolve,10));
    const em = context.fixture.getEmu();
    assert(em,'actual app did not finish loading the exact ROM');
    const step = n => { for(let i=0; i<n; i++) {
      assert(raf,'emulator stopped scheduling'); raf(time+=1000/59.7275);
    }};
    const peek = key => {
      assert(key in sym, 'matching .noi lacks '+key);
      return em.module._emulator_read_mem(em.e, sym[key]&65535);
    };
    let frames = 0;
    while(peek('opening_page')!==1 && frames++<360)step(1);
    assert.equal(peek('opening_page'),1,'actual player failed to reach title');
    step(12);
    assert(video.frames>10,'canvas drew no actual WASM frames');
    return {em, el, doc, win, navigator, policy, storage, notices, intervals, peek, step,
      vm:context.fixture.vm,
      button: name => em.joySources.get(name).size > 0,
      stop(){ em.destroy(); },
    };
  } catch(error){ throw error; }
}

(async () => {
  const key='mad-max.v1.sram';
  const a=await boot();
  const tap=(el,type,targetTouches=[])=>a.el(el).fire(type,{targetTouches});
  const dpad='#controller_dpad', select='#controller_select', start='#controller_start';
  const A='#controller_a', B='#controller_b';
  const touch=(x,y)=>[{clientX:x,clientY:y}];
  tap(dpad,'touchstart',touch(90,50)); assert(a.button('right'));
  tap(dpad,'touchmove',touch(80,10)); assert(a.button('up') && a.button('right'));
  tap(dpad,'touchcancel'); assert(!a.button('up'));
  tap(A,'touchstart',touch(80,50)); tap(B,'touchstart',touch(90,50));
  assert(a.button('A')&&a.button('B'));
  tap(A,'touchcancel'); assert(!a.button('A')&&a.button('B'));
  tap(B,'touchend'); assert(!a.button('B'));
  a.win.fire('keydown',{key:'ArrowRight'});a.win.fire('keydown',{key:'d'});
  a.win.fire('keyup',{key:'d'});assert(a.button('right'));
  a.win.fire('keyup',{key:'ArrowRight'});assert(!a.button('right'));
  tap(A,'touchstart',touch(80,50)); a.win.fire('keydown',{key:'z'});
  tap(A,'touchend'); assert(a.button('A'));
  a.win.fire('keyup',{key:'z'}); assert(!a.button('A'));
  const pad={index:0,connected:true,mapping:'standard',axes:[0,0],
    buttons:Array.from({length:16},(_,i)=>({value:Number(i===15),pressed:i===15}))};
  a.navigator.pads=[pad];
  a.win.fire('gamepadconnected',{gamepad:pad});assert(a.button('right'));
  a.win.fire('keydown',{key:'d'});
  a.navigator.pads=[]; a.win.fire('gamepaddisconnected',{gamepad:pad});
  assert(a.button('right')); a.win.fire('keyup',{key:'d'}); assert(!a.button('right'));
  a.win.fire('keydown',{key:'d'});tap(A,'touchstart',touch(0,0));
  a.win.fire('blur'); assert(!a.button('right')&&!a.button('A'));
  assert(!a.el(A).classList.contains('btnPressed'));
  a.win.fire('keydown',{key:'x'}); a.doc.hidden=true; a.doc.fire('visibilitychange');
  assert(!a.button('B')); a.doc.hidden=false;

  tap(select,'touchstart',touch(10,10));tap(start,'touchstart',touch(20,10));
  assert(a.button('select')&&a.button('start')); a.step(8);
  tap(select,'touchend');tap(start,'touchend');a.step(16);
  assert.equal(a.peek('opening_page'),8,'two-touch developer chord did not reach actual dev menu');
  a.win.fire('keydown',{key:'x'});a.step(5);a.win.fire('keyup',{key:'x'});a.step(12);
  assert.equal(a.peek('opening_page'),1);
  const keyTap=k=>{a.win.fire('keydown',{key:k});a.step(6);a.win.fire('keyup',{key:k});a.step(14);};
  keyTap('z'); assert.equal(a.peek('opening_page'),2);
  keyTap('z'); assert.equal(a.peek('chapter_state'),1);
  assert(a.vm.extRamUpdated,'actual clean-slot start did not mark SRAM dirty');
  a.policy.denyWrite=true;
  a.win.fire('pagehide'); assert(!a.storage.has(key)); assert(a.vm.extRamUpdated);
  assert.match(a.notices.at(-1).textContent,/Retrying/);
  a.policy.denyWrite=false;
  a.doc.hidden=true; a.doc.fire('visibilitychange');
  assert(a.storage.has(key)); assert(!a.vm.extRamUpdated);
  assert(a.notices.at(-1).hidden);
  const played=a.storage.get(key);
  assert.equal(JSON.parse(played).length,8192);
  a.storage.set(key, 'changed-on-disk-from-other-tab');
  a.vm.extRamUpdated=true; a.win.fire('pagehide');
  assert.equal(a.storage.get(key),'changed-on-disk-from-other-tab');
  assert.match(a.notices.at(-1).textContent,/another tab/);
  a.stop();

  const b=await boot({[key]:'{truncated'});
  b.vm.extRamUpdated=true; b.win.fire('pagehide');
  assert.equal(b.storage.get(key),'{truncated');
  assert.match(b.notices.at(-1).textContent,/could not be read/); b.stop();

  const c=await boot({[key]:played},{denyRead:true});
  c.policy.denyRead=false; c.vm.extRamUpdated=true; c.win.fire('pagehide');
  assert.equal(c.storage.get(key),played);
  assert.match(c.notices.at(-1).textContent,/unavailable/); c.stop();

  const d=await boot({'mad-max.sram':played});
  d.vm.extRamUpdated=true; d.win.fire('pagehide');
  assert.equal(d.storage.get('mad-max.sram'),played);
  assert.equal(d.storage.get(key),played,'dedicated legacy battery did not load and persist by exact bytes');
  d.stop();

  console.log('PASS actual browser wrapper + Binjgb title, touch slide/cancel/chord, keyboard aliases, gamepad release, blur/hidden, write retry, corrupt preservation, existing legacy import and save collision (stubbed browser APIs)');
})().catch(error=>{console.error(error);process.exit(1);});
