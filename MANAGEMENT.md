# Lemon Hero: The Corrupted Food Forest — Team Plan

**One-day hackathon · 3 people · Godot 4.7.2 + Blender 5.3.1 · Android (landscape)**

**Core idea:** Scan to Understand. Fight to Overcome. Restore the Forest.

Enemies, mechanics and map are in [GAME_DESIGN.md](GAME_DESIGN.md).

---

## 1. The game in one minute

The player is Lemon Hero in a forest taken over by packaged-food monsters. They fight monsters with combos, finish dizzy ones with a scan that shows what is inside them, and defeat the boss, Devil Biscuit.

**Link to [FactsScan](https://play.google.com/store/apps/details?id=com.dws.factsscan):** the app gives packaged food a health score out of 100 and a grade from A (healthiest) to E (least healthy), and suggests healthier alternatives. The game uses the same ideas:

| In the app | In the game |
|---|---|
| Scan a product | Scan a monster with the hand band |
| Health score and grade | Monster card shows score and grade |
| Ingredient insights | Card shows the monster's bad ingredient |
| Healthier alternative | Victory screen shows a better snack for each monster |

Monster values are made up for the game. Do not use real brand names.

## 2. Scope: build in this order

The full proposal is a lot for one day. Finish each level before starting the next, so there is always a game to show.

| Level | What is in it |
|---|---|
| **P0 (must)** | Move, jump, dodge · Citrus Blade · Scan Finisher + info card · Sunny Chips · Mushroom Grove and one seed · Devil Biscuit · health bars · win and lose screens · APK runs on a phone |
| **P1 (should)** | Fizzy Falls and Candy Swamp with their enemies · Peel Crusher and Vitamin Chakram · forest decoration · sounds and music · main menu |
| **P2 (nice)** | Fibre Whip (pull and interrupt) · particles · boss second phase |

Art style: **low-poly, flat colours**. The proposal picture is mood reference only, not the quality target.

## 3. Who does what

| | **A — Lead (experienced)** | **B — Characters** | **C — World and UI** |
|---|---|---|---|
| Builds | Controller, touch controls, camera, combat, scanner logic, enemy and boss behaviour | Lemon Hero, small enemies, Devil Biscuit, weapons | Forest level, HUD, scan card, menu, win/lose screens, sounds |
| Also | Project setup, merging, Android build, final decisions | Character icons for UI | Pitch slides and demo video |
| Folders owned | `scripts/`, `scenes/main/`, `scenes/player/`, `scenes/enemies/`, `scenes/weapons/`, `project.godot` | `assets/characters/`, `assets/weapons/`, `art_source/characters/` | `scenes/level/`, `scenes/ui/`, `assets/environment/`, `assets/ui/`, `assets/audio/`, `art_source/environment/` |

**Golden rule: only the owner edits a file.** Two people editing the same `.tscn` causes merge conflicts that are hard to fix. If you need a change in someone else's file, ask them.

## 4. Repo layout

```
Lemon Hero/
├── project.godot
├── MANAGEMENT.md
├── GAME_DESIGN.md
├── CLAUDE.md              # rules every AI session reads (section 9)
├── .gitignore
├── assets/
│   ├── characters/        # hero.glb, enemy_chips.glb, enemy_noodles.glb, enemy_noodle_family.glb, enemy_fizzpop.glb, enemy_twisty.glb, enemy_bhakharvadi.glb, enemy_gathiya.glb, enemy_masalacup.glb, enemy_madfizzy.glb, boss_biscuit.glb
│   ├── weapons/           # blade.glb, crusher.glb, chakram.glb, whip.glb
│   ├── environment/       # tree_01.glb, mushroom_01.glb, rock_01.glb ...
│   ├── ui/
│   └── audio/
├── art_source/            # .blend files; contains an empty .gdignore file
├── scenes/
│   ├── main/
│   ├── player/
│   ├── enemies/
│   ├── weapons/
│   ├── level/
│   └── ui/
└── scripts/
```

## 5. Contracts (agree in the first 30 minutes)

These let all three work at the same time without waiting for each other.

### 5.1 Models (B and C)

- Export as **`.glb`** (File → Export → glTF 2.0). Lowercase names with underscores.
- 1 Blender unit = 1 metre. Hero **1.2 m**, small enemies **1.0 m** (Mad Fizzy **1.6 m**), boss **3.5 m**.
- Origin **between the feet**, on the ground. Apply transforms (`Ctrl+A` → All Transforms) before export.
- Face looks toward **-Y** in Blender (you see the face in Front view, numpad `1`). A turns it around inside Godot.
- Colours: **Principled BSDF base colour only**. Blender's procedural textures do not export. Exception: each monster may have one 512×512 image for its packet front.
- Triangle limits: hero 5,000 · boss 8,000 · small enemies 3,000 · each prop 500.
- Weapons: origin at the handle, blade pointing up.

**No rigging.** Keep moving parts as separate named objects: `Body`, `HandL`, `HandR`, `FootL`, `FootR`. A animates them in code (bob, swing, squash). This removes the hardest Blender step.

### 5.2 Level (C)

`scenes/level/forest.tscn`, root `Node3D`, containing these `Marker3D` nodes:

- `PlayerSpawn`
- `Spawn_Grove_1` to `_5`, `Spawn_Falls_1` to `_5`, `Spawn_Swamp_1` to `_5` (A chooses which monsters appear in each wave)
- `Seed_1`, `Seed_2`, `Seed_3`
- `BossGate`, `BossSpawn`

Follow the map in [GAME_DESIGN.md](GAME_DESIGN.md) section 5: one open island about 60 m × 70 m, no corridors. Build the ground first, then the clearing, Mushroom Grove and boss arena. Use simple box collision for ground, walls and big props, on collision layer 1. Invisible walls stop the player falling off.

### 5.3 Code and UI (A and C)

A creates this autoload (`scripts/events.gd`, named `Events`) in the first hour. A's game code **sends** these signals; C's UI only **listens**.

```gdscript
extends Node

signal player_health_changed(current: int, maximum: int)
signal boss_health_changed(current: int, maximum: int)
signal enemy_scanned(info: Dictionary)
signal weapon_changed(weapon_id: String)
signal seed_collected(total: int)
signal game_won
signal game_lost
```

`info` always has these keys:

```gdscript
{
    "name": "Devil Biscuit",
    "score": 12,            # 0 to 100
    "grade": "E",           # "A" to "E"
    "bad_ingredient": "Added sugar",
    "fact": "Too much added sugar.",
    "alternative": "Fruit and nuts"
}
```

C can test the UI alone by sending fake signals from a test script.

Touch input: C draws the joystick and buttons layout with A; A wires them to input actions `move_left`, `move_right`, `move_forward`, `move_back`, `jump`, `dodge`, `attack`, `scan`, `switch_weapon`.

Collision layers: 1 world · 2 player · 3 enemy · 4 player attack · 5 enemy attack.

### 5.4 Weapons (A)

One attack script, different numbers. Build the Blade first; the rest are mostly new values.

| Weapon | Damage | Cooldown | Special |
|---|---|---|---|
| Citrus Blade | 10 | 0.35 s | Fast melee |
| Peel Crusher | 30 | 1.2 s | Staggers |
| Vitamin Chakram | 15 | 1.0 s | Flies out and returns |
| Fibre Whip | 8 | 0.8 s | Long range, pulls small enemies |

Scan Finisher: below 25% health an enemy is dizzy; `scan` finishes it (GAME_DESIGN.md section 3).

### 5.5 Mobile performance (everyone)

Target: a steady **30 fps or better** on a mid-range phone.

- One directional light, **no real-time shadows**; a dark round blob under characters.
- No glow or other screen effects.
- Under **100,000 triangles** visible on screen.
- Share a few materials across all props. Reuse the same tree and rock models.
- **C:** place grass and repeated small props with `MultiMeshInstance3D`.
- **A:** enemies think and move only when within 15 m; no more than 5 active.
- Textures 512×512 or smaller. Audio: `.ogg` for music, `.wav` for short sounds.
- Camera far limit about 50 m, with light fog to hide the edge (the boss tower must stay visible).

Check the frame rate on a real phone at **every checkpoint**, not only at the end.

## 6. Timeline (10 hours; shrink or stretch to your real time)

| Time | A — Lead | B — Characters | C — World and UI | Checkpoint |
|---|---|---|---|---|
| H0–H0:30 | Repo, project, folders, push | Clone, open project | Clone, open project | Everyone can push |
| H0:30–H2 | Controller, camera, touch joystick with capsule placeholders | Lemon Hero model | Greybox open island with spawn markers | **H2:** capsule walks around C's level on a phone |
| H2–H4 | Blade attack, health, grunt AI | Sunny Chips, Citrus Blade | HUD and scan card | **H4:** real hero in game, can beat a Sunny Chips |
| H4–H6 | Scan Finisher, boss | Devil Biscuit | Forest props and decoration | **H6: full P0 loop playable** |
| H6–H8 | P1 weapons, balance | Fizz Pop, Mad Fizzy, Noodles, Crusher, Chakram, icons | Menu, win/lose, sounds | **H8: feature freeze** |
| H8–H9 | Bug fixing, final APK | Test on phone, report bugs | Record demo video, slides | APK on two phones |
| H9–H10 | Buffer and rehearsal | Rehearsal | Rehearsal | Submit |

**Behind schedule?** Cut in this order: Fibre Whip → Chakram → boss second phase → Crusher → menu → extra decoration. Never cut the scanner; it is the idea that makes this game different.

## 7. Git: keep it simple

Everyone works on `main`. Because each person owns their folders, conflicts should be rare.

```bash
git pull --rebase          # before you start anything
git add <your folders>
git commit -m "hero: add model v1"
git pull --rebase
git push
```

- Commit small, push at least **once an hour**.
- Never `git push --force`. If git shows a conflict, stop and call A.
- Always push `.import` and `.uid` files with your assets and scripts.
- Run the game before pushing. Do not push a broken `main`.

`.gitignore`:

```
.godot/
/android/
*.apk
*.aab
*.blend1
*.keystore
.DS_Store
```

## 8. Before the hackathon day

Check the rules first: how much preparation and pre-made work is allowed.

**Everyone**
- [ ] Install Godot **4.7.2** (standard, not .NET) and Blender **5.3.1**, the same versions for all three
- [ ] Install git, set name and email, get repo access
- [ ] Set up Claude
- [ ] Do one practice push

**A**
- [ ] Project settings: renderer **Compatibility**, 1280×720, landscape, stretch mode `canvas_items`, aspect `expand`, turn on **ETC2/ASTC** texture import
- [ ] Export an empty scene to a real Android phone. Do this early; export problems found in the evening can cost the demo.

**B and C (about 1–2 hours of practice)**
- [ ] Blender: move, rotate, scale, add material, export `.glb`
- [ ] Godot: drag a `.glb` into a scene, press Play

## 9. Using Claude

### 9.1 Put this in `CLAUDE.md`

```markdown
# Lemon Hero
- Godot 4.7.2, GDScript only, Compatibility renderer, Android landscape.
- Follow GAME_DESIGN.md for gameplay and MANAGEMENT.md for folders, names, signals, sizes.
- Ask which person I am (A, B or C). Only edit that person's folders.
- One-day hackathon: choose the simplest solution that works. No plugins without A's OK.
- B and C are new to game development: explain steps simply, one at a time.
```

### 9.2 Starter prompts

**A**
> Read MANAGEMENT.md. Create the folders, `scripts/events.gd`, and a third-person CharacterBody3D player with a touch joystick, jump and dodge. Use capsule placeholders.

**B** — Claude can write Python that builds the model for you:
> I am B and new to Blender. Read MANAGEMENT.md. Write a Blender 5.3 Python script that creates Lemon Hero: a yellow lemon body, round glasses, two leaves, red cape, with separate objects Body, HandL, HandR, FootL, FootR. Follow section 5.1 and export to `assets/characters/hero.glb`. Tell me how to run it.

Run it in Blender's **Scripting** tab, look at the result, then ask for changes ("bigger glasses, rounder body"). Save the script and `.blend` in `art_source/characters/`.

**C**
> I am C and new to Godot. Read MANAGEMENT.md. Guide me step by step to build `forest.tscn` as a greybox with the spawn markers and collision from section 5.2.

> Write a Blender 5.3 Python script for a low-poly giant mushroom and a twisted tree, under 500 triangles each, exported to `assets/environment/`.

### 9.3 Tips for B and C
- One small task per prompt.
- When something fails, paste the **full error** or a screenshot.
- AI sometimes uses old Godot or Blender commands. Say your version.
- Stuck for more than **20 minutes**? Ask A.

## 10. Demo checklist

- [ ] APK installed on two phones, both charged
- [ ] 60–90 second gameplay video as backup
- [ ] Demo route: walk → combo a Sunny Chips → Scan Finisher → boss → victory with healthy alternatives
- [ ] Pitch: "FactsScan helps you understand your food. Lemon Hero makes that fun."
