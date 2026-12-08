/* Exercise the exact ROM with the same Binjgb WASM engine as the stock browser
 * player; does not open a browser, model browser scheduling, or change saves.
 * node gameplay-wasm-smoke.cjs WORKTREE EXACT.gbc [matching.noi]
 */
const fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const [tree, romFile, symbolsFile] = process.argv.slice(2).map(p => path.resolve(p));
const wasmDir = path.join(tree, 'web/js');
const rom = fs.readFileSync(romFile);
const sym = Object.fromEntries([...fs.readFileSync(symbolsFile || romFile.replace(/\.gbc$/,'.noi'),'ascii')
  .matchAll(/^DEF (\S+) 0x([0-9a-f]+)/gmi)].map(a => [a[1],parseInt(a[2],16)]));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');

(async () => {
  const init = require(path.join(wasmDir,'binjgb.js'));
  const m = await init({wasmBinary:fs.readFileSync(path.join(wasmDir,'binjgb.wasm'))});
  const results={sha256:hash(rom), normal:null, dev:[]};
  for(let track=0;track<=(sym._campaign_track?6:0);track++) {
    const ptr=m._malloc(rom.length);
    m.HEAPU8.set(rom,ptr);
    const e=m._emulator_new_simple(ptr,rom.length,48000,4096,0);
    assert(e,'invalid ROM');
    const jp=m._joypad_new();
    m._emulator_set_default_joypad_callback(e,jp);
    let newFrames=0, audio=0;
    const buttons=['up','down','left','right','select','start','A','B'];
    function frame(keys=[]) {
      for(const button of buttons)m['_set_joyp_'+button](e,keys.includes(button)?1:0);
      const next=m._emulator_get_ticks_f64(e)+70224;
      for(let tries=0;tries<120;tries++) {
        const event=m._emulator_run_until_f64(e,next);
        if(event&1)++newFrames;
        if(event&2)++audio;
        if(event&4)return;
      }
      assert.fail('Binjgb timed out on a frame');
    }
    function repeat(n,keys=[]) {for(let i=0;i<n;i++)frame(keys);}
    function tap(...keys) {repeat(3);repeat(5,keys);repeat(12);}
    const byte=k=>m._emulator_read_mem(e,sym['_'+k]&65535);
    const pixels=()=>m.HEAPU8.subarray(m._get_frame_buffer_ptr(e),
                   m._get_frame_buffer_ptr(e)+m._get_frame_buffer_size(e));
    const image=()=>hash(pixels());
    function numColors() {
      const p=pixels(), distinct=new Set();
      for(let i=0;i<p.length;i+=16) {
        distinct.add((p[i]<<16)|(p[i+1]<<8)|p[i+2]);
        if(distinct.size>=7)return distinct.size;
      }
      return distinct.size;
    }
    function until(predicate,limit=900,press=false) {
      for(let i=0;i<limit;i++){if(predicate())return;frame(press&&i%29<3?['A']:[]);}
      assert.fail(JSON.stringify({track,page:byte('opening_page'),level:byte('chapter_state'),campaign:byte('campaign_track'), pc:m._emulator_get_PC(e)}));
    }
    until(()=>byte('opening_page')===1);
    repeat(8); const title=image();
    if(!track) {
      tap('A'); assert.equal(byte('opening_page'),2);
      tap('A'); assert.equal(byte('chapter_state'),1);
      const start=byte('world_x');
      repeat(12,['right']); assert.notEqual(byte('world_x'),start);
      tap('start');assert.equal(byte('chapter_state'),2);
      const paused=byte('world_x');repeat(20,['right']);assert.equal(byte('world_x'),paused);
      tap('start');assert.equal(byte('chapter_state'),1);
      assert.notEqual(title,image());
      results.normal={newFrames,audio,title,ride:image(),pauseResume:true};
    } else {
      tap('select','start'); assert.equal(byte('opening_page'),8);
      for(let i=1;i<track;i++)tap('down');
      assert.equal(byte('opening_cursor'),track-1);
      tap('A');
      until(()=>byte('campaign_track')===track && byte('chapter_state')===[0,1,9,10,10,12,13][track],900,true);
      if(track===3)until(()=>byte('pig_intro')===0,550,true);
      if(track===4||track===6)until(()=>byte('run_state')===2,550,true);
      repeat(8);
      until(()=>numColors()>=5 && image()!==title,140);
      const gameplay=image();assert(numColors()>=5);
      results.dev.push({track,newFrames,audio,lcd:gameplay});
    }
    m._emulator_delete(e); m._joypad_delete(jp);
    m._free(ptr);
  }
  console.log(JSON.stringify(results,null,2));
})().catch(err=>{console.error(err);process.exit(1)});
