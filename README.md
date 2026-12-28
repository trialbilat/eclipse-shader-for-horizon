# Eclipse Shaders for Horizon

A cinematic Minecraft shader pack for the [Horizon](https://playhorizon.dev) client, built to look expensive and run light. It uses the classic `shaders/` format, so it also loads in [Iris](https://irisshaders.dev).

![Aurora over a lake](screenshots/15_aurora.jpg)

![Total solar eclipse](screenshots/1_solar_eclipse.jpg)

| | |
|---|---|
| ![Sunset](screenshots/2_sunset.jpg) | ![Lake](screenshots/3_lake.jpg) |
| ![Cherry grove](screenshots/4_cherry_grove.jpg) | ![Night](screenshots/5_night.jpg) |
| ![Rain](screenshots/6_rain.jpg) | ![Underwater](screenshots/7_underwater.jpg) |
| ![Cottage](screenshots/8_cottage.jpg) | ![The End](screenshots/9_the_end.jpg) |

*Pictures were made by running the shader files in a test renderer with a Minecraft-style world, not in Minecraft itself.*

## Features

- **Total solar eclipse** on new-moon days: the moon slides across the sun around noon, the corona and stars come out, and the horizon glows in every direction. See it now with `/time set 100500`.
- **Aurora** on every clear night: green and violet curtains across the whole sky, reflected in water. Change it in Sky > Aurora Brightness and Night Sky Brightness.
- **Light:** soft shadows, coloured bounce light, ambient occlusion, sun shafts, directional torchlight
- **Sky:** physically based atmosphere, volumetric clouds that cast shadows, moon phases, stars, Milky Way
- **Water:** refraction, reflections, caustics, underwater god rays
- **Weather and dimensions:** puddles with ripples, separate looks for the Nether and the End
- **Temporal upscaling:** renders fewer pixels and rebuilds the full picture over several frames

## Install

1. On GitHub, click **Code > Download ZIP** and unzip it. You get one folder that holds everything.
2. **Shader:** put that whole folder in `shaderpacks`.
3. **Texture, PvP and music packs:** copy `texture-pack`, `pvp-resource-pack` and `music-pack` from it into `resourcepacks`. Take only the ones you want.
4. In game, turn the shader on in Options > Video Settings > Shaders > Shader Packs, and the other packs in Options > Resource Packs.

`shaderpacks` and `resourcepacks` are in your game folder, next to `options.txt`. If you would rather have zips, run `python3 tools/build.py` and look in `dist`.

## Texture pack: Minecraft, but sharper

![Block textures](screenshots/14_textures_blocks.png)

| | |
|---|---|
| ![Cottage](screenshots/11_textures_cottage.jpg) | ![Forest](screenshots/12_textures_forest.jpg) |

An optional 32x pack that keeps the blocky look at twice the detail. It covers 209 textures: stone, dirt, grass, sand, ores, wood, leaves, bricks, metals, wool, concrete and more. Everything else stays vanilla. All of it is original art.

Each texture also has bump, shine and depth maps, which Eclipse Shaders picks up by itself. High and Ultra add 3D depth, so pixels stand out of nearby blocks. You can switch that in Surfaces & Plants > 3D Texture Depth.

The folder is `texture-pack`. If you also use the PvP pack, keep the PvP pack on top.

## PvP pack: low fire and small swords

![Normal view next to the PvP pack](screenshots/10_pvp_pack.jpg)

*Mock-up from the test renderer. The sword and the tall flames on the left are stand-ins, not Minecraft's own art.*

An optional resource pack that clears your view in fights:

- **Low fire:** when you burn, the flames stay at the bottom of the screen. Fire on the ground keeps its full height, so you still see it.
- **Small swords:** every sword is 38% smaller in your own hands. Other players' swords look normal.

The folder is `pvp-resource-pack`. Keep it above your other packs. It works with or without the shader.

It is a separate download because Minecraft draws the fire overlay outside the shader, so a shader pack cannot change it.

## Music pack: only C418

Background music is cut down to C418's 32 tracks: Sweden, Wet Hands, Aria Math and the rest, plus his underwater, Nether and End music. Songs by the newer composers no longer play. Jukebox discs are unchanged.

The folder is `music-pack`. It contains no audio, only a list that points at files already in your game. It is a separate pack because shaders cannot change sound, so turn it on and off yourself.

## Profiles

| Profile | Render scale | For |
|---|---|---|
| Potato | 50% | laptops and old cards |
| Low | 59% | entry-level cards |
| **Medium** (default) | 67% | most gaming PCs |
| High | 85% | stronger cards |
| Ultra | 100% | top-end cards and screenshots |

Still slow? Pick the **Low** profile first. If you would rather tune it yourself, lower **Super Resolution**, then **Shadow Distance**, then **Shadow Resolution**.

## Compatibility

- Every shader program is checked against Iris's own shader loader (December 2026 source). Support in Horizon was checked by reading its documentation and source, not by automated tests.
- OptiFine and old Minecraft versions are untested. Distant Horizons is not supported.
- LabPBR resource packs work automatically.

## Tools

`tools` holds the Python scripts behind the project. `render.py` draws the test pictures, `ab.py` times two versions of the shader against each other, `diff.py` compares their pictures, `hd.py`, `pvp.py` and `music.py` generate the three resource packs, `bake.py` makes the shader's lookup textures, and `build.py` makes the zips, and `icon.py` draws `icon.png`. `vanilla.py` and `compare.py` make the before and after pictures in `screenshots/compare`; the "before" side is a recreation of Minecraft's default look, not a screenshot of the game.
