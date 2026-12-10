/*
 * Copyright (C) 2017 Ben Smith
 *
 * This software may be modified and distributed under the terms
 * of the MIT license.  See the LICENSE file for details.
 */
"use strict";

const ENABLE_REWIND = true;
const ENABLE_PAUSE = false;
const ENABLE_SWITCH_PALETTES = true;
const OSGP_DEADZONE = 0.18; // Radius in normalized pad coordinates.
const OSGP_DIAGONAL = Math.tan(Math.PI / 8); // Each of the eight sectors spans 45°.

const toBinjgbColorCorrection = (colorCorrection) => {
  // 0: none, 1: Sameboy "Emulate Hardware", 2: Gambatte/Gameboy Online
  if (colorCorrection === "none") {
    return 0;
  }
  return 2;
};

let webConfig;

// List of DMG palettes to switch between. By default it includes all 84
// built-in palettes. If you want to restrict this, change it to an array of
// the palettes you want to use and change DEFAULT_PALETTE_IDX to the index of the
// default palette in that list.
//
// Example: (only allow one palette with index 16):
//   const DEFAULT_PALETTE_IDX = 0;
//   const PALETTES = [16];
//
// Example: (allow three palettes, 16, 32, 64, with default 32):
//   const DEFAULT_PALETTE_IDX = 1;
//   const PALETTES = [16, 32, 64];
//
const DEFAULT_PALETTE_IDX = 83;
const PALETTES = [
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21,
  22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
  41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59,
  60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78,
  79, 80, 81, 82, 83,
];

const RESULT_OK = 0;
const RESULT_ERROR = 1;
const SCREEN_WIDTH = 160;
const SCREEN_HEIGHT = 144;
const SGB_SCREEN_WIDTH = 256;
const SGB_SCREEN_HEIGHT = 224;
const SGB_SCREEN_LEFT = (SGB_SCREEN_WIDTH - SCREEN_WIDTH) >> 1;
const SGB_SCREEN_RIGHT = (SGB_SCREEN_WIDTH + SCREEN_WIDTH) >> 1;
const SGB_SCREEN_TOP = (SGB_SCREEN_HEIGHT - SCREEN_HEIGHT) >> 1;
const SGB_SCREEN_BOTTOM = (SGB_SCREEN_HEIGHT + SCREEN_HEIGHT) >> 1;
const AUDIO_FRAMES = 4096;
const AUDIO_LATENCY_SEC = 0.1;
const MAX_UPDATE_SEC = 5 / 60;
const CPU_TICKS_PER_SECOND = 4194304;
const EVENT_NEW_FRAME = 1;
const EVENT_AUDIO_BUFFER_FULL = 2;
const EVENT_UNTIL_TICKS = 4;
const REWIND_FRAMES_PER_BASE_STATE = 45;
const REWIND_BUFFER_CAPACITY = 4 * 1024 * 1024;
const REWIND_FACTOR = 1.5;
const REWIND_UPDATE_MS = 16;
const GAMEPAD_POLLING_INTERVAL = 1000 / 60 / 4; // When activated, poll for gamepad input about ~4 times per gameboy frame (~240 times second)
const GAMEPAD_KEYMAP_STANDARD_STR = "standard"; // Try to use "standard" HTML5 mapping config if available

const $ = document.querySelector.bind(document);
let emulator = null;

const controllerEl = $("#controller");
const dpadEl = $("#controller_dpad");
const selectEl = $("#controller_select");
const startEl = $("#controller_start");
const bEl = $("#controller_b");
const aEl = $("#controller_a");



const sgbEnabled = window.location.href.includes("sgb=true");
if (sgbEnabled) {
  $("canvas").width = SGB_SCREEN_WIDTH;
  $("canvas").height = SGB_SCREEN_HEIGHT;
} else {
  $("canvas").width = SCREEN_WIDTH;
  $("canvas").height = SCREEN_HEIGHT;
}

// Extract stuff from the vue.js implementation in demo.js.
let batteryKey = "mad-max.v1.sram";
const BATTERY_BYTES = 8192;
let batteryOriginal = null;
let batteryWritable = false;
let batteryNotice = null;
const JOYPAD_NAMES = ["down", "up", "left", "right", "select", "start", "B", "A"];

function setBatteryNotice(message) {
  if (!batteryNotice && !message) return;
  if (!batteryNotice) {
    batteryNotice = document.createElement("p");
    batteryNotice.setAttribute("role", "status");
    batteryNotice.style.cssText =
      "position:fixed;z-index:20;top:0;left:0;right:0;margin:0;padding:8px 14px;" +
      "background:#282038;color:#ffe8c6;font:14px system-ui,sans-serif;pointer-events:none";
    document.body.append(batteryNotice);
  }
  batteryNotice.textContent = message || "";
  batteryNotice.hidden = !message;
}

function decodeBattery(raw) {
  const values = JSON.parse(raw);
  if (!Array.isArray(values) || values.length !== BATTERY_BYTES ||
      !values.every(value => Number.isInteger(value) && value >= 0 && value <= 255)) {
    throw new Error("Invalid Mad Max battery data");
  }
  return Uint8Array.from(values);
}

class VM {
  constructor() {
    this.ticks = 0;
    this.extRamUpdated = false;
    this.paused_ = false;
    this.volume = 0.5;
    this.palIdx = DEFAULT_PALETTE_IDX;
    this.canvas = {
      show: true,
      useSgbBorder: sgbEnabled,
      scale: 3,
    };
    this.rewind = {
      minTicks: 0,
      maxTicks: 0,
    };
    const flushBattery = () => {
      if (this.extRamUpdated && this.updateExtRam()) this.extRamUpdated = false;
    };
    setInterval(flushBattery, 1000);
    window.addEventListener("pagehide", flushBattery);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) flushBattery();
    });
  }

  get paused() {
    return this.paused_;
  }
  set paused(newPaused) {
    let oldPaused = this.paused_;
    this.paused_ = newPaused;
    if (!emulator) return;
    if (newPaused === oldPaused) return;
    if (newPaused) {
      emulator.pause();
      this.ticks = emulator.ticks;
      this.rewind.minTicks = emulator.rewind.oldestTicks;
      this.rewind.maxTicks = emulator.rewind.newestTicks;
    } else {
      emulator.resume();
    }
  }

  togglePause() {
    this.paused = !this.paused;
  }

  updateExtRam() {
    if (!emulator || !batteryWritable) return true;
    try {
      // Do not silently replace another tab's more recent tape.
      if (localStorage.getItem(batteryKey) !== batteryOriginal) {
        batteryWritable = false;
        setBatteryNotice("This browser tape changed in another tab. Reload to use it; this session will not overwrite it.");
        return true;
      }
      const extram = emulator.getExtRam();
      if (extram.length !== BATTERY_BYTES) throw new Error("Unexpected battery size");
      const next = JSON.stringify(Array.from(extram));
      localStorage.setItem(batteryKey, next);
      batteryOriginal = next;
      setBatteryNotice(null);
      return true;
    } catch (error) {
      setBatteryNotice("Could not save the tape to this browser. Retrying while this tab stays open.");
      return false;
    }
  }
}

const vm = new VM();

// Load only the cartridge named in this export. A failed request must never
// silently start another game or touch storage. Retry reloads this same export.
async function fetchResource(file, kind) {
  const response = await fetch(file, { cache: "no-cache" });
  if (!response.ok) throw new Error("HTTP " + response.status);
  if (kind === "json") {
    try { return await response.json(); }
    catch { throw new Error("invalid JSON configuration"); }
  }
  return response.arrayBuffer();
}

function checkCartridge(buffer) {
  const bytes = new Uint8Array(buffer);
  const sizeCode = bytes[0x148];
  if (![7, 8].includes(sizeCode) || bytes.length !== (32 * 1024 << sizeCode) ||
      ![0x80, 0xc0].includes(bytes[0x143]) || bytes[0x147] !== 0x1b ||
      bytes[0x149] !== 2)
    throw new Error("invalid color cartridge header or ROM size");
  let header = 0, sum = 0;
  for (let i = 0x134; i < 0x14d; ++i) header = (header - bytes[i] - 1) & 255;
  for (const b of bytes) sum += b;
  if (header !== bytes[0x14d] ||
      ((sum - bytes[0x14e] - bytes[0x14f]) & 0xffff) !== (bytes[0x14e] * 256 + bytes[0x14f]))
    throw new Error("cartridge checksum mismatch");
}

(async function boot() {
  const status = $("#boot-status"), retry = $("#boot-retry");
  retry.addEventListener("click", () => window.location.reload());
  let file = "gbstudio.json";
  try {
    const config = await fetchResource(file, "json");
    if (!config || typeof config.rom !== "string" || !config.rom.trim())
      throw new Error("no cartridge specified");
    if (config.customControls != null &&
        (typeof config.customControls !== "object" || Array.isArray(config.customControls) ||
         Object.values(config.customControls).some(keys => !Array.isArray(keys) || keys.some(k => typeof k !== "string"))))
      throw new Error("invalid control mapping");
    webConfig = config;
    file = "js/binjgb.js";
    if (typeof Binjgb !== "function") throw new Error("emulator loader unavailable");
    file = "js/binjgb.wasm";
    const wasmBinary = await fetchResource(file, "arrayBuffer");
    let module;
    try { module = await Binjgb({ wasmBinary }); }
    catch { throw new Error("the emulator could not start"); }
    file = config.rom;
    const rom = await fetchResource(file, "arrayBuffer");
    checkCartridge(rom);
    if (config.previewBattery) batteryKey = "mad-max.review.sram";
    Emulator.start(module, rom, readBattery());
    emulator.setBuiltinPalette(vm.palIdx);
    $("#boot-panel").hidden = true;
  } catch (error) {
    status.textContent = "Could not load " + file + ": " + (error.message || "unavailable") + ".";
    retry.hidden = false;
  }
})();

function readBattery() {
  batteryWritable = false;
  try {
    batteryOriginal = localStorage.getItem(batteryKey);
  } catch (error) {
    setBatteryNotice("Browser storage is unavailable. Progress in this session will not be saved.");
    return new Uint8Array();
  }
  if (batteryOriginal !== null) {
    try {
      const saved = decodeBattery(batteryOriginal);
      batteryWritable = true;
      return saved;
    } catch (error) {
      setBatteryNotice("This browser tape could not be read. This session will not replace it.");
      return new Uint8Array();
    }
  }

  try {
    if (webConfig.previewBattery) {
      const preview = Uint8Array.from(atob(webConfig.previewBattery), byte => byte.charCodeAt(0));
      if (preview.length !== BATTERY_BYTES) throw new Error("Invalid preview battery length");
      batteryWritable = true;
      return preview;
    }
    // Only this player's dedicated old key or a recognizable Max tape from
    // the old shared key can be imported. Neither old key is ever written.
    const prior = localStorage.getItem("mad-max.sram");
    if (prior !== null) {
      const saved = decodeBattery(prior);
      batteryWritable = true;
      return saved;
    }
    const shared = localStorage.getItem("extram");
    let legacy = new Uint8Array();
    if (shared !== null) {
      try { legacy = decodeBattery(shared); } catch (error) { /* another game's key */ }
    }
    const isMaxTape = [0, 32].some(i =>
      legacy[i] === 0x4d && legacy[i + 1] === 0x58 && legacy[i + 2] === 2);
    batteryWritable = true;
    return isMaxTape ? legacy : new Uint8Array();
  } catch (error) {
    setBatteryNotice("Browser tape data is unavailable or unreadable. Progress in this session will not be saved.");
    return new Uint8Array();
  }
}

function makeWasmBuffer(module, ptr, size) {
  return new Uint8Array(module.HEAP8.buffer, ptr, size);
}

class Emulator {
  static start(module, romBuffer, extRamBuffer) {
    Emulator.stop();
    emulator = new Emulator(module, romBuffer, extRamBuffer);
    emulator.run();
  }

  static stop() {
    if (emulator) {
      emulator.destroy();
      emulator = null;
    }
  }

  constructor(module, romBuffer, extRamBuffer) {
    this.module = module;
    this.romDataPtr = this.module._malloc(romBuffer.byteLength);
    makeWasmBuffer(this.module, this.romDataPtr, romBuffer.byteLength).set(
      new Uint8Array(romBuffer)
    );
    this.e = this.module._emulator_new_simple(
      this.romDataPtr,
      romBuffer.byteLength,
      Audio.ctx.sampleRate,
      AUDIO_FRAMES,
      toBinjgbColorCorrection(webConfig.colorCorrection)
    );
    if (this.e == 0) {
      throw new Error("Invalid ROM.");
    }

    this.joySources = new Map(JOYPAD_NAMES.map(name => [name, new Set()]));
    this.gamepad = new Gamepad((name, pressed) => {
      this.setJoyp(name, pressed, "gamepad");
      if (pressed) this.audio.requestActivation("gamepad");
    });
    this.audio = new Audio(module, this.e);
    this.video = new Video(module, this.e, $("canvas"));
    this.rewind = new Rewind(module, this.e);
    this.rewindIntervalId = 0;

    this.lastRafSec = 0;
    this.leftoverTicks = 0;
    this.fps = 60;

    if (extRamBuffer) {
      this.loadExtRam(extRamBuffer);
    }

    this.bindKeys();
    this.bindTouch();

    this.touchEnabled = "ontouchstart" in document.documentElement;
    this.updateOnscreenGamepad();

    this.gamepad.init();
  }

  destroy() {
    this.gamepad.shutdown();
    this.audio.destroy();
    this.unbindTouch();
    this.unbindKeys();
    this.cancelAnimationFrame();
    clearInterval(this.rewindIntervalId);
    this.rewind.destroy();
    this.module._emulator_delete(this.e);
    this.module._free(this.romDataPtr);
  }

  withNewFileData(cb) {
    const fileDataPtr = this.module._ext_ram_file_data_new(this.e);
    const buffer = makeWasmBuffer(
      this.module,
      this.module._get_file_data_ptr(fileDataPtr),
      this.module._get_file_data_size(fileDataPtr)
    );
    const result = cb(fileDataPtr, buffer);
    this.module._file_data_delete(fileDataPtr);
    return result;
  }

  loadExtRam(extRamBuffer) {
    this.withNewFileData((fileDataPtr, buffer) => {
      if (buffer.byteLength === extRamBuffer.byteLength) {
        buffer.set(new Uint8Array(extRamBuffer));
        this.module._emulator_read_ext_ram(this.e, fileDataPtr);
      }
    });
  }

  getExtRam() {
    return this.withNewFileData((fileDataPtr, buffer) => {
      this.module._emulator_write_ext_ram(this.e, fileDataPtr);
      return new Uint8Array(buffer);
    });
  }

  get isPaused() {
    return this.rafCancelToken === null;
  }

  pause() {
    if (!this.isPaused) {
      this.cancelAnimationFrame();
      this.audio.pause();
      this.beginRewind();
    }
  }

  resume() {
    if (this.isPaused) {
      this.endRewind();
      this.requestAnimationFrame();
      this.audio.resume();
    }
  }

  setBuiltinPalette(palIdx) {
    this.module._emulator_set_builtin_palette(this.e, PALETTES[palIdx]);
  }

  get isRewinding() {
    return this.rewind.isRewinding;
  }

  beginRewind() {
    this.rewind.beginRewind();
  }

  rewindToTicks(ticks) {
    if (this.rewind.rewindToTicks(ticks)) {
      this.runUntil(ticks);
      this.video.renderTexture();
    }
  }

  endRewind() {
    this.rewind.endRewind();
    this.lastRafSec = 0;
    this.leftoverTicks = 0;
    this.audio.startSec = 0;
  }

  set autoRewind(enabled) {
    if (enabled) {
      this.rewindIntervalId = setInterval(() => {
        const oldest = this.rewind.oldestTicks;
        const start = this.ticks;
        const delta =
          ((REWIND_FACTOR * REWIND_UPDATE_MS) / 1000) * CPU_TICKS_PER_SECOND;
        const rewindTo = Math.max(oldest, start - delta);
        this.rewindToTicks(rewindTo);
        vm.ticks = emulator.ticks;
      }, REWIND_UPDATE_MS);
    } else {
      clearInterval(this.rewindIntervalId);
      this.rewindIntervalId = 0;
    }
  }

  requestAnimationFrame() {
    this.rafCancelToken = requestAnimationFrame(this.rafCallback.bind(this));
  }

  cancelAnimationFrame() {
    cancelAnimationFrame(this.rafCancelToken);
    this.rafCancelToken = null;
  }

  run() {
    this.requestAnimationFrame();
  }

  get ticks() {
    return this.module._emulator_get_ticks_f64(this.e);
  }

  runUntil(ticks) {
    while (true) {
      const event = this.module._emulator_run_until_f64(this.e, ticks);
      if (event & EVENT_NEW_FRAME) {
        this.rewind.pushBuffer();
        this.video.uploadTexture();
      }
      if (event & EVENT_AUDIO_BUFFER_FULL && !this.isRewinding) {
        this.audio.pushBuffer();
      }
      if (event & EVENT_UNTIL_TICKS) {
        break;
      }
    }
    if (this.module._emulator_was_ext_ram_updated(this.e)) {
      vm.extRamUpdated = true;
    }
  }

  rafCallback(startMs) {
    this.requestAnimationFrame();
    let deltaSec = 0;
    if (!this.isRewinding) {
      const startSec = startMs / 1000;
      deltaSec = Math.max(startSec - (this.lastRafSec || startSec), 0);
      const startTicks = this.ticks;
      const deltaTicks =
        Math.min(deltaSec, MAX_UPDATE_SEC) * CPU_TICKS_PER_SECOND;
      const runUntilTicks = startTicks + deltaTicks - this.leftoverTicks;
      this.runUntil(runUntilTicks);
      this.leftoverTicks = (this.ticks - runUntilTicks) | 0;
      this.lastRafSec = startSec;
    }
    const lerp = (from, to, alpha) => alpha * from + (1 - alpha) * to;
    this.fps = lerp(this.fps, Math.min(1 / deltaSec, 10000), 0.3);
    this.video.renderTexture();
  }

  updateOnscreenGamepad() {
    $("#controller").style.display = this.touchEnabled ? "block" : "none";
  }

  bindTouch() {
    this.padContacts = new Set();
    this.actionContacts = new Map();
    this.touchFuncs = {
      controller_b: this.setJoypB.bind(this),
      controller_a: this.setJoypA.bind(this),
      controller_start: this.setJoypStart.bind(this),
      controller_select: this.setJoypSelect.bind(this),
    };

    this.boundButtonTouchStart = this.buttonTouchStart.bind(this);
    this.boundButtonTouchEnd = this.buttonTouchEnd.bind(this);
    selectEl.addEventListener("touchstart", this.boundButtonTouchStart);
    selectEl.addEventListener("touchend", this.boundButtonTouchEnd);
    selectEl.addEventListener("touchcancel", this.boundButtonTouchEnd);
    startEl.addEventListener("touchstart", this.boundButtonTouchStart);
    startEl.addEventListener("touchend", this.boundButtonTouchEnd);
    startEl.addEventListener("touchcancel", this.boundButtonTouchEnd);
    bEl.addEventListener("touchstart", this.boundButtonTouchStart);
    bEl.addEventListener("touchend", this.boundButtonTouchEnd);
    bEl.addEventListener("touchcancel", this.boundButtonTouchEnd);
    aEl.addEventListener("touchstart", this.boundButtonTouchStart);
    aEl.addEventListener("touchend", this.boundButtonTouchEnd);
    aEl.addEventListener("touchcancel", this.boundButtonTouchEnd);

    this.boundDpadTouchStartMove = this.dpadTouchStartMove.bind(this);
    this.boundDpadTouchEnd = this.dpadTouchEnd.bind(this);
    dpadEl.addEventListener("touchstart", this.boundDpadTouchStartMove);
    dpadEl.addEventListener("touchmove", this.boundDpadTouchStartMove);
    dpadEl.addEventListener("touchend", this.boundDpadTouchEnd);
    dpadEl.addEventListener("touchcancel", this.boundDpadTouchEnd);

    this.boundTouchRestore = this.touchRestore.bind(this);
    window.addEventListener("touchstart", this.boundTouchRestore);
  }

  unbindTouch() {
    selectEl.removeEventListener("touchstart", this.boundButtonTouchStart);
    selectEl.removeEventListener("touchend", this.boundButtonTouchEnd);
    selectEl.removeEventListener("touchcancel", this.boundButtonTouchEnd);
    startEl.removeEventListener("touchstart", this.boundButtonTouchStart);
    startEl.removeEventListener("touchend", this.boundButtonTouchEnd);
    startEl.removeEventListener("touchcancel", this.boundButtonTouchEnd);
    bEl.removeEventListener("touchstart", this.boundButtonTouchStart);
    bEl.removeEventListener("touchend", this.boundButtonTouchEnd);
    bEl.removeEventListener("touchcancel", this.boundButtonTouchEnd);
    aEl.removeEventListener("touchstart", this.boundButtonTouchStart);
    aEl.removeEventListener("touchend", this.boundButtonTouchEnd);
    aEl.removeEventListener("touchcancel", this.boundButtonTouchEnd);

    dpadEl.removeEventListener("touchstart", this.boundDpadTouchStartMove);
    dpadEl.removeEventListener("touchmove", this.boundDpadTouchStartMove);
    dpadEl.removeEventListener("touchend", this.boundDpadTouchEnd);
    dpadEl.removeEventListener("touchcancel", this.boundDpadTouchEnd);

    window.removeEventListener("touchstart", this.boundTouchRestore);
  }

  buttonTouchStart(event) {
    const target = event.currentTarget;
    const ids = this.actionContacts.get(target) || new Set();
    this.actionContacts.set(target, ids);
    for (const t of (event.changedTouches || event.targetTouches)) ids.add(t.identifier);
    this.updateTouchButton(event, ids.size > 0);
  }

  buttonTouchEnd(event) {
    const ids = this.actionContacts.get(event.currentTarget);
    const remaining = new Set(Array.from(event.targetTouches, t => t.identifier));
    if (ids) for (const id of ids) if (!remaining.has(id)) ids.delete(id);
    this.updateTouchButton(event, !!ids?.size);
  }

  updateTouchButton(event, pressed) {
    const target = event.currentTarget;
    const button = this.touchFuncs[target.id];
    if (button) {
      button(pressed, "touch");
      target.classList.toggle("btnPressed", pressed);
      event.preventDefault();
    }
  }

  dpadTouchStartMove(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const contacts = Array.from(event.targetTouches);
    if (event.type === "touchstart") {
      for (const t of (event.changedTouches || contacts)) this.padContacts.add(t.identifier);
    } else if (event.type === "touchend" || event.type === "touchcancel") {
      const remaining = new Set(contacts.map(t => t.identifier));
      for (const id of this.padContacts) if (!remaining.has(id)) this.padContacts.delete(id);
    }
    const touch = contacts.find(t => this.padContacts.has(t.identifier));
    const x = touch && rect.width ? (2 * (touch.clientX - rect.left)) / rect.width - 1 : 0;
    const y = touch && rect.height ? (2 * (touch.clientY - rect.top)) / rect.height - 1 : 0;
    const active = Math.hypot(x, y) > OSGP_DEADZONE;
    const horizontal = active && Math.abs(x) >= Math.abs(y) * OSGP_DIAGONAL;
    const vertical = active && Math.abs(y) >= Math.abs(x) * OSGP_DIAGONAL;
    this.setJoypLeft(horizontal && x < 0, "touch");
    this.setJoypRight(horizontal && x > 0, "touch");
    this.setJoypUp(vertical && y < 0, "touch");
    this.setJoypDown(vertical && y > 0, "touch");
    event.preventDefault();
  }

  dpadTouchEnd(event) {
    this.dpadTouchStartMove(event);
  }

  touchRestore() {
    this.touchEnabled = true;
    this.updateOnscreenGamepad();
  }

  bindKeys() {
    this.heldKeys = new Map();
    this.keyFuncs = {
      backspace: this.keyRewind.bind(this),
      " ": this.keyPause.bind(this),
      "[": this.keyPrevPalette.bind(this),
      "]": this.keyNextPalette.bind(this),
    };

    const customControls = webConfig.customControls || {};
    if (customControls.down && customControls.down.length > 0) {
      customControls.down.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypDown.bind(this);
      });
    } else {
      this.keyFuncs["arrowdown"] = this.setJoypDown.bind(this);
      this.keyFuncs["s"] = this.setJoypDown.bind(this);
    }

    if (customControls.left && customControls.left.length > 0) {
      customControls.left.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypLeft.bind(this);
      });
    } else {
      this.keyFuncs["arrowleft"] = this.setJoypLeft.bind(this);
      this.keyFuncs["a"] = this.setJoypLeft.bind(this);
    }

    if (customControls.right && customControls.right.length > 0) {
      customControls.right.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypRight.bind(this);
      });
    } else {
      this.keyFuncs["arrowright"] = this.setJoypRight.bind(this);
      this.keyFuncs["d"] = this.setJoypRight.bind(this);
    }

    if (customControls.up && customControls.up.length > 0) {
      customControls.up.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypUp.bind(this);
      });
    } else {
      this.keyFuncs["arrowup"] = this.setJoypUp.bind(this);
      this.keyFuncs["w"] = this.setJoypUp.bind(this);
    }

    if (customControls.a && customControls.a.length > 0) {
      customControls.a.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypA.bind(this);
      });
    } else {
      this.keyFuncs["z"] = this.setJoypA.bind(this);
      this.keyFuncs["j"] = this.setJoypA.bind(this);
      this.keyFuncs["alt"] = this.setJoypA.bind(this);
    }

    if (customControls.b && customControls.b.length > 0) {
      customControls.b.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypB.bind(this);
      });
    } else {
      this.keyFuncs["x"] = this.setJoypB.bind(this);
      this.keyFuncs["k"] = this.setJoypB.bind(this);
      this.keyFuncs["control"] = this.setJoypB.bind(this);
    }

    if (customControls.start && customControls.start.length > 0) {
      customControls.start.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypStart.bind(this);
      });
    } else {
      this.keyFuncs["enter"] = this.setJoypStart.bind(this);
    }

    if (customControls.select && customControls.select.length > 0) {
      customControls.select.forEach((k) => {
        this.keyFuncs[String(k).toLowerCase()] = this.setJoypSelect.bind(this);
      });
    } else {
      this.keyFuncs["shift"] = this.setJoypSelect.bind(this);
    }

    this.boundKeyDown = this.keyDown.bind(this);
    this.boundKeyUp = this.keyUp.bind(this);
    this.boundWindowBlur = this.windowBlur.bind(this);

    window.addEventListener("keydown", this.boundKeyDown);
    window.addEventListener("keyup", this.boundKeyUp);
    window.addEventListener("blur", this.boundWindowBlur);
    window.addEventListener("pagehide", this.boundWindowBlur);
    this.boundPageVisibility = () => {
      if (document.hidden) this.windowBlur();
    };
    document.addEventListener("visibilitychange", this.boundPageVisibility);
  }

  unbindKeys() {
    window.removeEventListener("keydown", this.boundKeyDown);
    window.removeEventListener("keyup", this.boundKeyUp);
    window.removeEventListener("blur", this.boundWindowBlur);
    window.removeEventListener("pagehide", this.boundWindowBlur);
    document.removeEventListener("visibilitychange", this.boundPageVisibility);
  }

  keyDown(event) {
    if (event.altKey || event.metaKey || event.ctrlKey || event.isComposing ||
        event.target?.closest?.('button, input, textarea, select, a[href], [contenteditable]:not([contenteditable=false])')) return;
    const key = event.key.toLowerCase();
    const handle = Object.hasOwn(this.keyFuncs, key) && this.keyFuncs[key];
    if (!handle) return;
    const id = event.code || key;
    if (!this.heldKeys.has(id) && !event.repeat) {
      this.heldKeys.set(id, handle);
      // Don't hide the pad out from under a finger while mixing input devices.
      if (this.touchEnabled && !navigator.maxTouchPoints) {
        this.touchEnabled = false;
        this.updateOnscreenGamepad();
      }
      handle(true, "key:" + id);
    }
    if (this.heldKeys.has(id)) event.preventDefault();
  }

  keyUp(event) {
    const id = event.code || event.key.toLowerCase();
    const handle = this.heldKeys.get(id);
    if (!handle) return; // Shortcut or focus owner owns both halves of its key.
    this.heldKeys.delete(id);
    handle(false, "key:" + id);
    if (!(event.altKey || event.metaKey || event.ctrlKey)) event.preventDefault();
  }

  windowBlur() {
    this.heldKeys.clear();
    this.padContacts.clear();
    this.actionContacts.clear();
    for (const [name, sources] of this.joySources) {
      if (sources.size) {
        sources.clear();
        this.module["_set_joyp_" + name](this.e, false);
      }
    }
    for (const element of [selectEl, startEl, bEl, aEl]) {
      element.classList.remove("btnPressed");
    }
    this.gamepad.resetSample();
    if (this.isRewinding) {
      this.autoRewind = false;
      vm.paused = false;
    }
  }  

  keyRewind(isKeyDown) {
    if (!ENABLE_REWIND) {
      return;
    }
    if (this.isRewinding !== isKeyDown) {
      if (isKeyDown) {
        vm.paused = true;
        this.autoRewind = true;
      } else {
        this.autoRewind = false;
        vm.paused = false;
      }
    }
  }

  keyPause(isKeyDown) {
    if (!ENABLE_PAUSE) {
      return;
    }
    if (isKeyDown) vm.togglePause();
  }

  keyPrevPalette(isKeyDown) {
    if (!ENABLE_SWITCH_PALETTES) {
      return;
    }
    if (isKeyDown) {
      vm.palIdx = (vm.palIdx + PALETTES.length - 1) % PALETTES.length;
      emulator.setBuiltinPalette(vm.palIdx);
    }
  }

  keyNextPalette(isKeyDown) {
    if (!ENABLE_SWITCH_PALETTES) {
      return;
    }
    if (isKeyDown) {
      vm.palIdx = (vm.palIdx + 1) % PALETTES.length;
      emulator.setBuiltinPalette(vm.palIdx);
    }
  }

  setJoyp(name, set, source) {
    const sources = this.joySources.get(name);
    const before = sources.size > 0;
    if (set) sources.add(source);
    else sources.delete(source);
    const after = sources.size > 0;
    if (before !== after) this.module["_set_joyp_" + name](this.e, after);
  }
  setJoypDown(set, source) {
    this.setJoyp("down", set, source);
  }
  setJoypUp(set, source) {
    this.setJoyp("up", set, source);
  }
  setJoypLeft(set, source) {
    this.setJoyp("left", set, source);
  }
  setJoypRight(set, source) {
    this.setJoyp("right", set, source);
  }
  setJoypSelect(set, source) {
    this.setJoyp("select", set, source);
  }
  setJoypStart(set, source) {
    this.setJoyp("start", set, source);
  }
  setJoypB(set, source) {
    this.setJoyp("B", set, source);
  }
  setJoypA(set, source) {
    this.setJoyp("A", set, source);
  }
  serialCallback(_x) {
      // CM: Added a noop here to prevent binjgb throwing an error when
      // data is sent on link cable, can update this later
      // to send logs to GB Studio debugger
  }
}

class Gamepad {
  constructor(setButton) {
    this.setButton = setButton;
  }

  // Load a key map for gamepad-to-gameboy buttons
  bindKeys(strMapping) {
    this.GAMEPAD_KEYMAP_STANDARD = [
      {
        gb_key: "b",
        gp_button: 0,
        type: "button",
        gp_bind: (pressed) => this.setButton("B", pressed),
      },
      {
        gb_key: "a",
        gp_button: 1,
        type: "button",
        gp_bind: (pressed) => this.setButton("A", pressed),
      },
      {
        gb_key: "select",
        gp_button: 8,
        type: "button",
        gp_bind: (pressed) => this.setButton("select", pressed),
      },
      {
        gb_key: "start",
        gp_button: 9,
        type: "button",
        gp_bind: (pressed) => this.setButton("start", pressed),
      },
      {
        gb_key: "up",
        gp_button: 12,
        type: "button",
        gp_bind: (pressed) => this.setButton("up", pressed),
      },
      {
        gb_key: "down",
        gp_button: 13,
        type: "button",
        gp_bind: (pressed) => this.setButton("down", pressed),
      },
      {
        gb_key: "left",
        gp_button: 14,
        type: "button",
        gp_bind: (pressed) => this.setButton("left", pressed),
      },
      {
        gb_key: "right",
        gp_button: 15,
        type: "button",
        gp_bind: (pressed) => this.setButton("right", pressed),
      },
    ];

    this.GAMEPAD_KEYMAP_DEFAULT = [
      {
        gb_key: "a",
        gp_button: 0,
        type: "button",
        gp_bind: (pressed) => this.setButton("A", pressed),
      },
      {
        gb_key: "b",
        gp_button: 1,
        type: "button",
        gp_bind: (pressed) => this.setButton("B", pressed),
      },
      {
        gb_key: "select",
        gp_button: 2,
        type: "button",
        gp_bind: (pressed) => this.setButton("select", pressed),
      },
      {
        gb_key: "start",
        gp_button: 3,
        type: "button",
        gp_bind: (pressed) => this.setButton("start", pressed),
      },
      {
        gb_key: "up",
        gp_button: 2,
        type: "axis",
        gp_bind: (pressed) => this.setButton("up", pressed),
      },
      {
        gb_key: "down",
        gp_button: 3,
        type: "axis",
        gp_bind: (pressed) => this.setButton("down", pressed),
      },
      {
        gb_key: "left",
        gp_button: 0,
        type: "axis",
        gp_bind: (pressed) => this.setButton("left", pressed),
      },
      {
        gb_key: "right",
        gp_button: 1,
        type: "axis",
        gp_bind: (pressed) => this.setButton("right", pressed),
      },
    ];

    // Try to use the w3c "standard" gamepad mapping if available
    // (Chrome/V8 seems to do that better than Firefox)
    //
    // Otherwise use a default mapping that assigns
    // A/B/Select/Start to the first four buttons,
    // and U/D/L/R to the first two axes.
    if (strMapping === GAMEPAD_KEYMAP_STANDARD_STR) {
      this.gp.keybinds = this.GAMEPAD_KEYMAP_STANDARD;
    } else {
      this.gp.keybinds = this.GAMEPAD_KEYMAP_DEFAULT;
    }
  }

  cacheValues(gamepad) {
    // Read Buttons
    this.gp.buttons.changed.length = gamepad.buttons.length;
    this.gp.buttons.cur.length = gamepad.buttons.length;
    for (let k = 0; k < gamepad.buttons.length; k++) {
      // .value is for analog, .pressed is for boolean buttons
      this.gp.buttons.cur[k] =
        gamepad.buttons[k].value > 0 || gamepad.buttons[k].pressed == true;

      this.gp.buttons.changed[k] =
        this.gp.buttons.cur[k] !== (this.gp.buttons.last[k] ?? false);
    }

    // Read Axes
    this.gp.axes.cur.length = this.gp.axes.changed.length = gamepad.axes.length * 2;
    for (let k = 0; k < gamepad.axes.length; k++) {
      // Ignore analog drift when no standard d-pad mapping is available.
      this.gp.axes.cur[k * 2] = gamepad.axes[k] < -0.35;
      this.gp.axes.cur[k * 2 + 1] = gamepad.axes[k] > 0.35;
      this.gp.axes.changed[k * 2] = this.gp.axes.cur[k * 2] !== (this.gp.axes.last[k * 2] ?? false);
      this.gp.axes.changed[k * 2 + 1] = this.gp.axes.cur[k * 2 + 1] !== (this.gp.axes.last[k * 2 + 1] ?? false);
    }

    // Save current state for comparison on next input
    this.gp.axes.last = this.gp.axes.cur.slice(0);
    this.gp.buttons.last = this.gp.buttons.cur.slice(0);
  }

  handleButton(keyBind) {
    let buttonCache;

    // Select button / axis cache based on key bind type
    if (keyBind.type === "button") {
      buttonCache = this.gp.buttons;
    } else if (keyBind.type === "axis") {
      buttonCache = this.gp.axes;
    }

    // Make sure the button exists in the cache array
    if (keyBind.gp_button < buttonCache.changed.length) {
      // Send the button state if it's changed
      if (buttonCache.changed[keyBind.gp_button]) {
        if (buttonCache.cur[keyBind.gp_button]) {
          // Gamepad Button Down
          keyBind.gp_bind(true);
        } else {
          // Gamepad Button Up
          keyBind.gp_bind(false);
        }
      }
    }
  }

  getCurrent() {
    // Chrome requires retrieving a new gamepad object
    // every time button state is queried (the existing object
    // will have stale button state). Just do that for all browsers
    let gamepad = navigator.getGamepads?.()[this.gp.apiID];

    if (gamepad) {
      if (gamepad.connected) {
        return gamepad;
      }
    }

    return undefined;
  }

  update() {
    if (document.hidden || (document.hasFocus && !document.hasFocus())) return;
    let gamepad = this.getCurrent();

    if (gamepad !== undefined) {
      // Cache gamepad input values
      this.cacheValues(gamepad);

      // Loop through buttons and send changes if needed
      for (let i = 0; i < this.gp.keybinds.length; i++) {
        this.handleButton(this.gp.keybinds[i]);
      }
    } else {
      // Gamepad is no longer present, disconnect
      this.releaseGamepad();
    }
  }

  startGamepad(gamepad) {
    if (!gamepad || this.gp.apiID !== undefined) return;
    // Make sure it has enough buttons and axes
    if (
      gamepad.mapping === GAMEPAD_KEYMAP_STANDARD_STR ||
      (gamepad.axes.length >= 2 && gamepad.buttons.length >= 4)
    ) {
      // Save API index for polling (required by Chrome/V8)
      this.gp.apiID = gamepad.index;

      // Assign gameboy keys to the gamepad
      this.bindKeys(gamepad.mapping);

      // Start polling the gamepad for input
      this.gp.timerID = setInterval(
        () => this.update(),
        GAMEPAD_POLLING_INTERVAL
      );
      this.update();
    }
  }

  resetSample() {
    this.gp.axes.last = [];
    this.gp.buttons.last = [];
  }

  releaseGamepad() {
    if (this.gp.timerID !== undefined) {
      clearInterval(this.gp.timerID);
      this.gp.timerID = undefined;
    }
    for (const key of JOYPAD_NAMES) this.setButton(key, false);
    this.resetSample();
    this.gp.keybinds = undefined;
    this.gp.apiID = undefined;
  }

  // If a gamepad was already connected on this page
  // and released, it won't fire another connect event.
  // So try to find any that might be present
  checkAlreadyConnected() {
    let gamepads = navigator.getGamepads?.() || [];

    // If any gamepads are already attached to the page,
    // use the first one that is connected
    for (let idx = 0; idx < gamepads.length; idx++) {
      if (gamepads[idx] !== undefined && gamepads[idx] !== null) {
        if (gamepads[idx].connected === true) {
          this.startGamepad(gamepads[idx]);
        }
      }
    }
  }

  // Event handler for when a gamepad is connected
  eventConnected(event) {
    this.startGamepad(navigator.getGamepads?.()[event.gamepad.index]);
  }

  // Event handler for when a gamepad is disconnected
  eventDisconnected(event) {
    if (event.gamepad.index !== this.gp.apiID) return;
    this.releaseGamepad();
    this.checkAlreadyConnected();
  }

  // Register event connection handlers for gamepads
  init() {
    // gamepad related vars
    this.gp = {
      apiID: undefined,
      timerID: undefined,
      keybinds: undefined,
      axes: { last: [], cur: [], changed: [] },
      buttons: { last: [], cur: [], changed: [] },
    };

    // Check for previously attached gamepads that might
    // not emit a gamepadconnected() event
    this.checkAlreadyConnected();

    this.boundGamepadConnected = this.eventConnected.bind(this);
    this.boundGamepadDisconnected = this.eventDisconnected.bind(this);

    // When a gamepad connects, start polling it for input
    window.addEventListener("gamepadconnected", this.boundGamepadConnected);

    // When a gamepad disconnects, shut down polling for input
    window.addEventListener(
      "gamepaddisconnected",
      this.boundGamepadDisconnected
    );
  }

  // Release event connection handlers and settings
  shutdown() {
    this.releaseGamepad();
    window.removeEventListener("gamepadconnected", this.boundGamepadConnected);
    window.removeEventListener(
      "gamepaddisconnected",
      this.boundGamepadDisconnected
    );
  }
}

class Audio {
  constructor(module, e) {
    this.started = false;
    this.module = module;
    this.buffer = makeWasmBuffer(
      this.module,
      this.module._get_audio_buffer_ptr(e),
      this.module._get_audio_buffer_capacity(e)
    );
    this.startSec = 0;
    this.padTried = false;
    this.needsActivation = false;
    this.paused = false;
    this.button = $("#enable-sound");
    this.boundGesture = event => {
      if (event.isTrusted && !event.altKey && !event.ctrlKey && !event.metaKey &&
          !event.target?.closest?.("button, input, select, textarea, a[href], [contenteditable]"))
        this.requestActivation("gesture");
    };
    this.boundClick = () => this.requestActivation("explicit");
    this.boundState = () => this.sync();
    for (const name of ["keydown", "click", "touchend"])
      window.addEventListener(name, this.boundGesture, true);
    this.button.addEventListener("click", this.boundClick);
    Audio.ctx.addEventListener("statechange", this.boundState);
  }

  sync() {
    this.started = !this.paused && Audio.ctx.state === "running";
    this.button.hidden = this.started || this.paused || !this.needsActivation || vm.volume === 0;
    if (!this.started) this.startSec = 0;
  }

  requestActivation(source) {
    if (this.paused || document.hidden || !vm.volume || (document.hasFocus && !document.hasFocus())) return;
    this.needsActivation = true;
    this.sync();
    if (this.started || (source === "gamepad" && this.padTried)) return;
    if (source === "gamepad") this.padTried = true;
    // Some policies leave resume() pending until a trusted DOM gesture. Keep
    // the button live; its own click may retry even while that promise waits.
    try { Promise.resolve(Audio.ctx.resume()).then(this.boundState, this.boundState); }
    catch { this.sync(); }
  }

  destroy() {
    for (const name of ["keydown", "click", "touchend"])
      window.removeEventListener(name, this.boundGesture, true);
    this.button.removeEventListener("click", this.boundClick);
    Audio.ctx.removeEventListener("statechange", this.boundState);
  }

  get sampleRate() {
    return Audio.ctx.sampleRate;
  }

  pushBuffer() {
    if (!this.started) {
      return;
    }
    const nowSec = Audio.ctx.currentTime;
    const nowPlusLatency = nowSec + AUDIO_LATENCY_SEC;
    const volume = vm.volume;
    this.startSec = this.startSec || nowPlusLatency;
    if (this.startSec >= nowSec) {
      const buffer = Audio.ctx.createBuffer(2, AUDIO_FRAMES, this.sampleRate);
      const channel0 = buffer.getChannelData(0);
      const channel1 = buffer.getChannelData(1);
      for (let i = 0; i < AUDIO_FRAMES; i++) {
        channel0[i] = (this.buffer[2 * i] * volume) / 255;
        channel1[i] = (this.buffer[2 * i + 1] * volume) / 255;
      }
      const bufferSource = Audio.ctx.createBufferSource();
      bufferSource.buffer = buffer;
      bufferSource.connect(Audio.ctx.destination);
      bufferSource.start(this.startSec);
      const bufferSec = AUDIO_FRAMES / this.sampleRate;
      this.startSec += bufferSec;
    } else {
      console.log(
        "Resetting audio (" +
          this.startSec.toFixed(2) +
          " < " +
          nowSec.toFixed(2) +
          ")"
      );
      this.startSec = nowPlusLatency;
    }
  }

  pause() {
    this.paused = true;
    if (this.started) Audio.ctx.suspend().catch(() => {});
    this.sync();
  }

  resume() {
    this.paused = false;
    this.sync();
    if (this.needsActivation) this.requestActivation("resume");
  }
}

Audio.ctx = new AudioContext();

class Video {
  constructor(module, e, el) {
    this.module = module;
    // Both iPhone and Desktop Safari dont't upscale using image-rendering: pixelated
    // on webgl canvases. See https://bugs.webkit.org/show_bug.cgi?id=193895.
    // For now, default to Canvas2D.
    if (window.navigator.userAgent.match(/iPhone|iPad|15.[0-9] Safari/)) {
      this.renderer = new Canvas2DRenderer(el);
    } else {
      try {
        this.renderer = new WebGLRenderer(el);
      } catch (error) {
        console.log(`Error creating WebGLRenderer: ${error}`);
        this.renderer = new Canvas2DRenderer(el);
      }
    }
    this.buffer = makeWasmBuffer(
      this.module,
      this.module._get_frame_buffer_ptr(e),
      this.module._get_frame_buffer_size(e)
    );
    this.sgbBuffer = makeWasmBuffer(
      this.module,
      this.module._get_sgb_frame_buffer_ptr(e),
      this.module._get_sgb_frame_buffer_size(e)
    );
  }

  uploadTexture() {
    this.renderer.uploadTextures(this.buffer, this.sgbBuffer);
  }

  renderTexture() {
    this.renderer.renderTextures();
  }
}

class Canvas2DRenderer {
  constructor(el) {
    this.ctx = el.getContext("2d");
    this.imageData = this.ctx.createImageData(SCREEN_WIDTH, SCREEN_HEIGHT);
    this.sgbImageData = this.ctx.createImageData(
      SGB_SCREEN_WIDTH,
      SGB_SCREEN_HEIGHT
    );

    this.overlayCanvas = document.createElement("canvas");
    this.overlayCanvas.width = SGB_SCREEN_WIDTH;
    this.overlayCanvas.height = SGB_SCREEN_HEIGHT;
    this.overlayCtx = this.overlayCanvas.getContext("2d");
  }

  uploadTextures(buffer, sgbBuffer) {
    this.imageData.data.set(buffer);
    this.sgbImageData.data.set(sgbBuffer);
  }

  renderTextures() {
    if (vm.canvas.useSgbBorder) {
      this.ctx.putImageData(this.imageData, SGB_SCREEN_LEFT, SGB_SCREEN_TOP);
      this.overlayCtx.putImageData(this.sgbImageData, 0, 0);
      this.ctx.drawImage(this.overlayCanvas, 0, 0);
    } else {
      this.ctx.putImageData(this.imageData, 0, 0);
    }
  }
}

class WebGLRenderer {
  constructor(el) {
    const gl = (this.gl = el.getContext("webgl", {
      preserveDrawingBuffer: true,
    }));
    if (gl === null) {
      throw new Error("unable to create webgl context");
    }

    function compileShader(type, source) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        throw new Error(`compileShader failed: ${gl.getShaderInfoLog(shader)}`);
      }
      return shader;
    }

    const vertexShader = compileShader(
      gl.VERTEX_SHADER,
      `attribute vec2 aPos;
        attribute vec2 aTexCoord;
        varying highp vec2 vTexCoord;
        void main(void) {
          gl_Position = vec4(aPos, 0.0, 1.0);
          vTexCoord = aTexCoord;
        }`
    );
    const fragmentShader = compileShader(
      gl.FRAGMENT_SHADER,
      `varying highp vec2 vTexCoord;
        uniform sampler2D uSampler;
        void main(void) {
          gl_FragColor = texture2D(uSampler, vTexCoord);
        }`
    );

    const program = gl.createProgram();
    gl.attachShader(program, vertexShader);
    gl.attachShader(program, fragmentShader);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(`program link failed: ${gl.getProgramInfoLog(program)}`);
    }
    gl.useProgram(program);

    this.aPos = gl.getAttribLocation(program, "aPos");
    this.aTexCoord = gl.getAttribLocation(program, "aTexCoord");
    this.uSampler = gl.getUniformLocation(program, "uSampler");

    this.fbTexture = this.createTexture();
    this.sgbFbTexture = this.createTexture();

    const invLerpClipSpace = (x, max) => 2 * (x / max) - 1;
    const l = invLerpClipSpace(SGB_SCREEN_LEFT, SGB_SCREEN_WIDTH);
    const r = invLerpClipSpace(SGB_SCREEN_RIGHT, SGB_SCREEN_WIDTH);
    const t = -invLerpClipSpace(SGB_SCREEN_TOP, SGB_SCREEN_HEIGHT);
    const b = -invLerpClipSpace(SGB_SCREEN_BOTTOM, SGB_SCREEN_HEIGHT);
    const w = SCREEN_WIDTH / 256,
      sw = SGB_SCREEN_WIDTH / 256;
    const h = SCREEN_HEIGHT / 256,
      sh = SGB_SCREEN_HEIGHT / 256;

    const verts = new Float32Array([
      // fb only
      -1,
      -1,
      0,
      h,
      +1,
      -1,
      w,
      h,
      -1,
      +1,
      0,
      0,
      +1,
      +1,
      w,
      0,

      // sgb fb
      l,
      b,
      0,
      h,
      r,
      b,
      w,
      h,
      l,
      t,
      0,
      0,
      r,
      t,
      w,
      0,

      // sgb border
      -1,
      -1,
      0,
      sh,
      +1,
      -1,
      sw,
      sh,
      -1,
      +1,
      0,
      0,
      +1,
      +1,
      sw,
      0,
    ]);

    const buffer = gl.createBuffer();
    this.gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);

    gl.enableVertexAttribArray(this.aPos);
    gl.enableVertexAttribArray(this.aTexCoord);
    gl.vertexAttribPointer(this.aPos, 2, gl.FLOAT, gl.FALSE, 16, 0);
    gl.vertexAttribPointer(this.aTexCoord, 2, gl.FLOAT, gl.FALSE, 16, 8);
    gl.uniform1i(this.uSampler, 0);
  }

  createTexture() {
    const gl = this.gl;
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(
      gl.TEXTURE_2D,
      0,
      gl.RGBA,
      256,
      256,
      0,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      null
    );
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    return texture;
  }

  uploadTextures(buffer, sgbBuffer) {
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.fbTexture);
    gl.texSubImage2D(
      gl.TEXTURE_2D,
      0,
      0,
      0,
      SCREEN_WIDTH,
      SCREEN_HEIGHT,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      buffer
    );

    gl.bindTexture(gl.TEXTURE_2D, this.sgbFbTexture);
    gl.texSubImage2D(
      gl.TEXTURE_2D,
      0,
      0,
      0,
      SGB_SCREEN_WIDTH,
      SGB_SCREEN_HEIGHT,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      sgbBuffer
    );
  }

  renderTextures() {
    const gl = this.gl;
    gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.clearColor(0.5, 0.5, 0.5, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT);

    if (vm.canvas.useSgbBorder) {
      gl.bindTexture(gl.TEXTURE_2D, this.fbTexture);
      gl.drawArrays(gl.TRIANGLE_STRIP, 4, 4);

      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.bindTexture(gl.TEXTURE_2D, this.sgbFbTexture);
      gl.drawArrays(gl.TRIANGLE_STRIP, 8, 4);
      gl.disable(gl.BLEND);
    } else {
      gl.bindTexture(gl.TEXTURE_2D, this.fbTexture);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
  }
}

class Rewind {
  constructor(module, e) {
    this.module = module;
    this.e = e;
    this.joypadBufferPtr = this.module._joypad_new();
    this.statePtr = 0;
    this.bufferPtr = this.module._rewind_new_simple(
      e,
      REWIND_FRAMES_PER_BASE_STATE,
      REWIND_BUFFER_CAPACITY
    );
    this.module._emulator_set_default_joypad_callback(e, this.joypadBufferPtr);
  }

  destroy() {
    this.module._rewind_delete(this.bufferPtr);
    this.module._joypad_delete(this.joypadBufferPtr);
  }

  get oldestTicks() {
    return this.module._rewind_get_oldest_ticks_f64(this.bufferPtr);
  }

  get newestTicks() {
    return this.module._rewind_get_newest_ticks_f64(this.bufferPtr);
  }

  pushBuffer() {
    if (!this.isRewinding) {
      this.module._rewind_append(this.bufferPtr, this.e);
    }
  }

  get isRewinding() {
    return this.statePtr !== 0;
  }

  beginRewind() {
    if (this.isRewinding) return;
    this.statePtr = this.module._rewind_begin(
      this.e,
      this.bufferPtr,
      this.joypadBufferPtr
    );
  }

  rewindToTicks(ticks) {
    if (!this.isRewinding) return;
    return (
      this.module._rewind_to_ticks_wrapper(this.statePtr, ticks) === RESULT_OK
    );
  }

  endRewind() {
    if (!this.isRewinding) return;
    this.module._emulator_set_default_joypad_callback(
      this.e,
      this.joypadBufferPtr
    );
    this.module._rewind_end(this.statePtr);
    this.statePtr = 0;
  }
}
