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
| Scan | Right; lights up when a monster is dizzy | One tap for the Scan Finisher |
| Weapon | Top right | Switch weapon (only when you have two or more) |
| Pause | Top, or the Android back button | Pause menu |

**Phone rules**
- Buttons at least 120 px and text at least 24 px (on a 1280×720 screen).
- Keep buttons away from the screen edges and camera notch.
- The game pauses when a call comes in or the app is hidden.
- Moving, attacking and jumping must work at the same time.

## 3. Core mechanics

**The loop:** hit monsters with combos → one gets dizzy → tap Scan to finish it → collect the fruit and seed.

- **Hero:** 5 hearts. Each hit takes 1. At 0, restart at the clearing; freed seeds stay.
- **Scan Finisher:** below 25% health a monster is dizzy for 4 seconds and shows a scan icon. Tap Scan within 6 m: the hero dashes in, scans it and bursts it, dropping a healthy fruit. Normal hits can also finish it, but then no fruit drops.
- **Scan card:** during the finisher a small card shows name, score out of 100, grade A to E, the bad ingredient and a better snack. The fight does not pause.
- **Seeds:** beat all monsters in an area and its seed appears.
- **Healing:** fruit from a Scan Finisher gives back 1 heart.
- **Weapons:** you start with the Citrus Blade. Seeds give new weapons.

## 4. Enemy types

**Theme:** packaged snacks in the forest get corrupted and turn into monsters. All enemies share one code base and differ in numbers and one attack. Art sheets are in [charecters/](charecters/).

| Category | Monster | How it fights | Health | Score / grade | Bad ingredient | Priority |
|---|---|---|---|---|---|---|
| **Grunt** | Sunny Chips | Runs up and punches | 30 | 28 / D | Salt | P0 |
| **Speedster** | Speedy Noodles | Dashes in, hits, runs away | 20 | 24 / D | Salt and refined flour | P1 |
| **Ranged** | Fizz Pop bottle | Stays back, shoots soda bubbles | 30 | 18 / E | Sugar | P1 |
| **Charger** | Twisty Crunch | Warns, then rushes in a line | 40 | 22 / E | Spice and additives | P2 |
| **Brute** (mini-boss) | Mad Fizzy can | Ground slam; light hits do not push it back | 100 | 15 / E | Sugar and caffeine | P1 |
| **Splitter** | Noodle Family Pack (wide) | Slow; wide spin slap; splits into 2 Speedy Noodles | 60 | 20 / E | Salt and refined flour | P2 |
| **Ranged: burst** | Bhakharvadi | Fires 3 spinning bhakharvadi quickly | 30 | 24 / D | Oil and salt | P1 |
| **Ranged: heavy** | Vanela Gathiya | Flashes, then fires one big shot after a delay | 40 | 26 / D | Fried in oil, salt | P2 |
| **Ranged: boomerang** | Masala Cup | Throws a masala cup that flies out and comes back | 30 | 25 / D | Salt and additives | P2 |

**Namkeen family:** Bhakharvadi, Vanela Gathiya and Masala Cup share one ranged script; only the shot differs. Allow at most 2 ranged monsters at once (Fizz Pop included). Build Bhakharvadi first, then Masala Cup (reuse the Vitamin Chakram flight code), then Gathiya.

**Noodle Family Pack:** about 1.5 m wide, appears in wave 3 of Fizzy Falls. It leans back before its spin slap, so dodge out of range. When beaten by normal hits it splits into 2 Speedy Noodles. A **Scan Finisher** stops the split. It counts as 2 toward the limit of 5.

**Masala Crunch** (P2) is a tougher blue grunt: the grunt code with 50 health and more damage.

**Waves in each zone:** wave 1 grunts only → wave 2 grunts plus a speedster or ranged monster → wave 3 a mixed group or the brute. Never more than 5 at once. A wave type that is not built yet is replaced by grunts.

### Boss: Devil Biscuit (P0)

About 3.5 m tall, chocolate biscuit with a sugar cream centre. Health 300. Score 12, grade E.

| Attack | Warning | How to avoid |
|---|---|---|
| Ground slam (ring spreads out) | Jumps up | Jump over the ring |
| Charge | Shakes, flashes red | Dodge sideways |
| Crumb throw (3 crumbs, P1) | Leans back | Keep moving |

After each attack it rests for 2 seconds. That is the time to hit. The fight ends with a Scan Finisher: at low health the boss stays dizzy until you tap Scan.

## 5. Map: mini open world

One island, about **60 m × 70 m**, with **no corridors**. The player walks anywhere. Zones are marked by landmarks and ground colour, not walls. "North" means up on the screen.

```
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
   ~           [ BOSS ARENA ]                 ~
   ~          behind the BOSS GATE            ~
   ~   CANDY SWAMP            MUSHROOM GROVE  ~
   ~    Mad Fizzy              Sunny Chips    ~
   ~      Seed 3                 Seed 1       ~
   ~              CLEARING (start)            ~
   ~             Great lemon tree             ~
   ~                                          ~
   ~               FIZZY FALLS                ~
   ~        Fizz Pop, Noodles · Seed 2        ~
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
                  water all around
```

| Zone | Size | Landmark | Enemies | Reward | Priority |
|---|---|---|---|---|---|
| Clearing | 18 m | Great lemon tree | none | — | P0 |
| Mushroom Grove | 16 m | Giant red mushroom | Sunny Chips waves | Peel Crusher | P0 |
| Boss arena | 22 m | Biscuit tower (visible from everywhere) | Devil Biscuit | Victory | P0 |
| Fizzy Falls | 16 m | Orange waterfall | Fizz Pop, Speedy Noodles, chips | Vitamin Chakram | P1 |
| Candy Swamp | 16 m | Candy-cane arch | Twisty Crunch, chips, then Mad Fizzy | Fibre Whip | P1 |

**Finding your way:** an arrow at the screen edge points to the nearest seed, then to the boss gate.

**Exploring:** a few fruits (+1 heart) are hidden behind trees and rocks (P1).

**If only P0 is finished:** the whole island is walkable, one zone has monsters, one seed opens the gate. The game is still complete.

Water and rocks around the edge stop the player leaving. A weapon reward is added only if that weapon is built.

## 6. What it looks and sounds like

- Low-poly, rounded shapes, flat bright colours. Monster packet fronts use one 512×512 picture each.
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
| Small enemies | Sunny Chips first, then Fizz Pop, Mad Fizzy, Speedy Noodles; Twisty Crunch and Masala Crunch if time |
| New weapons | Proposed: unlocked by seeds |

## 9. Ideas

### Character animations (in code, no rigging)

- **B** builds each character as separate pieces (`Body`, `HandL`, `HandR`, `FootL`, `FootR`) and exports it as a `.glb`.
- **A** moves those pieces in Godot with tweens or a small script.

| Animation | How it works |
|---|---|
| Idle | Body gently bobs and squashes |
| Run | Feet step in turn, hands swing |
| Jump | Stretch going up, squash on landing |
| Attack (3-hit) | Hand and weapon swing; bigger swing on the third hit |
| Dodge | Quick roll or lean with a dash |
| Hit | Flash and short knockback |
| Dizzy | Wobble, with a scan icon above |
| Death / finisher | Spin, shrink and burst into particles |

Write **one animation script** and reuse it for the hero and every enemy, as long as their pieces have the same names. Enemies without hands or feet, like a bottle or packet, just bob, squash and tilt.

**Later, if smoother limbs are wanted:** rig only the hero in Blender and keep enemies code-animated.

### Core concept: heal the infected packets

**Junk food made the forest sick. Scanning shows the truth and turns infected packets into healthy ones, which heals the forest.**

Food packets in the forest are infected and have become monsters. Lemon Hero does not destroy them; the hero cures them. The hand band is FactsScan.

**Loop:** fight an infected packet → it gets dizzy → tap **Scan** → see its score, grade, bad ingredient and healthier alternative → it turns into the **clean, non-infected version** → that part of the forest turns green.

| Before the scan (infected) | After the scan (cured) |
|---|---|
| Angry face, horns or tail | Smiling face, no horns or tail |
| Junk food on the packet | The healthier alternative on the packet |
| Attacks the player | Cheers, drops a healing fruit and hops away |
| Purple and grey ground around it | Green ground and flowers |

- **Devil Biscuit** is the biggest source of the infection. Curing it restores the whole forest.
- **Real app link:** before starting, the player scans or picks a real A or B product and gets a shield named after it. Real products never appear as monsters.
- **Ending:** "You healed the forest. Now check your own food." with a **Get FactsScan** button.

**Art (B):** reuse the same model for the cured version. Swap the packet picture and face, and hide the horns and tail.

**Build first:** one forest, Citrus Blade, Sunny Chips, one ranged monster and Devil Biscuit. Polish the moment a packet is cured.

### Healthy Scan Badges (charms)

**Status:** idea, liked. Borrowed from Hollow Knight's charms.

**Cure a monster with a Scan Finisher and you collect the badge of its healthier food.** A badge gives a small power. This rewards scanning over just hitting.

- The badge is earned the first time you scan that monster type. A monster that splits or falls to normal hits gives none.
- The hero wears **2 badges** at a time, so the player has to choose.
- Change badges from the Pause menu.
- The badge card shows the food and one line on why it is the better choice.

| Badge | Scan this monster | Power (starting values) |
|---|---|---|
| Roasted Makhana | Sunny Chips | Move 10% faster |
| Veggie Poha | Speedy Noodles | Dodge is ready sooner |
| Steamed Dhokla | Bhakharvadi | Jump higher |
| Carrot Sticks | Twisty Crunch | Scan reaches 2 m further |
| Veggie Upma | Noodle Family Pack | 1 extra heart |
| Coconut Water | Mad Fizzy | Healing fruit gives 2 hearts |

**Build small first:** two badges (Makhana and Poha), put on automatically, with no menu. Add choosing later.

**Keep in mind:** there is no saving, so badges last for one play. Choosing badges is a small inventory, which section 7 leaves out, so the team has to agree before building the menu.
