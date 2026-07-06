# Soulite Carbine

A 3D campsite-survival game by **Francis & Toby**. Survive the nights in the
haunted wilds: rebuild and scout by day, hold the line against waves of monsters
by night, and take down three bosses.

![screenshot](docs/day.png)

## Survive to Day 5

By day you prepare your defenses. When night falls, waves of **husks, dire
wolves, bandits and wraiths** pour in from the dark. Clear each night's wave to
see the dawn. Survive **five days** to win.

## Arsenal — medieval steel & modern firepower

| # | Weapon | Type |
|---|--------|------|
| 1 | Soulite Carbine | military — fast auto-fire |
| 2 | Pistol | military — reliable sidearm |
| 3 | Shotgun | military — close-range spread |
| 4 | Grenade | military — thrown AoE |
| 5 | Sword | medieval — quick melee |
| 6 | Spear | medieval — long reach |
| 7 | Warhammer | medieval — heavy melee |
| 8 | Bow | medieval — ranged arrows |

## Bosses

* **Claymonster** *(Night 3)* — a lumbering golem built entirely out of clay
  pots. Hurls pots and shatters the ground with a slam.
* **Mr Internet** *(Night 5)* — a smug influencer who fires **ADS** about your
  games and spawns pop-up minions.
* **Mochi & Shadow** *(SECRET)* — a hidden pair. Light the **Sushi Shrine** deep
  in the far woods (walk to it and press **E**) to summon them. A tribute to
  *The Quest for the Last Sushi Roll*.

## Features

* Heavily textured, procedurally generated HD sprites — nothing is downloaded.
* Animated characters and bosses (walk cycles, wind-ups, telegraphs).
* Four switchable camera angles: **Follow / Over-the-Shoulder / Top-Down /
  First-Person** (press **C**).
* A living **day-night cycle** with sky, lighting and wave pacing.
* An original **chiptune soundtrack** and sound effects — all written for this
  game, no copyrighted material.

## Controls

| Input | Action |
|-------|--------|
| **WASD** | Move (relative to camera) |
| **Mouse** | Look |
| **LMB** | Attack / fire |
| **1–8** | Select weapon |
| **C** | Cycle camera angle |
| **Shift** | Dash |
| **E** | Interact (light the Sushi Shrine) |
| **M** | Mute / unmute |
| **Esc** | Pause / menu |

## Run

Requires Python 3.10+ with [Ursina](https://www.ursinaengine.org/),
NumPy and Pillow.

```bash
pip install ursina numpy pillow
python soulite.py
```

### Headless smoke test

The game self-tests without opening a window:

```bash
# Windows PowerShell
$env:SOULITE_HEADLESS = '1'; python soulite.py
```

It drives the full loop (start, every weapon, every camera, every enemy, all
three bosses, night wave, death & restart) and prints `[smoke] ALL SYSTEMS PASS`.

## Structure

Single-file game (`soulite.py`), organised top-to-bottom:

1. Panda3D/Ursina config + `HEADLESS` flag
2. Colour helpers (`C`, `lerpc`)
3. Procedural texture generation (`make_pixels`, `build_textures`)
4. Original audio (chiptune song builder, SFX, `Jukebox`)
5. World build (arena, trees, rocks, crates, barricades, tents, watchtower,
   campfire, hidden Sushi Shrine)
6. Player, weapons, projectiles & particles
7. `CameraRig` (four angles)
8. Enemies & the three bosses
9. `Game` (day/night loop, waves, HUD) + pause menu
10. `_smoke()` headless self-test

## Credits

Made by Francis & Toby. All art and music are original and generated at runtime.
