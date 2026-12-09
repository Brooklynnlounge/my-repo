# Nib's Island in Unreal Engine: setup, design and build plan

The browser game (`world.html`) is the prototype. This plan rebuilds it as a
downloadable PC game in Unreal Engine 5, with the same grown-up look as the
browser game: lacquered wooden toys on a calm island, made for players of 30
and over. The characters are our own designs, not copies of any existing
game's.

Unreal runs on your own computer, so the building happens in a Claude Code
session there, connected to the Unreal editor. This file carries everything
that session needs to start.

## 1. What you need

- **A Windows 10/11 PC or an Apple Silicon Mac** with a graphics card from the
  last few years and 100 GB or more of free disk space.
- **Unreal Engine 5**, free from the Epic Games Launcher. Use a recent version
  that includes the Model Context Protocol plugin, which is how Claude controls
  the editor. Unreal is free to use. Epic takes a 5% royalty only once a game
  has earned over $1 million.
- **Claude Code on that computer**: the Claude desktop app, or `claude` in a
  terminal. The Unreal Engine skills are already on your Claude account.
- **Blender** (free), later, if you want to shape the characters by hand.

## 2. One-time setup

1. In the Epic Games Launcher, install the latest Unreal Engine 5.
2. Create a project: **Games → Third Person**, Blueprint, named `NibsIsland`.
   The template already has a character that runs and jumps, a follow camera,
   and gamepad support.
3. Let Claude control the editor:
   - **Edit → Plugins**: turn on **Model Context Protocol** and **All
     Toolsets** (`ModelContextProtocol` and `AllToolsets` in the `.uproject`
     file), then restart the editor.
   - Open the console with the backtick key (`` ` ``) and run
     `ModelContextProtocol.StartServer`, then
     `ModelContextProtocol.GenerateClientConfig ClaudeCode`. The second command
     writes the `.mcp.json` that Claude Code reads, next to the `.uproject`.
   - To start the server automatically every time, turn on its auto-start in
     Editor Preferences, or add this to
     `Saved/Config/<Platform>Editor/EditorPerProjectUserSettings.ini`:
     ```ini
     [/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]
     bAutoStartServer=True
     ```
4. Put this repository on that computer, for example with GitHub Desktop, so
   this plan is there too.
5. Open Claude Code in the Unreal project folder. Typing `/mcp` should list
   `unreal-mcp` as connected.
6. Paste the starter prompt from section 6.

Back up or commit the project before each milestone. Changes made in the editor
can't always be undone.

## 3. The characters

**Style:** lacquered wooden toys, like well-made designer toys rather than a
kids' cartoon or a blocky voxel world. Each body is a turned shape, as if made
on a wood lathe, in a satin lacquer with a soft highlight; painted dot eyes with
a glint, a touch of blush, and peg feet and props in birch with visible grain.
Calm, warm colours: olive grass, deep blue sea, birch, vermilion `#e2462c`,
cobalt `#3554c4`, pine `#2f7a5a` and saffron `#efb42b`. Text in a slab serif
(Alfa Slab One) with a plain sans (Work Sans), as in the browser game. They
still squash when they land and stretch when they jump, but with weight, like
wood: a short bounce and a soft knock, not a rubbery wobble.

| Character | Colour | Shape and personality |
| --- | --- | --- |
| **Nib** (player) | pine green `#3f8f6b` at the Sprout stage | A turned round body with a leaf on a stem and peg feet. Cheerful and determined. Wears a gold crown with a red gem once it has won a round. |
| **Pip** | rose `#f08fa0` | A small teardrop shape. Quick and nervous; hops a lot. |
| **Tumble** | saffron `#f0b64a` | A round fruit shape with a leaf. Clumsy; falls the most and laughs it off. |
| **Bram** | cobalt `#5a6fd6` | A plump body with round ears. Big, slow and steady; bumps the others out of the way. |

Nib has seven life stages, the same as `pet.py`: Egg, Wisp, Sprout, Critter,
Beast, Sage and Mythic. Each is bigger, has its own turned profile and colour,
and adds details: speckles on the egg, a curl on the wisp, the sprout leaf, then
ears, horns and a tail, a wooden head with a collar for the sage, and wings with
a halo for the mythic. `buildPet` in `world.html` has the shapes and colours.

**Animations:** idle (breathing, blinking), run (bouncy waddle), jump
(stretch), land (squash), dive (belly-flop slide), fall (flailing), stunned
(dizzy stars), win (spin, with the crown popping on), lose (flop).

**How to make them:**
1. **First:** import the ready-made models in `unreal/models/`: Nib at all
   seven stages, Pip, Tumble, Bram and the crown, as `.glb` files exported
   straight from the browser game (see `unreal/models/README.md`). Give them a
   lacquer material and do squash and stretch in code. Claude can do all of
   this through the editor, and it gets the game playable.
2. **Later, for polish:** proper models from Blender (Claude can write Blender
   scripts that turn the same profiles on a lathe), a stylised character pack from
   Fab (Epic's store; check its licence covers selling a game), or a freelance
   3D artist. Characters as polished as the big party games are usually made by
   artists.

## 4. The game

The browser game's sizes are in metres. Unreal uses centimetres, with X
forward along the course and Z up, so the numbers below are converted.

### Movement

| Setting | Value |
| --- | --- |
| Walk speed | 420 cm/s, plus 15 for each life stage |
| Gravity | 2200 cm/s² (Gravity Scale about 2.25) |
| Jump | 750 cm/s up, plus 20 for each life stage; rivals 820 |
| Coyote time | 0.12 s: you can still jump just after walking off an edge |
| Jump buffer | a jump pressed just before landing still counts |
| Dive | 850 cm/s forward, 450 up from the ground; lasts 0.5 s, then 0.28 s to recover |
| Hard landing | squash, dust puff; camera shake on big hits |

### Obstacle run

Three rivals race the player down a course over the sea. Falling in sends you
back to the last checkpoint. The HUD shows your place and time, and your best
time is saved.

| Section | Centre (X, Y) cm | Size (X × Y) cm | Notes |
| --- | --- | --- | --- |
| Start pad | 2500, 0 | 1100 × 800 | Pink. START arch over it. |
| Stepping stones | 3300, −120 · 3750, 120 · 4200, −120 | 340 × 340 each | Yellow, zig-zag. |
| Sweeper arena | 5250, 0 | 1500 × 1100 | Lilac. A bar 1040 long and 55 high spins round a pole at X 5300, at 1.7 rad/s (about 97°/s). Jump it or get knocked flying. |
| Checkpoint 1 | 6250, 0 | 500 × 800 | Pink. |
| Sliding platforms | 6750, 7200, 7650 | 300 × 300 each | Cyan. Slide sideways ±300 at 1.1, 1.35 and 1.6 rad/s, out of step with each other. |
| Checkpoint 2 | 8150, 0 | 500 × 800 | Pink. |
| Bounce pad | 8525, 0 | 250 × 400 | Green. Launches you 1400 cm/s up and 600 forward. |
| Dropping tiles | rows from X 9020, every 250 | 5 rows × 3 tiles, 240 × 240 | Shake for 1 s after the first touch, then fall. They reset each round. |
| Finish pad | 10800, 0 | 1260 × 1000 | White. Finish line at X 10450, under a FINISH arch. |

### Letter storm (45 s, on the island)

- Small letters float around the island. Walk into one to eat it.
- Giant letters fall at random spots. Each shows a red warning ring (220 cm
  radius) for 1.4 s first, 1.1 s during the gold rush.
- A falling letter knocks you back, stuns you for 1.2 s and costs you two
  letters.
- A new giant letter comes every 1.5 s at the start, speeding up to about
  0.65 s, and 0.55 s during the gold rush.
- Gold letters are worth three: 14% of letters at first, then every letter in
  the last 10 s (the gold rush).
- Most letters wins. The rivals play too, dodging shadows and chasing letters.

### Explore, crowns and saving

- **Explore:** walk around the island. Seven pedestals show every life stage,
  lit up once reached.
- **Crowns:** one for each round won. They're saved, and Nib wears them all.
- **Saved:** best race time, best storm score and crowns.

## 5. Build plan

1. **Greybox:** the Third Person template with Nib from `unreal/models/`
   (or a placeholder), the island, and the whole obstacle course working, with checkpoints and
   respawning. Playable start to finish.
2. **Rivals:** three AI racers that run the course, jump the sweeper and time
   the sliders. Place and timer on screen, finish line, results screen.
3. **Letter storm:** the second round, with letters, warning rings, knockback,
   the gold rush and rivals.
4. **Characters and feel:** the wooden-toy characters with faces, squash and
   stretch, the animations above, birch platforms, letterpress blocks for the
   storm, particles and soft marimba-like sounds.
5. **Menus and saving:** start menu, pause, results, best times and crowns
   saved, gamepad support, sound settings.
6. **Ship:** package for Windows, upload to itch.io as a download, and show it
   to people. Steam ($100 to list) once players like it.

This is weeks to months of work, even with Claude doing the editor work.
Meanwhile, the browser version is ready to launch on itch.io now (see
`launch/itch-page.md`). It's a cheap way to find out whether people like the
game while you build the bigger one.

## 6. Starter prompt

Paste this into Claude Code on your computer, in the Unreal project folder:

> I'm rebuilding my browser game Nib's Island in Unreal Engine 5. The design
> and build plan are in `unreal/PLAN.md` in my my-repo repository, and the
> original game is `world.html` in the same repository. Read both. The
> characters are ready as .glb files in `unreal/models/`. The Unreal
> editor is open with the NibsIsland project (Third Person template), connected
> through unreal-mcp. Start with milestone 1, the greybox. Tell me before
> anything that changes many assets at once, so I can save first, and stop
> after each milestone so I can play it.
