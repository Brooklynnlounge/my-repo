# pet

A digital pet that grows on the characters you type to Claude.

Hook it into Claude Code and every prompt you write feeds it. Characters make it
bigger, new words make it wiser, showing up day after day builds a bond, and
going quiet makes it sleepy.

```
      \ | /
     .--v--.
    /       \
    |  ^ ^  |
    \  \_/  /
     `-o-o-'

  Nib the Sprout  (12d old, radiant)

  size    [##################------]  6,529 chars
  energy  [########################]  100%
  wisdom  1,204 distinct words of 8,915
  bond    9d streak  (best 9d, 214 prompts)

  1,471 characters to Critter
```

One file, standard library only, no dependencies. State is a single small JSON
file at `~/.claude/pet/state.json`.

## Setup

```sh
python3 pet.py install    # adds the hook to ~/.claude/settings.json
```

Then start a new Claude Code session and type. After each prompt you'll see a
line like:

```
[pet] * Nib the Sprout | 6,529 chars | 1,471 to Critter | radiant, 9d streak
```

`install` backs up your existing settings to `settings.json.bak` first and
leaves everything else in the file untouched. Use `--project` to install into
`./.claude/settings.json` instead, and `python3 pet.py uninstall` to remove it.

## Commands

| Command | What it does |
| --- | --- |
| `pet.py status` | Look at your pet |
| `pet.py share` | Get a link to view it on your phone |
| `pet.py world` | Get a link to its 3D island |
| `pet.py gallery` | See every life stage |
| `pet.py name Mochi` | Rename it |
| `pet.py feed --text "..."` | Feed it by hand |
| `pet.py install` / `uninstall` | Wire the hook up or take it down |
| `pet.py reset --yes` | Start over from an egg |

## On your phone

`pet.py share` prints a link to a 2D version of your pet, drawn in the style of
Chrome's offline dinosaur game — open it on your phone and add it to your home
screen.

```sh
python3 pet.py share
```

Your pet runs across a scrolling desert. Press space (or tap) to make it jump
the cacti. It never dies: a cactus it clips just makes it stumble and carry on.

The growth is the point, so it is drawn rather than described. Each stage is a
larger pixel creature than the last — 10x11 pixels as an Egg, 26x20 as a
Mythic — and it also scales smoothly *within* a stage, so every prompt you type
makes it visibly a little bigger.

The pet rides *inside* the link, in the part after the `#` that browsers never
send to a server. There is nothing to sign up for, no server to keep running,
and your vocabulary list never leaves your machine — only its size does.

The trade-off: a link is a snapshot. Growth freezes at the moment you made it,
so run `share` again for fresher numbers. Energy and mood are the exception —
the page recomputes those live from the last-fed time, so your pet still gets
sleepy in your pocket.

## In 3D

`pet.py world` prints a link to **Nib's Island** (`world.html`), a small 3D game
built on the same link format as `share`.

```sh
python3 pet.py world
```

Your pet is a small lacquered wooden toy, turned like a lathe piece: each stage
has its own shape and details, and it grows with progress within the stage. The
island is a calm, grown-up toy box of birch, olive and deep blue, set in a slab
serif. A menu opens first: pick a round, or just explore.
Walk with WASD or the arrows (an on-screen stick on phones), or click or tap the
ground to walk there; jump with space, dive with shift, and drag to turn the
camera. Esc or the *Menu* button brings the menu back, and it has a sound
switch. A ring of seven pedestals shows every life stage: the ones you have
reached are lit in colour, the rest are ghosts with the character count they
need. The sky follows energy, from bright day to dusk to a starry night, and a
faint pet dozes with a `z Z` over its head.

Off the island's north edge, an **obstacle run** stretches out over the sea.
Start it from the menu, by clicking the course, by walking under the START arch,
or with R, and race three rival critters: zig-zag stepping stones, a spinning
sweeper bar to jump, sliding platforms, a bounce pad and a field of tiles that
drop away a moment after you step on them. Falling in the sea sends you back to
the last checkpoint. Your place and time show as you run, and your best time is
kept in the browser.

**Letter storm** (from the menu, or T) is a 45-second scramble on the island:
giant letterpress blocks fall from the sky, each with a shadow to dodge, and you race the
rivals to eat the most. Gold letters count three, getting squashed drops two of
yours, and the last ten seconds are a gold rush where every letter is gold.

Three riding rounds sit around the island, each with its own venue. **Ice
skating** is three laps of a frozen pond against the rivals. **Skateboard** is a
minute in a skate park with kickers, a funbox and two rails: airs, half-turn
spins, grabs and rail grinds all score points, and the most points wins.
**Snowboard** is a race down a mountain gully past pines, with kickers to jump.
In the races, a clean trick gives a burst of speed. On all three: A and D (or
left and right) steer, W pushes, S brakes, space jumps, A and D in the air spin
and shift grabs. Land facing along your line or you fall. On phones, the stick
steers and pushes, and the buttons become Jump and Grab.

Win any round to earn a crown, which your pet then wears.

### On itch.io

`python3 build_itch.py` packages the game as `dist/nibs-island-itch.zip`, with
three.js and the two fonts bundled from `vendor/` so it runs with nothing loaded from
the web. `launch/` holds a cover image, screenshots, the store page text and a
script for a short clip: see [`launch/itch-page.md`](launch/itch-page.md).

## How it grows

**Size** comes from the total characters you've typed, and drives the seven life
stages:

| Stage | Characters |
| --- | --- |
| Egg | 0 |
| Wisp | 500 |
| Sprout | 2,000 |
| Critter | 8,000 |
| Beast | 25,000 |
| Sage | 75,000 |
| Mythic | 200,000 |

**Wisdom** counts the distinct words it has seen, up to 3,000.

**Bond** is your streak of consecutive days talking to Claude.

**Energy** refills to 100% every time you send a prompt and drains at 2 points
an hour, so it sleeps through the night and looks faint after about two days of
silence. Its face changes with energy: `^ ^` radiant, `o o` content, `- -`
sleepy, `x x` faint.

## Notes

- The hook swallows every error and always exits 0, so it can never interfere
  with a prompt reaching Claude.
- Set `PET_QUIET=1` to grow the pet silently, without the status line.
- Set `PET_STATE=/path/to/state.json` to keep the pet somewhere else.
- The status line goes into the conversation as context, which is how Claude
  gets to meet your pet too.

## Tests

```sh
python3 -m unittest -v
```
