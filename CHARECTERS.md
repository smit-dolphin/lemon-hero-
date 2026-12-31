# Lemon Hero — Characters

Design details and reference art for every character. Gameplay rules are in [GAME_DESIGN.md](GAME_DESIGN.md); model and export rules are in [MANAGEMENT.md](MANAGEMENT.md) section 5.1.

Health, score and grade are made-up starting values. Adjust them while testing.

## Enemy types

**Theme:** packaged snacks in the forest get corrupted and turn into monsters. All enemies share one code base and differ in numbers and one attack.

| Type | What it does in a fight | How the player beats it | Monsters |
|---|---|---|---|
| **Grunt** | Weak, comes in groups, punches | 3-hit combo | Sunny Chips, Masala Crunch (tougher) |
| **Speedster** | Dashes in, hits, runs away | Hit as it arrives | Speedy Noodles |
| **Charger** | Warns, then rushes in a line | Dodge sideways, then hit | Twisty Crunch |
| **Splitter** | Big and wide; splits when beaten | Scan Finisher stops the split | Noodle Family Pack |
| **Brute** (mini-boss) | Much health, ground slam | Jump or dodge the slam | Mad Fizzy |
| **Ranged** | Stays back and shoots | Close in between shots | Fizz Pop, Bhakharvadi (burst), Vanela Gathiya (heavy), Masala Cup (boomerang) |
| **Boss** | Final fight with three attacks | Hit while it rests | Devil Biscuit |

**Every enemy:** below 25% health it gets dizzy; tap **Scan** for the Scan Finisher.

**Waves in each zone:** grunts only → grunts plus a speedster or ranged monster → a mixed group or the brute. Never more than **5 enemies** or **2 ranged** at once.

## Build order (for B)

| Order | Character | Priority | Model |
|---|---|---|---|
| 1 | Lemon Hero | P0 | Own model |
| 2 | Sunny Chips | P0 | **Base packet** |
| 3 | Devil Biscuit | P0 | Own model (wide packet, large) |
| 4 | Bhakharvadi | P1 | Base packet + horns, tail |
| 5 | Fizz Pop | P1 | Own model (bottle) |
| 6 | Mad Fizzy | P1 | Own model (can) |
| 7 | Speedy Noodles | P1 | Base packet, square |
| 8 | Noodle Family Pack | P2 | Base packet, wide |
| 9 | Masala Cup, Vanela Gathiya | P2 | Base packet + horns, tail |
| 10 | Twisty Crunch, Masala Crunch | P2 | Base packet |

**All characters:** separate objects `Body`, `HandL`, `HandR`, `FootL`, `FootR` (no rigging), face toward -Y in Blender, one 512×512 picture for the packet front or label.

---

## Hero

### Lemon Hero (P0)

No reference sheet in the folder yet; follow the game proposal.

- **Look:** round yellow lemon, round glasses, green leaves on top, red cape, scanner band on one hand
- **Height:** 1.2 m · **Health:** 5 hearts
- **Weapons:** Citrus Blade, Peel Crusher, Vitamin Chakram, Fibre Whip
- **Moves:** 3-hit combo, jump, dodge, Scan Finisher
- **File:** `hero.glb`

---

## Boss

### Devil Biscuit (P0)

![Devil Biscuit](<charecters/devil biscuit.jpg>)

- **Look:** wide maroon and purple biscuit packet, red horns, devil tail, round glasses, one fang
- **Height:** 3.5 m · **Health:** 300 · **Score / grade:** 12 / E
- **Attacks:** ground slam (jump over it), charge (dodge sideways), crumb throw (keep moving)
- **Bad ingredient:** extreme sugar · **Better snack:** fruit and nuts
- **File:** `boss_biscuit.glb`

---

## Close-range monsters

### Sunny Chips — Grunt (P0)

![Sunny Chips](charecters/sunny_chips_sheet.jpg)

- **Look:** yellow chips packet, red ribbon, orange boots
- **Height:** 1.0 m · **Health:** 30 · **Score / grade:** 28 / D
- **Attack:** runs up and punches
- **Bad ingredient:** salt · **Better snack:** roasted makhana
- **File:** `enemy_chips.glb`

### Masala Crunch — Tough grunt (P2)

![Masala Crunch](charecters/masala_crunch_sheet.jpg)

- **Look:** dark blue wafer packet
- **Height:** 1.0 m · **Health:** 50 · **Score / grade:** 26 / D
- **Attack:** same as the grunt, more damage
- **Bad ingredient:** salt and spice · **Better snack:** roasted chana
- **File:** uses the base packet with its own picture and colours

### Speedy Noodles — Speedster (P1)

![Speedy Noodles](charecters/instant_noodles_sheet.jpg)

- **Look:** square yellow noodle packet
- **Height:** 1.0 m · **Health:** 20 · **Score / grade:** 24 / D
- **Attack:** dashes in, hits, runs away
- **Bad ingredient:** salt and refined flour · **Better snack:** vegetable poha
- **File:** `enemy_noodles.glb`

### Noodle Family Pack — Splitter (P2)

![Noodle Family Pack](charecters/instant_noodles_wide_sheet.jpg)

- **Look:** wide version of Speedy Noodles
- **Size:** 1.5 m wide · **Health:** 60 · **Score / grade:** 20 / E
- **Attack:** slow walk, leans back, then a wide spin slap
- **Special:** splits into 2 Speedy Noodles when beaten; a Scan Finisher stops the split
- **Bad ingredient:** salt and refined flour · **Better snack:** vegetable upma
- **File:** `enemy_noodle_family.glb`

### Twisty Crunch — Charger (P2)

![Twisty Crunch](charecters/twisty_crunch_sheet.jpg)

- **Look:** orange masala snack packet, two fangs
- **Height:** 1.0 m · **Health:** 40 · **Score / grade:** 22 / E
- **Attack:** warns, then rushes in a straight line
- **Bad ingredient:** spice and additives · **Better snack:** carrot and cucumber sticks
- **File:** `enemy_twisty.glb`

### Mad Fizzy — Brute, mini-boss (P1)

![Mad Fizzy](<charecters/crazy cola.jpg>)

- **Look:** large red cola can, huge mouth, horns, long arms
- **Height:** 1.6 m · **Health:** 100 · **Score / grade:** 15 / E
- **Attack:** ground slam; light hits do not push it back
- **Bad ingredient:** sugar and caffeine · **Better snack:** coconut water
- **File:** `enemy_madfizzy.glb`

---

## Long-range monsters

At most **2 ranged monsters at once**.

### Fizz Pop — Soda shooter (P1)

![Fizz Pop](charecters/soda_bottle_sheet.jpg)

- **Look:** green soda bottle with a blue cap and lemon label
- **Height:** 1.0 m · **Health:** 30 · **Score / grade:** 18 / E
- **Attack:** stays back and shoots soda bubbles
- **Bad ingredient:** sugar · **Better snack:** lemon water
- **File:** `enemy_fizzpop.glb`

### Namkeen family

Bhakharvadi, Vanela Gathiya and Masala Cup have the same shape, horns and tail, and share one ranged script.

### Bhakharvadi — Burst shooter (P1)

![Bhakharvadi](charecters/bhakharvadi_sheet.jpg)

- **Look:** pink and yellow packet, dark red horns and tail
- **Height:** 1.0 m · **Health:** 30 · **Score / grade:** 24 / D
- **Attack:** 3 spinning bhakharvadi in a quick burst
- **Bad ingredient:** oil and salt · **Better snack:** steamed dhokla
- **File:** `enemy_bhakharvadi.glb`

### Vanela Gathiya — Heavy shooter (P2)

![Vanela Gathiya](charecters/gathiya_moster.jpg)

- **Look:** teal and yellow packet, yellow horns, teal tail
- **Height:** 1.0 m · **Health:** 40 · **Score / grade:** 26 / D
- **Attack:** flashes, then fires one big shot after a delay
- **Bad ingredient:** fried in oil, salt · **Better snack:** sprout salad
- **File:** `enemy_gathiya.glb`

### Masala Cup — Boomerang thrower (P2)

![Masala Cup](charecters/masala_cup.jpg)

- **Look:** red, green and yellow packet, yellow horns, red tail
- **Height:** 1.0 m · **Health:** 30 · **Score / grade:** 25 / D
- **Attack:** throws a masala cup that flies out and comes back
- **Bad ingredient:** salt and additives · **Better snack:** roasted peanuts
- **File:** `enemy_masalacup.glb`
