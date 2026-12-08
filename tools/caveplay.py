"""Input-driven First Run to cave replay. Each route starts from a private tape."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image
import numpy as np
from pyboy import PyBoy

from openingplay import FPS, MAIN, ROM, Run
from prepare import ROOT

from first_run_play import CHASING, RETRY, CLEAR, STORY, art, completed_tape, controls
CAPTURE, GRIP, STONE, WAKE, CONTROL, PAUSED = range(1, 7)
OUT = ROOT / 'build/replays/cave'


class CaveRun(Run):
    def boot(self):
        self.g = PyBoy(str(self.cart), window='null', cgb=True, sound_emulated=True)
        self.g.set_emulation_speed(0)
        self.held = set()
        self.record = False
        self.n = 0

    def step(self, n, *buttons):
        buttons = set(buttons)
        for b in self.held-buttons:
            self.g.button_release(b)
        for b in buttons-self.held:
            self.g.button_press(b)
        self.held = buttons
        self.g.tick(n, self.record, self.record)
        self.n += n

    @property
    def x(self):
        return self.word('run_x')

    def checkpoint(self):
        return tuple(self.byte(key) for key in ('cave_x', 'shown_y', 'mind_face'))

    def snapshot_battery(self):
        return bytes(self.g.memory[0, 0xa000:0xbfff] + [self.g.memory[0, 0xbfff]])


def run_to_clear(run, mistakes, pixels, audio):
    run.title()
    run.track_list(0)
    run.press('a')
    # Deliberately let the storm catch the second tape before running the lower path.
    overtime = mistakes
    observed = {'retries': 0, 'stumbles': 0, 'path': None}
    prev = CHASING
    stumbler = False
    for _ in range(12500):
        state = run.byte('run_state')
        if state == CLEAR:
            break
        if state == RETRY and prev != RETRY:
            observed['retries'] += 1
            overtime = False
        stumble = bool(run.byte('run_stumble'))
        if stumble and not stumbler:
            observed['stumbles'] += 1
        stumbler = stumble
        if art.FORK_TOP <= run.x < art.MERGE_END:
            observed['path'] = run.byte('run_path')
        if state == 1:
            buttons = set()
        elif overtime and run.x > 100:
            buttons = {'left'}
        else:
            buttons = controls(run.x, run.byte('run_hazard'), 2 if mistakes else 1,
                               512 if mistakes else None)
        assert run.byte('mind_vblank_overrun') == 0
        prev = state
        run.record = run.x >= art.FINISH - 35
        run.step(1, *buttons)
        if run.record and pixels:
            record_frame(run, pixels, audio)
    else:
        raise AssertionError(('chase stalled', run.x, run.byte('run_state'), observed))
    observed['threshold_x'] = run.x
    assert art.FINISH <= run.x <= art.FINISH + 10, observed
    assert run.g.memory[run.symbols['saves'] + 5] == 1, observed
    assert run.byte('cave_state') == 0 and run.byte('run_fail') == 0, observed
    if mistakes:
        assert observed['retries'] >= 1 and observed['stumbles'] >= 1 and observed['path'] == 2, observed
    else:
        assert observed['retries'] == observed['stumbles'] == 0 and observed['path'] == 1, observed
    print(observed, flush=True)
    return observed


def cold_continue(directory, symbols, battery, expected):
    run = CaveRun(directory, symbols, battery)
    try:
        run.title()
        run.manage(0)
        run.record = True
        run.press('a')
        assert run.byte('cave_state') == CONTROL, run.byte('cave_state')
        assert run.checkpoint() == expected, (run.checkpoint(), expected)
        return run.g.screen.image.convert('RGB').copy()
    finally:
        run.g.stop(save=False)


def record_frame(run, pixels, audio):
    pixels.write(run.g.screen.ndarray[:, :, :3].tobytes())
    audio.write(run.g.sound.ndarray.tobytes())


def play_story(run, pixels, audio, cold_frame, press_during_capture):
    at = run.n
    seen = []
    elapsed = {}
    frames = {}
    black_frames = 0
    sample_windows = {
        'clear_music': (0, 24, 70), 'vine_snap': (CAPTURE, 130, 145),
        'music_cut': (CAPTURE, 249, 266), 'room_tone': (WAKE, 18, 36),
        'drip': (WAKE, 45, 54),
    }
    samples_by_cue = {name: [] for name in sample_windows}
    previous = 0
    for _ in range(780):
        state = run.byte('cave_state')
        if state != previous:
            elapsed[state] = run.n-at
            seen.append(state)
            previous = state
        if state == CONTROL:
            break
        # Attempt to steer and skip throughout the capture. Release before control.
        t = run.n-at
        held = ('left', 'a', 'start') if press_during_capture and 135 < t < 400 and t % 42 < 18 else ()
        run.step(1, *held)
        rgb = run.g.screen.ndarray[:, :, :3]
        if pixels:
            record_frame(run, pixels, audio)
        for name, (screen, start, end) in sample_windows.items():
            if state == screen and start <= t-elapsed.get(state, 0) < end:
                samples_by_cue[name].append(run.g.sound.ndarray.copy())
        if run.n-at in (16, 60, 126, 190, 225, 245, 283, 320, 337, 351, 382, 419, 478, 546):
            frames[run.n-at] = run.g.screen.image.convert('RGB').copy()
        if rgb.max() < 16:
            black_frames += 1
        if state == CAPTURE:
            assert run.byte('run_state') == STORY and run.byte('run_fail') == 0
    else:
        raise AssertionError(('story stalled', run.byte('cave_state')))
    assert seen == [CAPTURE, GRIP, STONE, WAKE, CONTROL], seen
    assert 8*FPS <= run.n-at <= 12*FPS, run.n-at
    checkpoint = run.checkpoint()
    assert checkpoint == (80, 117, 0), checkpoint
    assert run.byte('chapter_state') == 11 and run.byte('shown_pose') == 0
    frames[run.n-at] = run.g.screen.image.convert('RGB').copy()
    assert np.array_equal(frames[run.n-at], cold_frame)
    rms = {name: round(float(np.sqrt(np.mean(np.concatenate(samples).astype(float)**2))), 2)
           for name, samples in samples_by_cue.items()}
    assert rms['clear_music'] > rms['music_cut'], rms
    assert rms['vine_snap'] > rms['music_cut'], rms
    assert rms['drip'] > rms['room_tone'] > rms['music_cut'], rms
    assert black_frames <= 3, black_frames
    run.step(21, 'right')
    assert run.checkpoint() == (101, 117, 0), run.checkpoint()
    run.press('start')
    assert run.byte('cave_state') == PAUSED
    run.press('b')
    run.page(MAIN, 1)
    run.manage(0)
    run.press('a')
    assert run.byte('cave_state') == CONTROL and run.checkpoint() == checkpoint
    return {'cutscene_frames': elapsed[CONTROL], 'seconds': round(elapsed[CONTROL]/FPS, 2),
            'unlit_frames': black_frames, 'states': elapsed, 'audio_rms': rms}, frames


def write_video(ffmpeg, raw, pcm, sample_rate):
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                    '-s', '160x144', '-r', '262144/4389', '-i', str(raw),
                    '-f', 's8', '-ar', str(sample_rate), '-ac', '2', '-i', str(pcm),
                    '-vf', 'scale=480:432:flags=neighbor', '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-movflags', '+faststart',
                    '-shortest', str(OUT / 'First Run to the Cave.mp4')], check=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    symbols = {m[1]: int(m[2], 16) for m in re.finditer(
        r'DEF _(\w+) 0x(\w+)', ROM.with_suffix('.noi').read_text())}
    report = {'sha256': hashlib.sha256(ROM.read_bytes()).hexdigest()}
    for label in ('clean', 'mistakes'):
        with tempfile.TemporaryDirectory() as replay_dir, tempfile.TemporaryDirectory() as cold_dir:
            run = CaveRun(replay_dir, symbols, completed_tape())
            try:
                raw = Path(replay_dir) / 'capture.rgb'
                pcm = Path(replay_dir) / 'capture.pcm'
                with raw.open('wb') as pixels, pcm.open('wb') as audio:
                    video = pixels if label == 'clean' else None
                    result = run_to_clear(run, label == 'mistakes', video, audio)
                    threshold_battery = run.snapshot_battery()
                    assert threshold_battery[0x80:0xc0] == completed_tape()[0x80:0xc0]
                    cold_frame = cold_continue(cold_dir, symbols, threshold_battery, (80, 117, 0))
                    result['battery_at_threshold'] = True
                    scenes, frames = play_story(run, video, audio, cold_frame, label == 'mistakes')
                result.update(scenes)
                report[label] = result
                print(label, result, flush=True)
                if label == 'clean':
                    ffmpeg = os.getenv('FFMPEG') or shutil.which('ffmpeg')
                    if ffmpeg:
                        write_video(ffmpeg, raw, pcm, run.g.sound.sample_rate)
                    sheet = Image.new('RGB', (160*5, 144*((len(frames)+4)//5)))
                    for i, (frame, image) in enumerate(frames.items()):
                        sheet.paste(image, (i % 5 * 160, i // 5 * 144))
                    sheet.save(OUT / 'frames.png')
            finally:
                run.g.stop(save=False)
    (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
