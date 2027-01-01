# Throwaway prototype

Proof of concept only. Delete this whole `prototype/` folder when you are done.

Open `prototype/project.godot` in Godot 4.7.2 and press F5.

| Action | Keyboard | Touch / mouse |
|---|---|---|
| Move | WASD or arrows | Drag on the left half |
| Attack (3-hit) | J | ATTACK |
| Jump | Space | JUMP |
| Dodge | K | DODGE |
| Scan (cure a dizzy packet) | L | SCAN |
| Open settings / close menu | Esc | MENU (top-right) |

Cure all packets in the 3 zones, then cure Devil Biscuit.
All numbers and food data are placeholders.

## Home and settings

At launch the game opens a home screen over the live forest with **Play**, **Settings** and **Quit**. The tree is paused while the home or settings screen is open. **Play** starts the game (pausing the home screen), and settings stay reachable in-game from the top-right **MENU** button or **Esc**; closing in-game settings resumes play, while closing settings opened from home returns to the home screen.

Settings are saved automatically to `user://settings.cfg` and reloaded on the next launch. Changes apply immediately and include:

| Setting | Options |
|---|---|
| Quality preset | Performance / Balanced / Quality |
| Render scale | 50%–100% in 5% steps |
| Camera distance | 6 m–12 m in 0.25 m steps (default 8.75 m; scales the follow-camera offset) |
| Anti-aliasing | Off / MSAA 2x / MSAA 4x |
| Shadows | Sun shadows on trees, ruins and props |
| Mist & fireflies | Drifting mist billboards and firefly particles |
| Show FPS | Frame rate counter in the top-right corner |

| Preset | Render scale | Anti-aliasing | Shadows | Mist & fireflies |
|---|---|---|---|---|
| Performance | 60% | Off | Off | Off |
| Balanced | 80% | MSAA 2x | On | On |
| Quality | 100% | MSAA 2x | On | On |

A fresh install defaults to **Quality** on desktop and **Balanced** on mobile. Changing an individual control selects whichever preset matches, or **Custom** for any other mix; camera distance is saved with the other settings but does not change the selected quality preset. **Reset Defaults** deletes the saved file and restores the platform defaults, including the camera distance.

- `game_settings.gd` — preloaded static settings store (`ensure_loaded`, `apply_preset`, `set_value`, `reset_defaults`, `save`).
- `menu.gd` — home/settings `CanvasLayer` (`PROCESS_MODE_ALWAYS`) and its UI; calls `main.apply_settings()` and `main.begin_play()`.
- `main.gd` — creates the menu, pauses on home, applies viewport/level settings in `apply_settings()`.
- `hud.gd` — `menu_pressed` signal and the top-right `MENU` touch button.
- `forest_level.gd` — `apply_quality()` toggles sun shadows, mist and fireflies; outer-pine shadows stay off for performance.
- `project.godot` leaves `msaa_3d=0` because anti-aliasing is chosen at runtime. The game uses the GL Compatibility renderer, where MSAA works but FXAA does not; that is why the AA list has no FXAA option.

## Models

- `art_source/build_models.py` builds every model; `art_source/lemon_hero.blend` is the result.
- `art_source/make_textures.py` cuts the packet labels from `../charecters/`.
- To rebuild: run `make_textures.py` with Python (needs Pillow), then `build_models.py` in Blender.
- `art_source/build_lemon_character.py` builds the textured Lemon Hero (`lemon_hero_character.glb`, plus a `_game` version under 5,000 triangles). The game uses a copy, `lemon_hero_toy.glb`, built by `art_source/build_toy_hero.py`.
- `art_source/vanela_gathiya.blend` is the Vanela Gathiya monster. The game uses `enemy_vanela_gathiya_game.glb`, made by `art_source/export_gathiya.py`; `gathiya.gd` animates it. It waits at the back of Mushroom Grove.
- `art_source/build_citrus_blade.py` builds the Citrus Blade: `blade.glb` (game) and `blade_detailed.glb`. The game uses `blade.glb`.
- `art_source/build_speedy_noodles.py` builds Speedy Noodles and `art_source/make_speedy_textures.py` paints its labels; the game uses `enemy_speedy_noodles_game.glb` animated by `speedy_noodles.gd`.

## Speedy Noodles spin attack

Speedy Noodles no longer dash-lunges. It revs up for 0.8 s while a ground danger disc and ring grow to a 2.3 m radius, then whirls in place for about 1.05 s while drifting toward the hero:

- The wide spinning attack hits once per spin if the hero is inside 2.3 m and below 1.0 m height. Step out of the ring or jump to avoid it.
- The spin rotates the whole wide noodle model, flings its arms out, and adds tilted vortex hoops, an orbiting sparkle swirl, dust/spark bursts, fading afterimages, an expanding ring and a small camera shake.
- After the spin it hops back and cools down. Hitting it dizzy or curing it cancels the spin immediately and restores the model.
- `enemy.gd` exposes an `_override_ai()` hook that lets `speedy_noodles.gd` take over movement and damage for the duration of the spin.

## Forest level

The old toy island has been replaced by a hand-built storybook forest valley (`forest_level.gd`):

- **Mushroom Grove** (west), **Misty Falls** (east) and **Mossy Hollow** (south-west) each hold a group of infected packets and a zone ring.
- A sunken stream winds across the valley with two wooden bridges, a waterfall pool in the east and a boss ruin clearing to the north (**Devil Biscuit**).
- Terrain heightfield, stream bed, bridge decks/rails, fences, gates, ruins and pines all have collision. The stream can be waded; bridges span it.
- Overcast cool lighting, fog, drifting mist billboards, fireflies, warm lantern/window glow, vignette. MSAA, render scale, shadows and atmosphere effects are controlled from the settings screen (default Quality = MSAA 2x).
- Meshes come from `assets/models/forest_kit.glb`; textures from `assets/textures/forest/`.
- Shaders: `forest_water.gdshader`, `forest_waterfall.gdshader`, `forest_vignette.gdshader`.

To rebuild the forest art:

```bash
python3 art_source/make_forest_textures.py          # needs Pillow + numpy
blender -b --factory-startup --python art_source/build_forest_kit.py
```
