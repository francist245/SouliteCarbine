"""
SOULITE CARBINE
===============
A 3D survival game by Francis & Toby.

Survive the nights at your campsite in the haunted wilds. By day you rebuild and
scout; by night waves of husks, wolves, bandits and wraiths pour in from the
dark. Fight them off with a full arsenal -- medieval steel (sword, spear, bow,
warhammer) and modern firepower (the Soulite Carbine, pistol, shotgun and
grenades). Three bosses stand in your way:

  * CLAYMONSTER   -- a lumbering golem built entirely out of clay pots, hurls
                     pots and shatters the ground with a slam.  (Night 3)
  * MR INTERNET   -- a smug influencer who fires ADS about your games at you and
                     spawns pop-up minions.                      (Night 5)
  * MOCHI & SHADOW-- a SECRET pair, hard to find: light the hidden Sushi Shrine
                     in the far woods to summon them.  A tribute to
                     "The Quest for the Last Sushi Roll".

Features: heavily textured procedural HD sprites, animated characters and
bosses, four switchable camera angles (follow / over-the-shoulder / top-down /
first-person), a living day-night cycle, and an original chiptune soundtrack.

NOTE on music: all tracks are ORIGINAL chiptune written for this game (no
copyrighted material).

Run:            python soulite.py
Headless test:  set SOULITE_HEADLESS=1  (Windows)  then  python soulite.py
Controls:       WASD move | mouse look | LMB attack/fire | 1-8 weapons |
                C cycle camera | Shift dash | E interact | M mute | Esc pause
"""
import os
import math
import random
import wave

import numpy as np
from PIL import Image

# ---- Panda3D config MUST be set before Ursina builds the app ----
from panda3d.core import loadPrcFileData

HEADLESS = bool(os.environ.get('SOULITE_HEADLESS'))
if HEADLESS:
    loadPrcFileData('', 'window-type offscreen')
    loadPrcFileData('', 'audio-library-name null')
else:
    loadPrcFileData('', 'audio-library-name p3openal_audio')

from ursina import (
    Ursina, Entity, camera, color, Vec3, Vec2, Text, window, mouse, scene,
    held_keys, destroy, invoke, Texture, clamp, lerp, time as utime,
)
from ursina import color as _ucolor
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'assets3d')
os.makedirs(ASSETS, exist_ok=True)


def C(r, g, b, a=255):
    """Ursina Color from 0-255 channel values (color.rgba wants 0-1 floats)."""
    return _ucolor.rgba(r / 255, g / 255, b / 255, a / 255)


def lerpc(c1, c2, t):
    """Linear blend of two Ursina colors."""
    t = clamp(t, 0, 1)
    return _ucolor.rgba(lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t),
                        lerp(c1[2], c2[2], t), 1)


# ============================================================================
# PROCEDURAL HD TEXTURES  (PIL/numpy pixel-art -> Ursina Texture)
# ============================================================================
TEX = {}


def _rng(name):
    return np.random.RandomState(abs(hash(name)) % (2 ** 31))


def _shade(base, d):
    return tuple(int(clamp(base[i] + d, 0, 255)) for i in range(3))


def make_pixels(name, base, kind='noise', accent=None, size=16):
    """Return a (size,size,4) uint8 RGBA pixel-art array."""
    rng = _rng(name)
    a = np.zeros((size, size, 4), np.uint8)
    a[..., 3] = 255
    accent = accent or _shade(base, -55)
    light = _shade(base, 40)
    dark = _shade(base, -40)

    for y in range(size):
        for x in range(size):
            a[y, x, :3] = _shade(base, rng.randint(-14, 15))

    if kind == 'grass':
        for _ in range(size * 4):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = _shade(base, rng.randint(-8, 50))
    elif kind == 'dirt':
        for _ in range(size * 2):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = accent
    elif kind == 'wood':
        for x in range(size):
            if x % 4 == 0:
                for y in range(size):
                    a[y, x, :3] = dark
        for _ in range(size):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = light
    elif kind == 'plank':
        for y in range(size):
            if y % 5 == 0:
                a[y, :, :3] = dark
        for _ in range(size * 2):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = _shade(base, rng.randint(-20, 30))
    elif kind == 'stone':
        for _ in range(6):
            cx, cy = rng.randint(0, size), rng.randint(0, size)
            r = rng.randint(2, 5)
            for y in range(size):
                for x in range(size):
                    if (x - cx) ** 2 + (y - cy) ** 2 < r * r:
                        a[y, x, :3] = _shade(base, rng.randint(-6, 20))
        # mortar cracks
        for _ in range(size):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = dark
    elif kind == 'clay':
        for _ in range(size * 2):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = light
        # pot rings
        for y in range(0, size, 3):
            a[y, :, :3] = _shade(base, -22)
    elif kind == 'metal':
        for x in range(size):
            v = 30 if x % 6 in (0, 1) else -10
            for y in range(size):
                a[y, x, :3] = _shade(base, v + rng.randint(-6, 6))
    elif kind == 'cloth':
        for y in range(size):
            for x in range(size):
                v = 18 if (x + y) % 4 < 2 else -14
                a[y, x, :3] = _shade(base, v + rng.randint(-6, 6))
    elif kind == 'flesh':
        for _ in range(size):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = accent
    elif kind == 'ghost':
        for y in range(size):
            for x in range(size):
                a[y, x, 3] = rng.randint(120, 210)
                a[y, x, :3] = _shade(base, rng.randint(-10, 40))
    elif kind == 'leaf':
        for _ in range(size * 3):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = _shade(base, rng.randint(-25, 35))
    elif kind == 'screen':
        # Mr Internet: glowing monitor grid
        for y in range(size):
            for x in range(size):
                if x % 4 == 0 or y % 4 == 0:
                    a[y, x, :3] = _shade(base, 60)
                else:
                    a[y, x, :3] = _shade(base, rng.randint(-6, 25))
    elif kind == 'sushi':
        # rice base with a nori band and a salmon strip
        a[:, :, :3] = (235, 232, 220)
        band = size // 3
        a[:band, :, :3] = (28, 32, 30)              # nori
        a[band:2 * band, :, :3] = (222, 120, 92)     # salmon
        for _ in range(size):
            x, y = rng.randint(0, size), rng.randint(0, size)
            a[y, x, :3] = _shade(tuple(int(v) for v in a[y, x, :3]),
                                 int(rng.randint(-12, 12)))
    # generic border shading for depth
    a[0, :, :3] = dark
    a[-1, :, :3] = dark
    a[:, 0, :3] = dark
    a[:, -1, :3] = dark
    return a


def skin_tex(name, base, kind='noise', accent=None):
    if name in TEX:
        return TEX[name]
    arr = make_pixels(name, base, kind, accent)
    img = Image.fromarray(arr, 'RGBA')
    t = Texture(img)
    t.filtering = None
    TEX[name] = t
    return t


TEX_DEFS = {
    'grass':   ((70, 128, 58), 'grass'),
    'dirt':    ((120, 88, 60), 'dirt'),
    'path':    ((150, 130, 96), 'dirt'),
    'wood':    ((120, 82, 46), 'wood'),
    'plank':   ((150, 108, 66), 'plank'),
    'stone':   ((124, 124, 132), 'stone'),
    'darkstone': ((78, 78, 88), 'stone'),
    'tent':    ((176, 74, 60), 'cloth'),
    'tent2':   ((72, 96, 150), 'cloth'),
    'metal':   ((150, 156, 166), 'metal'),
    'iron':    ((96, 100, 110), 'metal'),
    'leaf':    ((48, 108, 52), 'leaf'),
    'bark':    ((92, 66, 42), 'wood'),
    # characters
    'hero':    ((70, 120, 180), 'cloth'),
    'husk':    ((110, 132, 92), 'flesh'),
    'wolf':    ((96, 92, 96), 'flesh'),
    'bandit':  ((150, 120, 80), 'cloth'),
    'wraith':  ((150, 200, 220), 'ghost'),
    # bosses
    'clay':    ((178, 108, 74), 'clay'),
    'screen':  ((60, 120, 210), 'screen'),
    'mochi':   ((238, 230, 224), 'flesh'),
    'shadow':  ((44, 40, 60), 'ghost'),
    'sushi':   ((235, 232, 220), 'sushi'),
    'gold':    ((214, 176, 70), 'metal'),
}


def build_textures():
    for name, (base, kind) in TEX_DEFS.items():
        skin_tex(name, base, kind)


# ============================================================================
# ORIGINAL CHIPTUNE AUDIO  (numpy -> WAV)
# ============================================================================
SR = 22050
NOTE = {
    'C3': 130.8, 'D3': 146.8, 'E3': 164.8, 'F3': 174.6, 'G3': 196.0,
    'A3': 220.0, 'B3': 246.9, 'C4': 261.6, 'D4': 293.7, 'E4': 329.6,
    'F4': 349.2, 'G4': 392.0, 'A4': 440.0, 'B4': 493.9, 'C5': 523.3,
    'D5': 587.3, 'E5': 659.3, 'F5': 698.5, 'G5': 784.0, 'A5': 880.0,
    'Bb3': 233.1, 'Eb4': 311.1, 'Ab4': 415.3, 'R': 0.0,
}


def _osc(freq, n, wave_type='square'):
    if freq <= 0:
        return np.zeros(n)
    t = np.arange(n) / SR
    ph = 2 * math.pi * freq * t
    if wave_type == 'square':
        return np.sign(np.sin(ph))
    if wave_type == 'saw':
        return 2 * (t * freq - np.floor(0.5 + t * freq))
    return np.sin(ph)


def _note(freq, dur, vol=0.25, wave_type='square'):
    n = max(1, int(SR * dur))
    s = _osc(freq, n, wave_type) * vol
    env = np.ones(n)
    a = max(1, n // 12)
    env[:a] = np.linspace(0, 1, a)
    env[-a:] = np.linspace(1, 0, a)
    return s * env


def _write_wav(path, samples):
    samples = np.clip(samples, -1, 1)
    data = (samples * 32767).astype('<i2')
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def build_song(path, lead, bass=None, tempo=1.0, lead_wave='square'):
    beat = 0.18 / tempo
    lead_buf = np.concatenate(
        [_note(NOTE[n], b * beat, 0.20, lead_wave) for n, b in lead])
    if bass:
        bass_buf = np.concatenate(
            [_note(NOTE[n] / 2 if NOTE[n] else 0, b * beat, 0.16, 'saw')
             for n, b in bass])
        if len(bass_buf) < len(lead_buf):
            reps = int(np.ceil(len(lead_buf) / len(bass_buf)))
            bass_buf = np.tile(bass_buf, reps)
        mix = lead_buf + bass_buf[:len(lead_buf)]
    else:
        mix = lead_buf
    _write_wav(path, mix)


def build_sfx(path, segs):
    buf = np.concatenate([_note(f, d, v, w) for f, d, v, w in segs])
    _write_wav(path, buf)


def build_audio():
    build_song(os.path.join(ASSETS, 'm_day.wav'),
               lead=[('C4', 2), ('E4', 1), ('G4', 1), ('A4', 2), ('G4', 1),
                     ('E4', 1), ('F4', 2), ('E4', 1), ('D4', 1), ('C4', 2),
                     ('R', 1), ('G4', 1), ('A4', 2), ('C5', 1), ('A4', 1),
                     ('G4', 2), ('E4', 2)],
               bass=[('C3', 2), ('G3', 2), ('A3', 2), ('F3', 2)], tempo=1.0)
    build_song(os.path.join(ASSETS, 'm_night.wav'),
               lead=[('A3', 2), ('R', 1), ('A3', 1), ('C4', 1), ('B3', 1),
                     ('A3', 2), ('E4', 2), ('R', 1), ('D4', 1), ('C4', 1),
                     ('A3', 2), ('F3', 2), ('G3', 2), ('A3', 4)],
               bass=[('A3', 2), ('A3', 2), ('F3', 2), ('G3', 2)],
               tempo=1.15, lead_wave='saw')
    build_song(os.path.join(ASSETS, 'm_boss.wav'),
               lead=[('E5', 1), ('E5', 1), ('R', 1), ('E5', 1), ('C5', 1),
                     ('E5', 2), ('G5', 2), ('R', 1), ('C5', 2), ('G4', 2),
                     ('A5', 1), ('G5', 1), ('E5', 2), ('D5', 1), ('C5', 1),
                     ('E5', 2)],
               bass=[('E3', 1), ('E3', 1), ('C3', 1), ('G3', 1),
                     ('A3', 1), ('G3', 1), ('E3', 1), ('C3', 1)],
               tempo=1.5)
    build_song(os.path.join(ASSETS, 'm_secret.wav'),
               lead=[('A4', 2), ('C5', 1), ('B4', 1), ('E4', 2), ('A4', 1),
                     ('G4', 1), ('Eb4', 2), ('R', 1), ('F4', 1), ('Ab4', 2),
                     ('G4', 1), ('E4', 1), ('A4', 4)],
               bass=[('A3', 2), ('E3', 2), ('F3', 2), ('E3', 2)],
               tempo=0.8, lead_wave='sine')
    build_song(os.path.join(ASSETS, 'm_victory.wav'),
               lead=[('C5', 1), ('E5', 1), ('G5', 1), ('C5', 1), ('E5', 2),
                     ('G5', 3), ('A5', 1), ('G5', 1), ('E5', 1), ('C5', 3)],
               tempo=1.2)
    # SFX
    build_sfx(os.path.join(ASSETS, 's_carbine.wav'),
              [(1200, 0.03, 0.22, 'square'), (700, 0.04, 0.18, 'saw')])
    build_sfx(os.path.join(ASSETS, 's_pistol.wav'),
              [(900, 0.04, 0.22, 'square'), (500, 0.04, 0.16, 'saw')])
    build_sfx(os.path.join(ASSETS, 's_shotgun.wav'),
              [(300, 0.08, 0.30, 'saw'), (160, 0.08, 0.22, 'square')])
    build_sfx(os.path.join(ASSETS, 's_bow.wav'),
              [(700, 0.05, 0.18, 'sine'), (1000, 0.05, 0.15, 'sine')])
    build_sfx(os.path.join(ASSETS, 's_slash.wav'),
              [(880, 0.05, 0.2, 'sine'), (520, 0.06, 0.17, 'sine')])
    build_sfx(os.path.join(ASSETS, 's_hit.wav'),
              [(220, 0.08, 0.25, 'square'), (140, 0.06, 0.2, 'square')])
    build_sfx(os.path.join(ASSETS, 's_hurt.wav'),
              [(170, 0.14, 0.3, 'square'), (90, 0.1, 0.24, 'saw')])
    build_sfx(os.path.join(ASSETS, 's_pickup.wav'),
              [(660, 0.05, 0.2, 'sine'), (990, 0.07, 0.2, 'sine')])
    build_sfx(os.path.join(ASSETS, 's_boss.wav'),
              [(110, 0.18, 0.35, 'square'), (70, 0.16, 0.3, 'saw')])
    build_sfx(os.path.join(ASSETS, 's_ad.wav'),
              [(1500, 0.04, 0.2, 'square'), (1900, 0.05, 0.18, 'square'),
               (1200, 0.05, 0.16, 'saw')])
    build_sfx(os.path.join(ASSETS, 's_explode.wav'),
              [(200, 0.1, 0.3, 'saw'), (90, 0.16, 0.28, 'square')])


# ============================================================================
# APP
# ============================================================================
app = Ursina(title='Soulite Carbine', borderless=False, fullscreen=False,
             development_mode=False, vsync=not HEADLESS)
window.color = C(120, 170, 210)
window.fps_counter.enabled = False
window.exit_button.visible = False

build_textures()
build_audio()

from ursina import Audio, application
application.asset_folder = Path(HERE)

MUTED = [HEADLESS]


class Jukebox:
    def __init__(self):
        self.cur = None
        self.audio = None

    def play(self, name):
        if name == self.cur:
            return
        self.cur = name
        if self.audio:
            try:
                self.audio.stop()
                destroy(self.audio)
            except Exception:
                pass
            self.audio = None
        if MUTED[0]:
            return
        try:
            self.audio = Audio(f'assets3d/m_{name}', loop=True,
                               autoplay=True, volume=0.5)
        except Exception:
            self.audio = None

    def set_mute(self, m):
        if self.audio:
            self.audio.volume = 0 if m else 0.5


JUKE = Jukebox()


def sfx(name, vol=0.6):
    if MUTED[0]:
        return
    try:
        a = Audio(f'assets3d/s_{name}', autoplay=True, loop=False, volume=vol)
        invoke(lambda: destroy(a) if a else None, delay=1.4)
    except Exception:
        pass


# ============================================================================
# WORLD  --  the campsite arena
# ============================================================================
ARENA = 34.0                 # half-extent of the play field
SOLIDS = []                  # list of (x, z, radius) blocking cylinders
CLOCK = [0.0]                # running game-time accumulator (for animations)
DAY_SKY = C(120, 170, 210)
NIGHT_SKY = C(14, 16, 34)
GROUND = None
FIRE_PARTS = []


def add_solid(x, z, r):
    SOLIDS.append((x, z, r))


def circle_blocked(x, z, r, ignore=None):
    for (sx, sz, sr) in SOLIDS:
        if ignore is not None and (sx, sz, sr) == ignore:
            continue
        if (x - sx) ** 2 + (z - sz) ** 2 < (r + sr) ** 2:
            return True
    return False


def segment_blocked(x1, z1, x2, z2, r=0.18):
    dist = math.hypot(x2 - x1, z2 - z1)
    steps = max(1, int(math.ceil(dist / 0.35)))
    for i in range(1, steps + 1):
        t = i / steps
        px = x1 + (x2 - x1) * t
        pz = z1 + (z2 - z1) * t
        if circle_blocked(px, pz, r):
            return Vec3(px, 0, pz)
    return None


def build_world():
    global GROUND
    # ground
    GROUND = Entity(model='plane', scale=ARENA * 2 + 8, texture=TEX['grass'],
                    texture_scale=(28, 28), collider=None, y=0)
    # a worn dirt clearing around the campfire
    Entity(model='cube', scale=(16, 0.06, 16), texture=TEX['path'],
           texture_scale=(6, 6), y=0.02, color=C(180, 165, 130))

    # perimeter tree line + rocks (visual + collision)
    rng = random.Random(7)
    for _ in range(46):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(ARENA - 5, ARENA + 2)
        x, z = math.cos(ang) * rad, math.sin(ang) * rad
        make_tree(x, z, rng)
    for _ in range(18):
        x = rng.uniform(-ARENA + 4, ARENA - 4)
        z = rng.uniform(-ARENA + 4, ARENA - 4)
        if x * x + z * z < 90:
            continue
        make_rock(x, z, rng)

    build_campfire()
    make_tent(-6, -4, 'tent')
    make_tent(6, -5, 'tent2')
    make_watchtower(-9, 6)
    for (cx, cz) in [(4, 5), (-3, 7), (8, 2)]:
        make_crate(cx, cz)
    # a ring of defensive barricades with gaps
    for i in range(12):
        ang = i / 12 * math.tau
        if i % 4 == 0:
            continue                       # leave gaps to funnel enemies
        x, z = math.cos(ang) * 12, math.sin(ang) * 12
        make_barricade(x, z, math.degrees(ang) + 90)

    make_sushi_shrine()


def make_tree(x, z, rng):
    h = rng.uniform(3.2, 5.0)
    Entity(model='cube', texture=TEX['bark'], position=(x, h / 2, z),
           scale=(0.7, h, 0.7), color=color.white)
    Entity(model='sphere', texture=TEX['leaf'], position=(x, h + 0.4, z),
           scale=rng.uniform(2.4, 3.4), color=C(90, 150, 80))
    add_solid(x, z, 0.9)


def make_rock(x, z, rng):
    s = rng.uniform(0.9, 1.8)
    Entity(model='sphere', texture=TEX['stone'], position=(x, s * 0.4, z),
           scale=(s * 1.4, s, s * 1.3), color=color.white)
    add_solid(x, z, s * 0.7)


def make_crate(x, z):
    Entity(model='cube', texture=TEX['plank'], position=(x, 0.55, z),
           scale=1.1, color=color.white)
    add_solid(x, z, 0.7)


def make_barricade(x, z, rot):
    Entity(model='cube', texture=TEX['wood'], position=(x, 0.7, z),
           scale=(2.6, 1.4, 0.5), rotation_y=rot, color=color.white)
    # angled stakes
    Entity(model='cube', texture=TEX['wood'], position=(x, 1.3, z),
           scale=(2.6, 0.18, 0.18), rotation_y=rot, color=C(120, 90, 60))
    add_solid(x, z, 1.1)


def make_tent(x, z, tex):
    Entity(model='cube', texture=TEX[tex], position=(x, 0.9, z),
           scale=(3.2, 1.8, 3.0), color=color.white)
    roof = Entity(model='cube', texture=TEX[tex], position=(x, 2.2, z),
                  scale=(3.6, 1.4, 3.4), rotation_x=45, color=C(220, 220, 220))
    roof.rotation_z = 0
    add_solid(x, z, 1.9)


def make_watchtower(x, z):
    for i, yy in enumerate((1.2, 3.4)):
        Entity(model='cube', texture=TEX['wood'], position=(x, yy, z),
               scale=(2.2, 0.3, 2.2), color=color.white)
    for dx in (-0.9, 0.9):
        for dz in (-0.9, 0.9):
            Entity(model='cube', texture=TEX['wood'],
                   position=(x + dx, 2.0, z + dz), scale=(0.25, 4.0, 0.25),
                   color=C(120, 88, 56))
    Entity(model='cube', texture=TEX['tent2'], position=(x, 4.6, z),
           scale=(2.6, 0.9, 2.6), rotation_x=30, color=color.white)
    add_solid(x, z, 1.5)


def build_campfire():
    Entity(model='cube', texture=TEX['stone'], position=(0, 0.15, 0),
           scale=(2.6, 0.3, 2.6), color=color.white)
    for i in range(8):
        ang = i / 8 * math.tau
        Entity(model='cube', texture=TEX['wood'],
               position=(math.cos(ang) * 0.9, 0.35, math.sin(ang) * 0.9),
               scale=(0.9, 0.3, 0.25), rotation_y=math.degrees(ang),
               color=C(90, 62, 40))
    for i in range(6):
        f = Entity(model='cube', texture=TEX['dirt'],
                   position=(random.uniform(-0.3, 0.3), 0.7 + i * 0.18,
                             random.uniform(-0.3, 0.3)),
                   scale=(0.6 - i * 0.06, 0.5, 0.6 - i * 0.06),
                   color=lerpc(C(255, 210, 60), C(230, 60, 20), i / 6))
        FIRE_PARTS.append(f)


SUSHI_SHRINE = {'ent': None, 'x': 0, 'z': 0, 'lit': False}


def make_sushi_shrine():
    """A hidden shrine tucked in a far corner. Interact to summon the secret
    boss Mochi & Shadow (tribute to The Quest for the Last Sushi Roll)."""
    x, z = -ARENA + 6, ARENA - 6
    base = Entity(model='cube', texture=TEX['darkstone'], position=(x, 0.4, z),
                  scale=(1.6, 0.8, 1.6), color=color.white)
    roll = Entity(model='cube', texture=TEX['sushi'], parent=base,
                  position=(0, 0.9, 0), scale=(0.5, 0.4, 0.5),
                  rotation_x=90, color=color.white)
    Entity(model='sphere', parent=base, position=(0, 1.4, 0), scale=0.9,
           color=C(255, 120, 90, 60))
    add_solid(x, z, 1.0)
    SUSHI_SHRINE.update({'ent': base, 'roll': roll, 'x': x, 'z': z})


# ============================================================================
# ANIMATED CHARACTER MODELS
# ============================================================================
def humanoid(parent, body_tex, skin=(230, 190, 150), scale=1.0):
    """Build a simple animated humanoid; returns dict of limbs for the update
    loop to animate (walk bob, arm swing)."""
    torso = Entity(model='cube', parent=parent, texture=body_tex,
                   position=(0, 1.05 * scale, 0),
                   scale=(0.7 * scale, 0.9 * scale, 0.4 * scale))
    head = Entity(model='cube', parent=parent, texture=TEX['dirt'],
                  position=(0, 1.7 * scale, 0), scale=0.5 * scale,
                  color=C(*skin))
    la = Entity(model='cube', parent=parent, texture=body_tex,
                position=(-0.5 * scale, 1.1 * scale, 0),
                scale=(0.22 * scale, 0.8 * scale, 0.22 * scale))
    ra = Entity(model='cube', parent=parent, texture=body_tex,
                position=(0.5 * scale, 1.1 * scale, 0),
                scale=(0.22 * scale, 0.8 * scale, 0.22 * scale))
    ll = Entity(model='cube', parent=parent, texture=TEX['iron'],
                position=(-0.22 * scale, 0.4 * scale, 0),
                scale=(0.26 * scale, 0.8 * scale, 0.26 * scale))
    rl = Entity(model='cube', parent=parent, texture=TEX['iron'],
                position=(0.22 * scale, 0.4 * scale, 0),
                scale=(0.26 * scale, 0.8 * scale, 0.26 * scale))
    return {'torso': torso, 'head': head, 'la': la, 'ra': ra,
            'll': ll, 'rl': rl}


def animate_walk(limbs, t, moving, amp=1.0):
    swing = math.sin(t * 9) * (0.5 if moving else 0.05) * amp
    limbs['ll'].rotation_x = math.degrees(swing)
    limbs['rl'].rotation_x = -math.degrees(swing)
    limbs['la'].rotation_x = -math.degrees(swing) * 0.8
    limbs['ra'].rotation_x = math.degrees(swing) * 0.8
    limbs['torso'].y = limbs['torso'].scale_y * 0.5 + 0.6 + (
        abs(math.sin(t * 9)) * 0.05 if moving else 0)


# ============================================================================
# WEAPONS
# ============================================================================
WEAPONS = {
    'carbine':   {'name': 'Soulite Carbine', 'dmg': 12, 'cd': 0.16, 'range': 40,
                  'type': 'ranged', 'sfx': 'carbine', 'pspd': 45,
                  'col': (120, 220, 255), 'era': 'military'},
    'pistol':    {'name': 'Sidearm', 'dmg': 9, 'cd': 0.28, 'range': 30,
                  'type': 'ranged', 'sfx': 'pistol', 'pspd': 38,
                  'col': (255, 230, 120), 'era': 'military'},
    'shotgun':   {'name': 'Scattergun', 'dmg': 8, 'cd': 0.7, 'range': 16,
                  'type': 'spread', 'sfx': 'shotgun', 'pspd': 34, 'pellets': 6,
                  'col': (255, 170, 90), 'era': 'military'},
    'grenade':   {'name': 'Frag Launcher', 'dmg': 34, 'cd': 1.1, 'range': 26,
                  'type': 'lob', 'sfx': 'explode', 'pspd': 20, 'aoe': 4.5,
                  'col': (200, 120, 60), 'era': 'military'},
    'sword':     {'name': 'Broadsword', 'dmg': 22, 'cd': 0.42, 'range': 3.0,
                  'type': 'melee', 'sfx': 'slash', 'arc': 120,
                  'col': (220, 230, 240), 'era': 'medieval'},
    'spear':     {'name': 'War Spear', 'dmg': 18, 'cd': 0.5, 'range': 4.4,
                  'type': 'melee', 'sfx': 'slash', 'arc': 55,
                  'col': (200, 180, 150), 'era': 'medieval'},
    'warhammer': {'name': 'Warhammer', 'dmg': 40, 'cd': 0.9, 'range': 3.2,
                  'type': 'melee', 'sfx': 'hit', 'arc': 160, 'knock': 3.5,
                  'col': (170, 150, 120), 'era': 'medieval'},
    'bow':       {'name': 'Longbow', 'dmg': 20, 'cd': 0.55, 'range': 42,
                  'type': 'ranged', 'sfx': 'bow', 'pspd': 32,
                  'col': (150, 210, 150), 'era': 'medieval'},
}
WEAPON_ORDER = ['carbine', 'pistol', 'shotgun', 'grenade',
                'sword', 'spear', 'warhammer', 'bow']


def _dist3(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


class Projectile(Entity):
    def __init__(self, pos, direction, spd, dmg, col, friendly=True,
                 aoe=0.0, life=2.5, lob=False):
        super().__init__(model='sphere', color=C(*col), scale=0.28,
                         position=pos)
        self.dir = direction.normalized() if hasattr(direction, 'normalized') \
            else Vec3(direction).normalized()
        self.spd = spd
        self.dmg = dmg
        self.friendly = friendly
        self.aoe = aoe
        self.life = life
        self.lob = lob
        self.vy = 6.0 if lob else 0.0
        GAME.projectiles.append(self)

    def tick(self, dt):
        self.life -= dt
        prev = Vec3(self.position)
        self.position += self.dir * self.spd * dt
        hit_cover = segment_blocked(prev.x, prev.z, self.x, self.z, 0.18)
        if self.lob:
            self.vy -= 14 * dt
            self.y += self.vy * dt
            if self.y <= 0.3:
                self.detonate()
                return
        if hit_cover is not None:
            self.x, self.z = hit_cover.x, hit_cover.z
            if self.aoe > 0 or self.lob:
                self.detonate()
            else:
                burst(self.position, self.color)
                self._kill()
            return
        if self.life <= 0 or abs(self.x) > ARENA + 6 or abs(self.z) > ARENA + 6:
            self._kill()
            return
        if self.friendly:
            for e in list(GAME.enemies):
                if e.alive and _dist3(e, self) < 0.9 + e.hit_r:
                    if self.aoe > 0:
                        self.detonate()
                    else:
                        e.hurt(self.dmg)
                        burst(self.position, self.color)
                        self._kill()
                    return
        else:
            p = GAME.player
            if p and p.alive and (Vec3(self.x, 0, self.z) -
                                  Vec3(p.x, 0, p.z)).length() < 0.8:
                p.hurt(self.dmg)
                self._kill()
                return

    def detonate(self):
        burst(self.position, C(255, 170, 70), n=16)
        sfx('explode', 0.5)
        for e in list(GAME.enemies):
            if e.alive and _dist3(e, self) < self.aoe:
                e.hurt(self.dmg)
        self._kill()

    def _kill(self):
        if self in GAME.projectiles:
            GAME.projectiles.remove(self)
        destroy(self)


PARTICLES = []


def burst(pos, col, n=8):
    for _ in range(n):
        p = Entity(model='cube', color=col, scale=0.16, position=pos)
        p.vel = Vec3(random.uniform(-1, 1), random.uniform(0.4, 1.6),
                     random.uniform(-1, 1)) * random.uniform(2, 5)
        p.life = 0.5
        PARTICLES.append(p)


def tick_particles(dt):
    for p in list(PARTICLES):
        p.life -= dt
        p.position += p.vel * dt
        p.vel = Vec3(p.vel.x * 0.9, p.vel.y - 9 * dt, p.vel.z * 0.9)
        p.scale *= 0.9
        if p.life <= 0:
            PARTICLES.remove(p)
            destroy(p)


# ============================================================================
# PLAYER
# ============================================================================
class Player(Entity):
    def __init__(self):
        super().__init__(position=(0, 0, 10))
        self.limbs = humanoid(self, TEX['hero'], skin=(235, 195, 155))
        self.weapon_ent = Entity(model='cube', parent=self.limbs['ra'],
                                 position=(0, -0.5, 0.2),
                                 scale=(0.14, 0.7, 0.14),
                                 texture=TEX['metal'], color=color.white)
        self.max_hp = 120
        self.hp = 120
        self.speed = 7.0
        self.alive = True
        self.weapon = 'carbine'
        self.cooldown = 0.0
        self.walk_t = 0.0
        self.dash_cd = 0.0
        self.swing = 0.0
        self.face = 0.0
        self.set_weapon('carbine')

    def set_weapon(self, key):
        self.weapon = key
        w = WEAPONS[key]
        self.weapon_ent.color = C(*w['col'])
        if w['type'] == 'melee':
            self.weapon_ent.scale = (0.12, min(1.4, w['range'] * 0.35), 0.12)
        else:
            self.weapon_ent.scale = (0.16, 0.5, 0.16)

    def hurt(self, dmg):
        if not self.alive:
            return
        self.hp -= dmg
        sfx('hurt', 0.5)
        GAME.flash_hurt()
        for l in self.limbs.values():
            l.color = C(255, 120, 120)
        invoke(self._unflash, delay=0.12)
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            GAME.on_player_dead()

    def _unflash(self):
        self.limbs['torso'].color = color.white
        self.limbs['la'].color = color.white
        self.limbs['ra'].color = color.white
        self.limbs['head'].color = C(235, 195, 155)

    def attack(self):
        if self.cooldown > 0 or not self.alive:
            return
        w = WEAPONS[self.weapon]
        self.cooldown = w['cd']
        self.swing = 1.0
        sfx(w.get('sfx', 'hit'), 0.5)
        fwd = self._aim_dir()
        origin = Vec3(self.x, 1.1, self.z) + fwd * 1.0
        if w['type'] == 'melee':
            self._melee(w, fwd)
        elif w['type'] == 'spread':
            for _ in range(w.get('pellets', 5)):
                spread = Vec3(fwd.x + random.uniform(-0.25, 0.25), 0,
                              fwd.z + random.uniform(-0.25, 0.25)).normalized()
                Projectile(origin, spread, w['pspd'], w['dmg'], w['col'])
        elif w['type'] == 'lob':
            Projectile(origin, fwd, w['pspd'], w['dmg'], w['col'],
                       aoe=w.get('aoe', 4), lob=True, life=3)
        else:
            Projectile(origin, fwd, w['pspd'], w['dmg'], w['col'])

    def _aim_dir(self):
        d = Vec3(math.sin(math.radians(self.face)), 0,
                 math.cos(math.radians(self.face)))
        return d.normalized()

    def _melee(self, w, fwd):
        for e in list(GAME.enemies):
            if not e.alive:
                continue
            to = Vec3(e.x - self.x, 0, e.z - self.z)
            dist = to.length()
            if dist > w['range'] + e.hit_r:
                continue
            ang = math.degrees(math.acos(clamp(
                fwd.normalized().dot(to.normalized()), -1, 1)))
            if ang <= w.get('arc', 120) / 2:
                e.hurt(w['dmg'])
                burst(Vec3(e.x, 1, e.z), C(*w['col']))
                if w.get('knock'):
                    kd = to.normalized() * w['knock']
                    e.knockback(kd)

    def tick(self, dt):
        if not self.alive:
            return
        self.cooldown = max(0, self.cooldown - dt)
        self.dash_cd = max(0, self.dash_cd - dt)
        self.swing = max(0, self.swing - dt * 4)

        # movement relative to camera yaw
        ix = held_keys['d'] - held_keys['a']
        iz = held_keys['w'] - held_keys['s']
        move = Vec3(0, 0, 0)
        if ix or iz:
            yaw = math.radians(CAMERA.yaw)
            fwd = Vec3(math.sin(yaw), 0, math.cos(yaw))
            right = Vec3(math.cos(yaw), 0, -math.sin(yaw))
            move = (fwd * iz + right * ix).normalized()
            self.face = math.degrees(math.atan2(move.x, move.z))

        spd = self.speed
        if held_keys['shift'] and self.dash_cd <= 0 and (ix or iz):
            spd *= 2.6
            self.dash_cd = 0.9
        nx = self.x + move.x * spd * dt
        nz = self.z + move.z * spd * dt
        if not circle_blocked(nx, self.z, 0.4):
            self.x = clamp(nx, -ARENA, ARENA)
        if not circle_blocked(self.x, nz, 0.4):
            self.z = clamp(nz, -ARENA, ARENA)

        moving = bool(ix or iz)
        self.walk_t += dt if moving else 0
        animate_walk(self.limbs, self.walk_t, moving)

        # body faces camera in first/shoulder, move-dir otherwise
        if CAMERA.mode in ('first', 'shoulder'):
            self.rotation_y = CAMERA.yaw
            self.face = CAMERA.yaw
        else:
            self.rotation_y = lerp(self.rotation_y, self.face, min(1, dt * 12))

        # weapon swing animation
        self.limbs['ra'].rotation_x = -70 * self.swing


# ============================================================================
# CAMERA MANAGER  --  four switchable angles
# ============================================================================
class CameraRig:
    MODES = ['follow', 'shoulder', 'topdown', 'first']
    LABEL = {'follow': 'Third-Person', 'shoulder': 'Over-Shoulder',
             'topdown': 'Top-Down', 'first': 'First-Person'}

    def __init__(self):
        self.mode = 'follow'
        self.yaw = 0.0
        self.pitch = 14.0
        self.sens = 40.0

    def cycle(self):
        i = (self.MODES.index(self.mode) + 1) % len(self.MODES)
        self.mode = self.MODES[i]

    def _aim(self, pos, focus):
        """Point the camera from pos at focus with zero roll (look_at can flip
        the up-vector, so we set Euler rotation directly)."""
        camera.position = pos
        dx, dy, dz = focus[0] - pos[0], focus[1] - pos[1], focus[2] - pos[2]
        L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        dx, dy, dz = dx / L, dy / L, dz / L
        camera.rotation = Vec3(math.degrees(math.asin(clamp(-dy, -1, 1))),
                               math.degrees(math.atan2(dx, dz)), 0)

    def update(self, dt, target):
        if not HEADLESS and mouse.locked:
            self.yaw += mouse.velocity[0] * self.sens
            self.pitch = clamp(self.pitch - mouse.velocity[1] * self.sens,
                               -20, 60)
        tp = Vec3(target.x, target.y, target.z)
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        back = Vec3(-math.sin(yaw) * math.cos(pitch),
                    math.sin(pitch),
                    -math.cos(yaw) * math.cos(pitch))
        if self.mode == 'follow':
            focus = tp + Vec3(0, 1.5, 0)
            self._aim(focus + back * 10.0, focus)
            camera.fov = 78
        elif self.mode == 'shoulder':
            right = Vec3(math.cos(yaw), 0, -math.sin(yaw))
            focus = tp + Vec3(0, 1.6, 0) + right * 0.6
            fwd = Vec3(math.sin(yaw), -math.sin(pitch), math.cos(yaw))
            self._aim(focus + back * 4.2 + right * 0.5, focus + fwd * 8)
            camera.fov = 74
        elif self.mode == 'topdown':
            camera.position = tp + Vec3(0, 26, 0.001)
            camera.rotation = Vec3(90, self.yaw, 0)
            camera.fov = 55
        else:  # first person
            eye = tp + Vec3(0, 1.65, 0)
            fwd = Vec3(math.sin(yaw) * math.cos(pitch), -math.sin(pitch),
                       math.cos(yaw) * math.cos(pitch))
            self._aim(eye, eye + fwd * 6)
            camera.fov = 92


CAMERA = CameraRig()


# ============================================================================
# ENEMIES
# ============================================================================
ENEMY_DEFS = {
    'husk':   {'name': 'Husk', 'hp': 34, 'dmg': 8, 'spd': 2.4, 'tex': 'husk',
               'skin': (120, 140, 100), 'scale': 1.0, 'range': 1.6},
    'wolf':   {'name': 'Dire Wolf', 'hp': 24, 'dmg': 7, 'spd': 4.6,
               'tex': 'wolf', 'skin': (90, 86, 90), 'scale': 0.8, 'range': 1.5,
               'beast': True},
    'bandit': {'name': 'Bandit', 'hp': 40, 'dmg': 10, 'spd': 3.0,
               'tex': 'bandit', 'skin': (200, 170, 130), 'scale': 1.0,
               'range': 22, 'ranged': True},
    'wraith': {'name': 'Wraith', 'hp': 30, 'dmg': 12, 'spd': 3.6,
               'tex': 'wraith', 'skin': (200, 230, 240), 'scale': 1.0,
               'range': 1.8, 'ghost': True},
}


class Enemy(Entity):
    def __init__(self, etype, pos):
        super().__init__(position=pos)
        d = ENEMY_DEFS[etype]
        self.etype = etype
        self.defn = d
        self.hp = d['hp']
        self.max_hp = d['hp']
        self.dmg = d['dmg']
        self.spd = d['spd']
        self.rng = d['range']
        self.ranged = d.get('ranged', False)
        self.hit_r = 0.5 * d['scale']
        self.alive = True
        self.atk_cd = 0.0
        self.walk_t = random.uniform(0, 5)
        self.kb = Vec3(0, 0, 0)
        if d.get('beast'):
            self.limbs = self._beast(d)
        else:
            self.limbs = humanoid(self, TEX[d['tex']], d['skin'], d['scale'])
        GAME.enemies.append(self)

    def _beast(self, d):
        body = Entity(model='cube', parent=self, texture=TEX[d['tex']],
                      position=(0, 0.6, 0), scale=(0.6, 0.5, 1.2))
        head = Entity(model='cube', parent=self, texture=TEX[d['tex']],
                      position=(0, 0.8, 0.7), scale=0.5, color=C(*d['skin']))
        legs = [Entity(model='cube', parent=self, texture=TEX['iron'],
                       position=(dx, 0.3, dz), scale=(0.16, 0.6, 0.16))
                for dx in (-0.22, 0.22) for dz in (-0.4, 0.5)]
        return {'torso': body, 'head': head, 'la': legs[0], 'ra': legs[1],
                'll': legs[2], 'rl': legs[3]}

    def knockback(self, v):
        self.kb += v

    def hurt(self, dmg):
        if not self.alive:
            return
        self.hp -= dmg
        sfx('hit', 0.35)
        self.limbs['torso'].color = C(255, 140, 140)
        invoke(lambda: setattr(self.limbs['torso'], 'color', color.white),
               delay=0.1)
        if self.hp <= 0:
            self.die()

    def die(self):
        self.alive = False
        burst(Vec3(self.x, 0.8, self.z), C(*self.defn['skin']), n=10)
        GAME.on_enemy_killed(self)
        if self in GAME.enemies:
            GAME.enemies.remove(self)
        destroy(self)

    def target_point(self):
        p = GAME.player
        # attack the player if close, else march on the campfire
        if p and p.alive and (Vec3(self.x, 0, self.z) -
                              Vec3(p.x, 0, p.z)).length() < 16:
            return Vec3(p.x, 0, p.z)
        return Vec3(0, 0, 0)

    def tick(self, dt):
        if not self.alive:
            return
        self.atk_cd = max(0, self.atk_cd - dt)
        if self.kb.length() > 0.01:
            self.x += self.kb.x * dt
            self.z += self.kb.z * dt
            self.kb *= 0.85
        tgt = self.target_point()
        to = Vec3(tgt.x - self.x, 0, tgt.z - self.z)
        dist = to.length()
        p = GAME.player
        pdist = (Vec3(self.x, 0, self.z) - Vec3(p.x, 0, p.z)).length() \
            if p else 99

        in_range = pdist <= self.rng if (self.ranged or dist < 2) else False
        moving = True
        if self.ranged:
            if pdist > self.rng * 0.7:
                self._step(to, dt)
            else:
                moving = False
            if pdist <= self.rng and self.atk_cd <= 0 and p and p.alive:
                self.atk_cd = 1.4
                d = Vec3(p.x - self.x, 0, p.z - self.z).normalized()
                Projectile(Vec3(self.x, 1.1, self.z), d, 20, self.dmg,
                           (210, 120, 90), friendly=False)
        else:
            if dist > 1.2 or pdist > self.rng:
                self._step(to, dt)
            else:
                moving = False
            if p and p.alive and pdist <= self.rng and self.atk_cd <= 0:
                self.atk_cd = 1.0
                p.hurt(self.dmg)
                self._lunge(to)

        self.walk_t += dt if moving else dt * 0.2
        animate_walk(self.limbs, self.walk_t, moving,
                     amp=1.6 if self.defn.get('beast') else 1.0)
        if dist > 0.1:
            self.rotation_y = lerp(self.rotation_y,
                                   math.degrees(math.atan2(to.x, to.z)),
                                   min(1, dt * 8))
        if self.defn.get('ghost'):
            self.y = math.sin(self.walk_t * 3) * 0.15 + 0.1

    def _step(self, to, dt):
        d = to.normalized()
        nx = self.x + d.x * self.spd * dt
        nz = self.z + d.z * self.spd * dt
        if not circle_blocked(nx, self.z, self.hit_r,):
            self.x = clamp(nx, -ARENA, ARENA)
        if not circle_blocked(self.x, nz, self.hit_r):
            self.z = clamp(nz, -ARENA, ARENA)

    def _lunge(self, to):
        # quick forward hop on attack (manual, frame-safe)
        d = to.normalized()
        self.limbs['ra'].rotation_x = -60
        invoke(lambda: setattr(self.limbs['ra'], 'rotation_x', 0), delay=0.12)


# ============================================================================
# BOSSES
# ============================================================================
class Boss(Entity):
    def __init__(self, name, hp, pos):
        super().__init__(position=pos)
        self.boss_name = name
        self.hp = hp
        self.max_hp = hp
        self.alive = True
        self.hit_r = 1.6
        self.atk_cd = 2.0
        self.t = 0.0
        self.phase = 0
        GAME.enemies.append(self)
        GAME.boss = self

    def hurt(self, dmg):
        if not self.alive:
            return
        self.hp -= dmg
        sfx('hit', 0.4)
        if self.hp <= 0:
            self.die()

    def die(self):
        self.alive = False
        for _ in range(30):
            burst(Vec3(self.x + random.uniform(-2, 2), random.uniform(0.5, 3),
                       self.z + random.uniform(-2, 2)), C(255, 200, 80), n=3)
        if self in GAME.enemies:
            GAME.enemies.remove(self)
        GAME.on_boss_killed(self)
        destroy(self)

    def _approach(self, dt, spd, stop=4.0):
        p = GAME.player
        if not p:
            return 99
        to = Vec3(p.x - self.x, 0, p.z - self.z)
        dist = to.length()
        if dist > stop:
            d = to.normalized()
            nx, nz = self.x + d.x * spd * dt, self.z + d.z * spd * dt
            if not circle_blocked(nx, self.z, self.hit_r):
                self.x = clamp(nx, -ARENA, ARENA)
            if not circle_blocked(self.x, nz, self.hit_r):
                self.z = clamp(nz, -ARENA, ARENA)
        if dist > 0.1:
            self.rotation_y = lerp(self.rotation_y,
                                   math.degrees(math.atan2(to.x, to.z)),
                                   min(1, dt * 5))
        return dist


class Claymonster(Boss):
    """A golem built entirely out of clay pots. Hurls pots, slams the ground."""
    def __init__(self, pos):
        super().__init__('CLAYMONSTER', 520, pos)
        self.hit_r = 2.2
        self.pots = []
        # body = stack of pots
        for i, (yy, s) in enumerate([(0.9, 2.0), (2.4, 1.7), (3.6, 1.3)]):
            p = Entity(model='sphere', parent=self, texture=TEX['clay'],
                       position=(0, yy, 0), scale=(s, 1.3, s),
                       color=color.white)
            self.pots.append(p)
        self.head = Entity(model='cube', parent=self, texture=TEX['clay'],
                           position=(0, 4.6, 0), scale=1.1, color=C(150, 90, 60))
        for dx in (-1.4, 1.4):
            Entity(model='sphere', parent=self, texture=TEX['clay'],
                   position=(dx, 2.6, 0), scale=(0.6, 1.8, 0.6),
                   rotation_z=20 * (1 if dx > 0 else -1), color=color.white)

    def tick(self, dt):
        if not self.alive:
            return
        self.t += dt
        self.atk_cd -= dt
        dist = self._approach(dt, 2.2, stop=6)
        for i, p in enumerate(self.pots):
            p.rotation_y = math.sin(self.t * 2 + i) * 8
        if self.atk_cd <= 0:
            p = GAME.player
            if dist < 7:
                self._slam()
            elif p:
                d = Vec3(p.x - self.x, 0, p.z - self.z).normalized()
                Projectile(Vec3(self.x, 3.0, self.z), d, 22, 16,
                           (178, 108, 74), friendly=False, life=3)
                sfx('boss', 0.4)
            self.atk_cd = 2.4

    def _slam(self):
        sfx('boss', 0.6)
        shock(Vec3(self.x, 0.2, self.z), C(200, 150, 100))
        p = GAME.player
        if p and p.alive and (Vec3(self.x, 0, self.z) -
                              Vec3(p.x, 0, p.z)).length() < 7:
            p.hurt(24)


class MrInternet(Boss):
    """A smug influencer who fires ADS about your games and spawns pop-ups."""
    def __init__(self, pos):
        super().__init__('MR INTERNET', 480, pos)
        self.hit_r = 1.5
        self.body = Entity(model='cube', parent=self, texture=TEX['screen'],
                           position=(0, 1.6, 0), scale=(1.6, 2.2, 0.8),
                           color=color.white)
        self.head = Entity(model='cube', parent=self, texture=TEX['screen'],
                           position=(0, 3.2, 0), scale=1.2, color=C(120, 200, 255))
        self.limbs = humanoid(Entity(parent=self), TEX['screen'],
                              (120, 200, 255), 0.9)
        self.spawn_cd = 5.0

    def tick(self, dt):
        if not self.alive:
            return
        self.t += dt
        self.atk_cd -= dt
        self.spawn_cd -= dt
        dist = self._approach(dt, 3.2, stop=14)   # keeps distance, ranged
        self.body.y = 1.6 + math.sin(self.t * 4) * 0.1
        if self.atk_cd <= 0:
            p = GAME.player
            if p:
                # fire a spray of "ads"
                for off in (-0.2, 0, 0.2):
                    base = Vec3(p.x - self.x, 0, p.z - self.z).normalized()
                    d = Vec3(base.x + off, 0, base.z + off * 0.5).normalized()
                    Projectile(Vec3(self.x, 2.4, self.z), d, 30, 11,
                               (255, 90, 200), friendly=False, life=3)
                sfx('ad', 0.5)
            self.atk_cd = 1.2
        if self.spawn_cd <= 0:
            self.spawn_cd = 6.0
            for _ in range(2):
                ang = random.uniform(0, math.tau)
                Enemy('wraith', Vec3(self.x + math.cos(ang) * 3, 0,
                                     self.z + math.sin(ang) * 3))


class MochiShadow(Boss):
    """SECRET boss pair, hard to find -- summoned at the hidden Sushi Shrine.
    A tribute to 'The Quest for the Last Sushi Roll'.  Mochi is a bouncing
    tank; Shadow is a fast phantom that blinks toward you."""
    def __init__(self, pos):
        super().__init__('MOCHI & SHADOW', 620, pos)
        self.hit_r = 1.4
        self.mochi = Entity(model='sphere', parent=self, texture=TEX['mochi'],
                            position=(-1.0, 1.0, 0), scale=1.8, color=color.white)
        self.face = Entity(model='cube', parent=self.mochi, position=(0, 0, 0.5),
                           scale=(0.5, 0.3, 0.1), color=C(60, 40, 40))
        self.shadow = Entity(model='sphere', parent=self, texture=TEX['shadow'],
                             position=(1.4, 1.4, 0), scale=1.2,
                             color=C(60, 55, 90, 220))
        self.blink_cd = 3.0

    def tick(self, dt):
        if not self.alive:
            return
        self.t += dt
        self.atk_cd -= dt
        self.blink_cd -= dt
        dist = self._approach(dt, 3.4, stop=3.5)
        # Mochi bounce
        self.mochi.y = 1.0 + abs(math.sin(self.t * 4)) * 0.6
        # Shadow orbit
        self.shadow.x = math.cos(self.t * 3) * 1.6
        self.shadow.z = math.sin(self.t * 3) * 1.6
        p = GAME.player
        if self.atk_cd <= 0 and p:
            if dist < 4:
                if p.alive:
                    p.hurt(18)
                shock(Vec3(self.x, 0.2, self.z), C(255, 150, 180))
            else:
                d = Vec3(p.x - self.x, 0, p.z - self.z).normalized()
                Projectile(Vec3(self.x, 1.6, self.z), d, 26, 14,
                           (255, 180, 200), friendly=False, life=3)
            sfx('boss', 0.4)
            self.atk_cd = 1.6
        if self.blink_cd <= 0 and p:   # Shadow teleports the pair closer
            self.blink_cd = 4.0
            ang = random.uniform(0, math.tau)
            self.x = clamp(p.x + math.cos(ang) * 5, -ARENA, ARENA)
            self.z = clamp(p.z + math.sin(ang) * 5, -ARENA, ARENA)
            burst(Vec3(self.x, 1.4, self.z), C(120, 100, 200), n=14)


def shock(pos, col, n=20, speed=8.0):
    for i in range(n):
        ang = i / n * math.tau
        p = Entity(model='cube', color=col, scale=0.3, position=pos)
        p.vel = Vec3(math.cos(ang), 0.1, math.sin(ang)) * speed
        p.life = 0.4
        PARTICLES.append(p)


# ============================================================================
# GAME  --  day/night survival loop, waves, HUD
# ============================================================================
DAY_LEN = 14.0        # seconds of daytime prep
NIGHT_LEN = 55.0      # max seconds of night if enemies linger
WIN_DAY = 5


NIGHT_PLAN = {
    1: {'spawn': [('husk', 6), ('wolf', 2)]},
    2: {'spawn': [('husk', 7), ('wolf', 4), ('bandit', 2)]},
    3: {'boss': 'clay', 'spawn': [('husk', 4)]},
    4: {'spawn': [('husk', 6), ('wolf', 5), ('bandit', 3), ('wraith', 3)]},
    5: {'boss': 'internet', 'spawn': [('wraith', 3)]},
}


class Game:
    def __init__(self):
        self.player = None
        self.enemies = []
        self.projectiles = []
        self.boss = None
        self.state = 'menu'       # menu, day, night, win, dead
        self.day = 1
        self.timer = 0.0
        self.phase = 'day'
        self.spawn_queue = []
        self.spawn_t = 0.0
        self.kills = 0
        self.secret_done = False
        self.paused = False
        self._build_hud()

    # ---- HUD ----
    def _build_hud(self):
        self.crosshair = Entity(parent=camera.ui, model='quad', scale=0.008,
                                color=C(255, 255, 255, 180))
        self.hp_bg = Entity(parent=camera.ui, model='quad',
                            scale=(0.42, 0.03), position=(-0.56, -0.42),
                            color=C(30, 0, 0, 200))
        self.hp_bar = Entity(parent=camera.ui, model='quad',
                             scale=(0.42, 0.03), position=(-0.56, -0.42),
                             color=C(210, 40, 40), origin=(-0.5, 0))
        self.hp_bar.x = -0.77
        self.info = Text('', parent=camera.ui, position=(-0.86, 0.46),
                         scale=0.9, color=color.white)
        self.weap = Text('', parent=camera.ui, position=(-0.86, -0.46),
                         scale=0.9, color=C(200, 230, 255))
        self.cam_lbl = Text('', parent=camera.ui, position=(0.55, -0.46),
                            scale=0.8, color=C(200, 200, 200))
        self.banner = Text('', parent=camera.ui, origin=(0, 0),
                           position=(0, 0.28), scale=1.8, color=color.yellow)
        self.boss_bg = Entity(parent=camera.ui, model='quad',
                              scale=(0.7, 0.025), position=(0, 0.44),
                              color=C(20, 20, 20, 200), enabled=False)
        self.boss_bar = Entity(parent=camera.ui, model='quad',
                               scale=(0.7, 0.025), position=(0, 0.44),
                               color=C(200, 40, 160), origin=(-0.5, 0),
                               enabled=False)
        self.boss_bar.x = -0.35
        self.boss_lbl = Text('', parent=camera.ui, origin=(0, 0),
                             position=(0, 0.47), scale=0.9,
                             color=C(255, 180, 220), enabled=False)
        self.hint = Text('', parent=camera.ui, origin=(0, 0),
                         position=(0, -0.34), scale=0.8, color=C(220, 220, 160))

    def flash_hurt(self):
        f = Entity(parent=camera.ui, model='quad', scale=(2, 2),
                   color=C(200, 0, 0, 90), z=1)
        invoke(lambda: destroy(f), delay=0.12)

    # ---- lifecycle ----
    def start(self):
        self.state = 'day'
        self.phase = 'day'
        self.day = 1
        self.timer = DAY_LEN
        self.player = Player()
        if not HEADLESS:
            mouse.locked = True
        self.banner_msg('DAY 1  -  Prepare your defenses!', 2.5)
        JUKE.play('day')

    def banner_msg(self, msg, dur=2.0):
        self.banner.text = msg
        invoke(lambda: setattr(self.banner, 'text', ''), delay=dur)

    def begin_night(self):
        if self.state == 'dead' or not self.player or not self.player.alive:
            return
        self.phase = 'night'
        self.state = 'night'
        self.timer = NIGHT_LEN
        plan = NIGHT_PLAN.get(self.day, {'spawn': [('husk', 8), ('wolf', 6)]})
        self.spawn_queue = []
        for etype, n in plan.get('spawn', []):
            self.spawn_queue += [etype] * n
        random.shuffle(self.spawn_queue)
        self.spawn_t = 0.0
        boss = plan.get('boss')
        if boss == 'clay':
            self.banner_msg('NIGHT 3  -  The CLAYMONSTER rises!', 3)
            Claymonster(self._edge_point())
            JUKE.play('boss')
        elif boss == 'internet':
            self.banner_msg('NIGHT 5  -  MR INTERNET logs on!', 3)
            MrInternet(self._edge_point())
            JUKE.play('boss')
        else:
            self.banner_msg(f'NIGHT {self.day}  -  Survive!', 2.5)
            JUKE.play('night')

    def begin_day(self):
        if self.state == 'dead' or not self.player or not self.player.alive:
            return
        self.day += 1
        if self.day > WIN_DAY:
            self.win()
            return
        self.phase = 'day'
        self.state = 'day'
        self.timer = DAY_LEN
        self.boss = None
        self.banner_msg(f'DAY {self.day}  -  Dawn breaks. Rebuild!', 2.5)
        JUKE.play('day')

    def _edge_point(self):
        ang = random.uniform(0, math.tau)
        return Vec3(math.cos(ang) * (ARENA - 3), 0, math.sin(ang) * (ARENA - 3))

    def spawn_secret(self):
        if self.secret_done or self.boss:
            return
        self.secret_done = True
        SUSHI_SHRINE['lit'] = True
        if SUSHI_SHRINE.get('roll'):
            SUSHI_SHRINE['roll'].color = C(255, 220, 120)
        self.banner_msg('The Shrine glows... MOCHI & SHADOW awaken!', 3)
        MochiShadow(Vec3(SUSHI_SHRINE['x'] + 4, 0, SUSHI_SHRINE['z'] - 4))
        JUKE.play('secret')

    # ---- events ----
    def on_enemy_killed(self, e):
        self.kills += 1

    def on_boss_killed(self, b):
        self.boss = None
        self.banner_msg(f'{b.boss_name} defeated!', 3)
        sfx('explode', 0.6)
        if isinstance(b, MochiShadow):
            JUKE.play('night' if self.phase == 'night' else 'day')

    def on_player_dead(self):
        if self.state == 'dead':
            return
        self.state = 'dead'
        self.banner.text = 'YOU FELL AT THE CAMP  -  press R to restart'
        if not HEADLESS:
            mouse.locked = False
        JUKE.play('night')

    def win(self):
        self.state = 'win'
        self.banner.text = 'YOU SURVIVED!  The wilds are yours. (R to replay)'
        if not HEADLESS:
            mouse.locked = False
        JUKE.play('victory')

    def restart(self):
        for e in list(self.enemies):
            destroy(e)
        for p in list(self.projectiles):
            destroy(p)
        self.enemies.clear()
        self.projectiles.clear()
        if self.player:
            destroy(self.player)
        self.boss = None
        self.kills = 0
        self.secret_done = False
        SUSHI_SHRINE['lit'] = False
        self.start()

    # ---- interaction ----
    def interact(self):
        p = self.player
        if not p:
            return
        d = math.hypot(p.x - SUSHI_SHRINE['x'], p.z - SUSHI_SHRINE['z'])
        if d < 3 and not SUSHI_SHRINE['lit']:
            self.spawn_secret()

    # ---- main update ----
    def update(self, dt):
        # animate campfire + shrine glow regardless of state
        CLOCK[0] += dt
        for i, f in enumerate(FIRE_PARTS):
            f.scale_x = (0.6 - i * 0.06) * (1 + math.sin(CLOCK[0] * 12 + i) * 0.15)
            f.y = 0.7 + i * 0.18 + math.sin(CLOCK[0] * 8 + i) * 0.05
        tick_particles(dt)

        if self.state in ('menu', 'win', 'dead'):
            return
        if self.paused:
            return

        self.player.tick(dt)
        if self.state == 'dead':
            return
        CAMERA.update(dt, self.player)

        for e in list(self.enemies):
            e.tick(dt)
            if self.state == 'dead':
                return
        for pr in list(self.projectiles):
            pr.tick(dt)
            if self.state == 'dead':
                return

        # day/night sky blend
        want = NIGHT_SKY if self.phase == 'night' else DAY_SKY
        window.color = lerpc(window.color, want, dt * 1.5)

        self.timer -= dt
        if self.phase == 'day':
            if self.timer <= 0:
                self.begin_night()
        else:  # night
            # trickle spawns
            if self.spawn_queue:
                self.spawn_t -= dt
                if self.spawn_t <= 0:
                    self.spawn_t = random.uniform(0.6, 1.4)
                    et = self.spawn_queue.pop()
                    Enemy(et, self._edge_point())
            # night ends when everything (incl. boss) is cleared, or timeout
            non_secret = [e for e in self.enemies
                          if not isinstance(e, MochiShadow)]
            if (not self.spawn_queue and not non_secret) or self.timer <= 0:
                # don't end the night mid secret-boss fight
                if not (self.boss and isinstance(self.boss, MochiShadow)):
                    self.begin_day()

        self._update_hud()

    def _update_hud(self):
        p = self.player
        frac = clamp(p.hp / p.max_hp, 0, 1)
        self.hp_bar.scale_x = 0.42 * frac
        remain = len([e for e in self.enemies if not isinstance(e, Boss)])
        phase = 'DAY' if self.phase == 'day' else 'NIGHT'
        self.info.text = (f'DAY {self.day}/{WIN_DAY}   {phase}   '
                          f'HP {int(p.hp)}/{p.max_hp}\n'
                          f'{"Prep" if self.phase=="day" else "Enemies"}: '
                          f'{int(max(0,self.timer))}s'
                          + (f'   left {remain}' if self.phase == 'night' else ''))
        w = WEAPONS[p.weapon]
        self.weap.text = f'[{WEAPON_ORDER.index(p.weapon)+1}] {w["name"]}  ({w["era"]})'
        self.cam_lbl.text = f'Cam: {CameraRig.LABEL[CAMERA.mode]} (C)'
        d = math.hypot(p.x - SUSHI_SHRINE['x'], p.z - SUSHI_SHRINE['z'])
        self.hint.text = 'A strange shrine hums... [E]' if (
            d < 3 and not SUSHI_SHRINE['lit']) else ''
        # boss bar
        if self.boss and self.boss.alive:
            self.boss_bg.enabled = self.boss_bar.enabled = True
            self.boss_lbl.enabled = True
            self.boss_bar.scale_x = 0.7 * clamp(
                self.boss.hp / self.boss.max_hp, 0, 1)
            self.boss_lbl.text = self.boss.boss_name
        else:
            self.boss_bg.enabled = self.boss_bar.enabled = False
            self.boss_lbl.enabled = False

    # ---- input ----
    def input(self, key):
        if key == 'r' and self.state in ('dead', 'win'):
            self.restart()
            return
        if self.state in ('menu',):
            if key in ('left mouse down', 'enter', 'space'):
                self.start()
            return
        if key == 'escape':
            self.paused = not self.paused
            if not HEADLESS:
                mouse.locked = not self.paused
            self.banner.text = 'PAUSED (Esc)' if self.paused else ''
            return
        if self.state not in ('day', 'night'):
            return
        if key == 'left mouse down':
            self.player.attack()
        elif key == 'c':
            CAMERA.cycle()
        elif key == 'e':
            self.interact()
        elif key == 'm':
            MUTED[0] = not MUTED[0]
            JUKE.set_mute(MUTED[0])
        elif key in [str(i) for i in range(1, 9)]:
            idx = int(key) - 1
            if idx < len(WEAPON_ORDER):
                self.player.set_weapon(WEAPON_ORDER[idx])

    def hold_fire(self):
        """Auto-fire for held LMB on automatic weapons (carbine)."""
        if self.state in ('day', 'night') and not self.paused \
                and held_keys['left mouse'] and self.player \
                and WEAPONS[self.player.weapon]['type'] in ('ranged', 'spread'):
            self.player.attack()


GAME = Game()
build_world()


# menu overlay
MENU = Text('SOULITE CARBINE\n\nSurvive the nights at your campsite.\n'
            'WASD move  -  mouse look  -  LMB fire  -  1-8 weapons\n'
            'C camera  -  Shift dash  -  E interact  -  M mute\n\n'
            'Click or press ENTER to begin',
            parent=camera.ui, origin=(0, 0), position=(0, 0), scale=1.1,
            color=color.white, background=True)


def update():
    if GAME.state != 'menu' and MENU.enabled:
        MENU.enabled = False
    GAME.hold_fire()
    GAME.update(utime.dt)


def input(key):
    GAME.input(key)


# ============================================================================
# HEADLESS SMOKE TEST  /  NORMAL RUN
# ============================================================================
def _smoke():
    """Exercise every system in offscreen mode and assert no crashes."""
    print('[smoke] starting Soulite Carbine headless test')
    GAME.start()
    assert GAME.player and GAME.player.alive

    # step a few day frames
    for _ in range(20):
        app.step()

    # cycle every weapon and fire it
    for wk in WEAPON_ORDER:
        GAME.player.set_weapon(wk)
        GAME.player.cooldown = 0
        GAME.player.attack()
        app.step()
    print(f'[smoke] fired all {len(WEAPON_ORDER)} weapons; '
          f'projectiles alive={len(GAME.projectiles)}')

    # cycle every camera mode
    for _ in range(len(CameraRig.MODES)):
        CAMERA.cycle()
        app.step()
    print(f'[smoke] cameras cycled -> {CAMERA.mode}')

    # spawn one of each enemy and let them act
    for et in ENEMY_DEFS:
        Enemy(et, Vec3(random.uniform(-5, 5), 0, random.uniform(-5, 5)))
    for _ in range(40):
        app.step()
    print(f'[smoke] enemies stepped; alive={len(GAME.enemies)} '
          f'kills={GAME.kills}')

    # force each boss in turn and fight it down
    for BossCls, pos in [(Claymonster, Vec3(0, 0, -8)),
                         (MrInternet, Vec3(0, 0, -8)),
                         (MochiShadow, Vec3(0, 0, -8))]:
        for e in list(GAME.enemies):
            if isinstance(e, Boss):
                GAME.enemies.remove(e)
                destroy(e)
        GAME.boss = None
        b = BossCls(pos)
        for _ in range(30):
            b.tick(0.05)
            app.step()
        b.hurt(b.max_hp + 10)          # kill it
        app.step()
        assert not b.alive, f'{BossCls.__name__} did not die'
        print(f'[smoke] {b.boss_name} spawned, updated and defeated OK')

    # secret shrine flow
    GAME.player.x, GAME.player.z = SUSHI_SHRINE['x'] + 1, SUSHI_SHRINE['z']
    GAME.interact()
    assert GAME.secret_done, 'secret boss did not trigger'
    for _ in range(10):
        app.step()
    print('[smoke] secret Sushi Shrine summoned Mochi & Shadow OK')

    # simulate a full night wave resolution
    GAME.begin_night()
    for _ in range(60):
        app.step()
    print(f'[smoke] night wave simulated; state={GAME.state} day={GAME.day}')

    # player death + restart
    GAME.player.hurt(9999)
    assert GAME.state == 'dead'
    GAME.restart()
    assert GAME.state == 'day' and GAME.player.alive
    for _ in range(5):
        app.step()
    print('[smoke] death + restart OK')

    print('[smoke] ALL SYSTEMS PASS')


if __name__ == '__main__':
    if HEADLESS:
        try:
            _smoke()
        finally:
            application.quit()
    else:
        app.run()
