/* Play the real Chapter 1 route in the stock browser WASM core. Compare the
 * framebuffer on *new video frame* events, not when an arbitrary host tick
 * target is reached: the latter may land halfway through the next scanout.
 *
 * After ./build.sh: node tools/chime-browser.cjs "build/<game>.gbc"
 * Runs without a browser tab, writes no SRAM, and never changes emulator RAM.
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {createHash} = require('node:crypto');

const root = path.resolve(__dirname, '..');
const romPath = path.resolve(process.argv[2]);
const noiPath = process.argv[3] || romPath.replace(/\.gbc$/i, '.noi');
const sdk = path.join(os.homedir(), 'Library/Application Support/modretro-chromatic/toolchain/.local');
const py = process.env.PYTHON || path.join(sdk, 'pyboy-venv/bin/python');
const reference = JSON.parse(execFileSync(py, ['-B', '-c', `
import hashlib, json, sys
import numpy as np
sys.path.insert(0, 'tools')
from prepare import ROUTE
film = np.load('build/film-reference.npz')
print(json.dumps(dict(route=ROUTE, ticks=film['ticks'].tolist(),
                      hashes=[hashlib.sha256(f.tobytes()).hexdigest() for f in film['frames']])))
`], {cwd:root, encoding:'utf8'}));
const manifest = Object.fromEntries([...fs.readFileSync(noiPath,'utf8').matchAll(/^DEF (\S+) 0x([0-9a-f]+)/gmi)]
                                      .map(m => [m[1], parseInt(m[2],16)]));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const expected = reference.ticks.flatMap((n,i)=>Array(n).fill(reference.hashes[i]));
const rom = fs.readFileSync(romPath);

(async () => {
  const js = path.join(root,'web/js');
  const core = await require(path.join(js,'binjgb.js'))({wasmBinary:fs.readFileSync(path.join(js,'binjgb.wasm'))});
  const ptr = core._malloc(rom.length); core.HEAPU8.set(rom,ptr);
  // Match the player config's `none` correction; compare at native RGB555.
  const e = core._emulator_new_simple(ptr,rom.length,48000,4096,0); assert(e);
  const joy = core._joypad_new(); core._emulator_set_default_joypad_callback(e,joy);
  const read = key => { const addr=manifest['_'+key]; assert.notEqual(addr,undefined,key); return core._emulator_read_mem(e,addr&65535); };
  const word = key => read(key) | (core._emulator_read_mem(e,(manifest['_'+key]+1)&65535)<<8);
  const pixels = Buffer.alloc(160*144*3);
  let samples=0, frames=0, lastMatch=-1, firstMatch=-1;
  function onFrame() {
    frames++;
    const state=read('chapter_state');
    if(state<5 || state>7)return;
    const address=core._get_frame_buffer_ptr(e);
    const rgba=core.HEAPU8.subarray(address,address+160*144*4);
    for(let i=0;i<160*144;i++)for(let c=0;c<3;c++)pixels[i*3+c]=rgba[i*4+c]&248;
    const hash=digest(pixels);
    if(samples===0 && hash!==expected[0])return; // Last street framebuffer / black upload.
    if(samples===expected.length){ assert(!reference.hashes.includes(hash),'extra cemetery frame'); return; }
    assert.equal(hash,expected[samples], 'wrong ink or cel at cemetery display frame '+samples);
    if(firstMatch===-1)firstMatch=frames;
    assert.equal(frames,firstMatch+samples, 'interrupted cemetery film');
    lastMatch=frames; samples++;
  }
  function step(held=[]) {
    for(const k of ['up','down','left','right','start','select','A','B'])
      core['_set_joyp_'+k](e,held.includes(k)?1:0);
    const target=core._emulator_get_ticks_f64(e)+70224;
    for(let n=0;n<100;n++) {
      const ev=core._emulator_run_until_f64(e,target);
      if(ev&1)onFrame();
      if(ev&4)return;
    }
    assert.fail('emulator failed to reach tick deadline');
  }
  function tap(k) {
    for(let i=0;i<3;i++)step(); for(let i=0;i<5;i++)step([k]); for(let i=0;i<12;i++)step();
  }
  let brakeMark=-1, brakeFrames=0;
  function ride(mark,x) {
    if(mark>=reference.route.length)return ['right'];
    const [at,kind,width]=reference.route[mark],gap=at-x;
    if(kind==='block')return gap>=42 && gap<=60?['right','B']:['right'];
    if(kind==='flag'||kind==='branch')return gap<=15?['right','down']:['right'];
    if(kind==='cross') {
      if(brakeMark!==mark && gap>=0 && gap<=20){brakeMark=mark;brakeFrames=9;}
      if(brakeFrames>0){brakeFrames--;return ['left'];}
      return brakeMark===mark&&gap>=-4?[]:['right'];
    }
    if(width<=22)return gap>=9 && gap<=11?['right','A']:['right'];
    return (width>=40?-30:4)<=gap && gap<=18?['right','A']:['right'];
  }
  try {
    let title=false;
    for(let i=0;i<500;i++){if(read('opening_page')===1){title=true;break;}step();}
    assert(title,'title never opened');
    for(let i=0;i<8;i++)step();tap('A');assert.equal(read('opening_page'),2);tap('A');
    let played=false;
    for(let i=0;i<12000;i++){
      const state=read('chapter_state');
      if(state===1){played=true;step(ride(read('mark'),word('world_x')));}
      else if(state===3){assert.fail('missed ride obstacle '+read('mark'));}
      else if(played && state===8)break;
      else step();
    }
    assert(played,'did not play the ride');
    assert.equal(read('chapter_state'),8,'did not reach chapter handoff');
    assert.equal(samples,expected.length,'incomplete or corrupt fourth chime');
    console.log(JSON.stringify({rom_sha256:digest(rom), engine:'stock Binjgb WASM',
      exact_consecutive_frames:samples, first_frame:firstMatch,last_frame:lastMatch,
      native_pixels_compared:samples*160*144, timed_cels:reference.hashes.length},null,2));
  } finally {core._emulator_delete(e);core._joypad_delete(joy);core._free(ptr);}
})().catch(error=>{console.error(error);process.exitCode=1;});
