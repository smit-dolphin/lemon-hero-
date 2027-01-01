# Lemon Hero: rules for every AI agent

Read this whole file before doing anything. These rules apply to every AI tool (Claude, Codex, Cursor, Gemini and others).

## 1. Start of every session

1. **Find out who you are helping.** Check `git config user.name` against the table below. If it does not match, ask: "Are you A, B or C?" Do not change anything until you know.
2. Run `git pull --rebase`. If it fails or shows a conflict, stop and tell the user to call A.
3. Read the user's own progress file, then the **Latest status** and **Needs from others** parts of the other two.

| Dev | Role | Experience | git user.name | Progress file |
|---|---|---|---|---|
| **A** | Lead: gameplay code, merging, Android build, final decisions | Experienced (the only one) | `smit-dolphin` | [PROGRESS_A.md](PROGRESS_A.md) |
| **B** | Characters and models | New to game development | _fill in_ | [PROGRESS_B.md](PROGRESS_B.md) |
| **C** | World, UI and sound | New to game development | _fill in_ | [PROGRESS_C.md](PROGRESS_C.md) |

## 2. Progress log (mandatory)

**Every change is written in the progress file of the user who asked for it, in the same turn, before you say the task is done.**

- A "change" is anything that adds, edits, moves or deletes a file, changes a setting, or changes a design decision. Failed or half-done work is logged too.
- Write **only in your own user's file**. Never edit another person's progress file.
- Add the new entry at the **top** of the Log. Keep old entries.
- Update **Latest status** at the top of the file.
- Say what you really did. If you did not run or test it, write "not tested".
- Commit the progress file together with the change it describes.

Entry format:

```
### YYYY-MM-DD HH:MM — short title
- Asked: what the user asked for
- Done: what changed
- Files: paths
- Tested: how, or "not tested"
- Next / blocked: what is left
```

If you need a change in a file someone else owns, do not edit it. Write it under **Needs from others** in your user's file and tell the user to message the owner.

## 3. The game in short

Android landscape, touch only, 3D, Godot **4.7.2** (GDScript, Compatibility renderer), Blender **5.3.1**. Lemon Hero fights infected snack packets, weakens them until dizzy, then **scans** them to cure them. Curing all zones opens the Devil Biscuit boss. A full play is about 5 minutes. One-day hackathon, 3 people.

| Document | Use it for |
|---|---|
| [GAME_DESIGN.md](GAME_DESIGN.md) | Gameplay, enemies, map |
| [CHARECTERS.md](CHARECTERS.md) | Character looks and numbers |
| [GAME_MECHANICS.md](GAME_MECHANICS.md) | Mechanic ideas |
| [MANAGEMENT.md](MANAGEMENT.md) | Scope order (P0, P1, P2), timeline, model rules, performance |

### Where the code is

**The playable game is in [prototype/](prototype/).** Open `prototype/project.godot` and press F5. See [prototype/README.md](prototype/README.md) for controls.

- `lemon-hero/` is an empty Godot project. Do not work there unless A says so.
- The folder layout in MANAGEMENT.md sections 4, 5 and 9 does **not** match `prototype/`. Follow this file for paths and ownership.
- `prototype/README.md` calls the folder "throwaway". Do not delete it.

### State on 2027-01-01 (read from the code, not play-tested)

- **In place:** move, jump, dodge, 3-hit combo, Scan Finisher with info card, hearts and respawn, Devil Biscuit, three zones, forest level, home and settings screens.
- **Not found:** sound and music, win and lose screens, seeds, wave system, extra weapons, healing fruit drops.
- **Differs from the design:** zones are Mushroom Grove, Misty Falls and Mossy Hollow (design: Grove, Fizzy Falls, Candy Swamp). Dizzy lasts 6 s (design: 4 s).

## 4. Who owns which files

Paths are inside `prototype/`. **Only the owner edits a file.**

| Owner | Files |
|---|---|
| **A** | `main.gd`, `main.tscn`, `project.godot`, `export_presets.cfg`, `.gitignore`, `hero.gd`, `hero_anim.gd`, `enemy.gd`, `gathiya.gd`, `speedy_noodles.gd`, `shot.gd`, `scanner.gd`, `scan_hologram.gdshader`, `clay.gd`, `shapes.gd` |
| **B** | `art_source/` (except the forest scripts), `assets/models/` (except `forest_kit*`) |
| **C** | `forest_level.gd`, `forest_*.gdshader`, `effects.gd`, `hud.gd`, `menu.gd`, `game_settings.gd`, `art_source/build_forest_kit.py`, `art_source/make_forest_textures.py`, `assets/textures/`, `assets/models/forest_kit*`, new `assets/audio/` |

A also owns every file at the repo root, except that B and C each write their own progress file. A new file belongs to the person who creates it; note it in the log.

## 5. Rules

- **Do not modify the approved hero and sword:** `lemon_hero_character*`, `blade*` and their build scripts (`build_lemon_character.py`, `build_citrus_blade.py`). For a change, copy under a new name and edit the copy.
- Choose the simplest solution that works. No plugins without A's OK.
- Build in order: P0, then P1, then P2 (MANAGEMENT.md section 2). Never cut the scanner.
- Models: follow MANAGEMENT.md section 5.1. Performance: section 5.5.
- Use made-up food data and no real brand names.
- `.blend` files are **not** in git. Commit the build script and the exported `.glb`. A `.blend` made by hand must be shared another way.

## 6. Git

Everyone works on `main`.

```bash
git pull --rebase
git add <only your files>
git commit -m "B: short message"
git pull --rebase
git push
```

- Commit small, push at least once an hour.
- Never `git push --force`. On a conflict, stop and call A.
- Commit `.import` and `.uid` files with their assets and scripts.
- Run the game before pushing.

## 7. How to help each person

**B and C** are new: one step at a time, plain words, say where to click, and show how to check the result. If stuck for more than 20 minutes, tell them to ask A.

**A** is the lead. When A asks for status or a plan:
- Read all three progress files and `git log`.
- Report what is done, what is blocked, and what is waiting on A.
- Compare with the timeline in MANAGEMENT.md section 6 and, if behind, suggest what to cut.
- Suggest the next task for each person, sized for their experience and kept to their own files.
