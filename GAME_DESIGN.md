# Lemon Hero — Game Design

**Platform: Android phone, landscape, touch only. World: mini open world.**

**New to games? Start here.** Read sections 1 to 5 (about 10 minutes). Then open [MANAGEMENT.md](MANAGEMENT.md) for your own job, file names and rules.

**Words used here**
- **Enemy:** a monster that attacks you.
- **Boss:** the big final monster.
- **Spawn point:** the spot where something appears.
- **P0 / P1 / P2:** must have / should have / nice to have.

## 1. The game

A small 3D mobile adventure in a bright, chunky fantasy forest. The look and feel is inspired by Kirby 64 (round shapes, soft colours, easy controls), with all-original characters and levels.

The forest is a **mini open world**: one open island you can roam freely, with three monster zones. Visit them in any order.

**Goal:** free 3 Forest Seeds → the boss gate opens → beat Devil Biscuit → the forest turns colourful again.

A full play takes about **5 minutes**.

## 2. Camera and controls

The camera sits behind and above the hero at a **fixed angle** and follows. The player never turns it. Two thumbs are enough.

| Control | Where on screen | What it does |
|---|---|---|
| Joystick | Left half: appears where the thumb touches | Move in any direction |
| Attack | Bottom right, biggest | Hit; the hero turns to the nearest monster by itself |
| Jump | Right | Jump |
| Dodge | Right | Quick dash, safe for 0.4 s |
| Scan | Right; lights up when a monster is near | Hold to scan |
| Weapon | Top right | Switch weapon (only when you have two or more) |
| Pause | Top, or the Android back button | Pause menu |

**Phone rules**
- Buttons at least 120 px and text at least 24 px (on a 1280×720 screen).
- Keep buttons away from the screen edges and camera notch.
- The game pauses when a call comes in or the app is hidden.
- Moving, attacking and jumping must work at the same time.

## 3. Core mechanics

**The loop:** see a monster → scan it → its weak point glows → hit it → collect the reward.

- **Hero:** 5 hearts. Each hit takes 1. At 0, restart at the clearing; freed seeds stay.
- **Scan:** hold for 1 second within 6 m. A card shows name, score out of 100, grade A to E, the bad ingredient and a better snack.
- **Weak point:** after a scan, hits do **2× damage**. The boss takes no damage until scanned.
- **Seeds:** beat all monsters in an area and its seed appears.
- **Healing:** beaten monsters sometimes drop a fruit that gives back 1 heart.
- **Weapons:** you start with the Citrus Blade. Seeds give new weapons.

## 4. Enemy types

All monsters are made-up packaged foods. All three small enemies share one code base and differ in numbers and one attack.

| Enemy | Looks like | What it does | Health | Score / grade | Bad ingredient | Priority |
|---|---|---|---|---|---|---|
| **Chip Chomper** | Angry crisp packet | Runs at you and bites | 30 | 28 / D | Too much salt | P0 |
| **Fizz Popper** | Shaking soda can | Stays back, shoots bubbles | 30 | 15 / E | Too much sugar | P1 |
| **Gummy Brute** | Big jelly candy | Slow, jumps and lands hard | 60 | 20 / E | Artificial colour | P1 |

### Boss: Devil Biscuit (P0)

About 3.5 m tall, chocolate biscuit with a sugar cream centre (the weak point). Health 300. Score 12, grade E.

| Attack | Warning | How to avoid |
|---|---|---|
| Ground slam (ring spreads out) | Jumps up | Jump over the ring |
| Charge | Shakes, flashes red | Dodge sideways |
| Crumb throw (3 crumbs, P1) | Leans back | Keep moving |

After each attack it rests for 2 seconds with the centre open. That is the time to hit.

## 5. Map: mini open world

One island, about **60 m × 70 m**, with **no corridors**. The player walks anywhere. Zones are marked by landmarks and ground colour, not walls. "North" means up on the screen.

```
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
   ~           [ BOSS ARENA ]                 ~
   ~          behind the BOSS GATE            ~
   ~   CANDY SWAMP            MUSHROOM GROVE  ~
   ~    Gummy Brute            Chip Chomper   ~
   ~      Seed 3                 Seed 1       ~
   ~              CLEARING (start)            ~
   ~             Great lemon tree             ~
   ~                                          ~
   ~               FIZZY FALLS                ~
   ~          Fizz Popper · Seed 2            ~
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
                  water all around
```

| Zone | Size | Landmark | Enemies | Reward | Priority |
|---|---|---|---|---|---|
| Clearing | 18 m | Great lemon tree | none | — | P0 |
| Mushroom Grove | 16 m | Giant red mushroom | 3 Chompers | Peel Crusher | P0 |
| Boss arena | 22 m | Biscuit tower (visible from everywhere) | Devil Biscuit | Victory | P0 |
| Fizzy Falls | 16 m | Orange waterfall | 3 Poppers | Vitamin Chakram | P1 |
| Candy Swamp | 16 m | Candy-cane arch | 2 Brutes | Fibre Whip | P1 |

**Finding your way:** an arrow at the screen edge points to the nearest seed, then to the boss gate.

**Exploring:** a few fruits (+1 heart) are hidden behind trees and rocks (P1).

**If only P0 is finished:** the whole island is walkable, one zone has monsters, one seed opens the gate. The game is still complete.

Water and rocks around the edge stop the player leaving. A weapon reward is added only if that weapon is built.

## 6. What it looks and sounds like

- Low-poly, rounded shapes, flat bright colours.
- Corrupted areas are purple and grey; after the seed is freed they turn green.
- Every monster must be recognisable by its outline and main colour.
- Cheerful music in the clearing, faster music for the boss.

## 7. What we are not building

Story cutscenes, saving, inventory, dialogue, multiplayer, manual camera, more levels, iOS.

## 8. Decisions

| Question | Decision |
|---|---|
| Platform | **Decided:** Android mobile |
| World | **Decided:** mini open world, free 3D movement |
| Zones | Proposed: 3 zones + boss, Mushroom Grove first |
| Small enemies | Proposed: 3 types, Chip Chomper first |
| New weapons | Proposed: unlocked by seeds |
