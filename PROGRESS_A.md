# Progress: Dev A — Lead

Only Dev A and their AI agent write here. Rules: [AGENTS.md](AGENTS.md) section 2.

## Latest status

`prototype/` now has the storybook forest level, persistent home/settings screens with graphics options and a camera-distance slider, and Speedy Noodles with a wide spinning attack. `.gitignore` keeps generated builds, `.godot/`, Blender files and unused model variants out of git. Headless runtime/settings/spin tests pass; not yet play-tested on an Android phone.

## Needs from others

- C: review the home/settings changes made in C-owned files `menu.gd`, `game_settings.gd`, `hud.gd` and `forest_level.gd` (A's agent edited them at A's request).
- A: fill in B and C `git user.name` values in `AGENTS.md` (not done yet).

## Log (newest first)

### 2027-01-01 18:56 — Speedy wide spin attack + camera distance + git cleanup

- Asked: use the wide Speedy Noodles character for an animated spinning enemy with effects; add a camera-distance setting; ignore unnecessary files before pushing `prototype/`.
- Done:
  - Rewrote `speedy_noodles.gd` so Speedy no longer dash-lunges. It revs up for 0.8 s with a growing ground danger disc/ring, then performs a ~1.05 s 360° wide spin (2.3 m radius, hits once when hero is under 1.0 m high and inside the ring, drifts toward the hero, then hops back and cools down). Added tilted vortex hoops, orbiting sparkle swirl, afterimages, dust/spark bursts, rings, glow pulse and camera shake. Dizzy hits and cures cancel the spin and restore the model. Added an `_override_ai()` hook in `enemy.gd` for the spin's movement/damage.
  - Added persistent `camera_distance` (6–12 m, 0.25 m steps, default 8.75 m) in `game_settings.gd`, applied in `main.gd` by scaling the camera follow offset, and added a side-by-side camera-distance slider to the settings UI in `menu.gd` without making the 720p panel taller.
  - Rewrote `prototype/.gitignore` to ignore `.godot/`, exported builds, Blender working files/backups/previews and unused model variants, then removed those ignored files from the git index (305 staged game files, ~60 MB, plus the user's staged reference images/character sheet left untouched).
  - Documented the spin attack and camera-distance setting in `prototype/README.md`.
- Files: `prototype/speedy_noodles.gd`, `prototype/enemy.gd`, `prototype/game_settings.gd`, `prototype/main.gd`, `prototype/menu.gd`, `prototype/README.md`, `prototype/.gitignore`, `PROGRESS_A.md`.
- Tested: headless `settings_test.gd` fails=0; `runtime_test.gd` fails=0 (26 gameplay checks); new `spin_test.gd` 41 checks fails=0 (windup telegraph, spin/FX, damage inside ring, escape, one-hit rule, jump avoidance, dizzy cancel, cure); visual captures in `/tmp/opencode/ui_shots/` and `/tmp/opencode/spin_shots/` inspected; headless project smoke test clean. Not tested on an Android phone.
- Next / blocked: commit and push; C to review C-owned files; phone performance check still open.

### 2027-01-01 18:54 — team setup for AI agents
- Asked: one rules file for agents and a progress file for each of the 3 developers
- Done: wrote the rules, file ownership and progress logging rule
- Files: AGENTS.md, CLAUDE.md, PROGRESS_A.md, PROGRESS_B.md, PROGRESS_C.md
- Tested: documents only, nothing to run
- Next / blocked: fill in B and C git names in AGENTS.md; commit and push
