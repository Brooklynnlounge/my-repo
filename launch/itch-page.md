# Launching Nib's Island on itch.io

Everything you need to put the game up as a free, pay-what-you-want browser game.
Start it as a **draft** page, play it there on your computer and your phone, then
make it public.

## 1. Build the upload

```sh
python3 build_itch.py
```

This writes `dist/nibs-island-itch.zip`: the game as `index.html` with three.js
and its two fonts bundled in, so it loads nothing from the internet. Rebuild it
whenever `world.html` changes.

## 2. Fill in the itch.io form

Make a free account at itch.io, then choose **Upload new project**. Field names
on the form may differ a little.

| Field | What to enter |
| --- | --- |
| Title | Nib's Island |
| Project URL | `nibs-island` |
| Short description or tagline | A short break on a small island. A calm 3D party game with wooden toys: race rivals, dodge falling letterpress blocks, skate, skateboard and snowboard, win crowns. |
| Classification | Games |
| Kind of project | HTML |
| Release status | In development (it invites feedback; switch to Released later) |
| Pricing | $0 or donate, suggested donation $2 |
| Uploads | `dist/nibs-island-itch.zip`, ticked as *played in the browser* |
| Embed options | Embed in page, 960 × 600, fullscreen button on, mobile friendly on |
| Genre | Platformer |
| Tags | 3D, party game, platformer, casual, cozy, relaxing, virtual pet, skateboarding, snowboarding, toys |
| Generative AI question, if asked | Yes. The code was written with an AI assistant (Claude), and so was this description if you use it as is. Tick those boxes honestly; the art is made in code, not generated images. |
| Cover image | `launch/cover.png` |
| Screenshots | `launch/screenshot-1` to `-6` |
| Comments | On |
| Visibility | Draft, until you have played it on the page |

Donations go to you through your itch.io payout settings (PayPal or Stripe),
which you only need to set up if you take payments. itch.io keeps a share
that you choose (10% by default).

## 3. Description (paste into the body)

> **Nib's Island** is a short break on a small island: a calm 3D party game
> starring Nib, a lacquered wooden toy, and three wooden rivals. Rounds take a
> minute or two, so it fits into a coffee break.
>
> **Obstacle run.** Race Pip, Tumble and Bram over the sea: zig-zag stepping
> stones, a spinning sweeper bar, sliding platforms, a bounce pad, and tiles
> that drop away under your feet. Fall in and you're back at the last checkpoint.
>
> **Letter storm.** Forty-five seconds on the island while giant letterpress
> blocks thud down from the sky. Watch their shadows, step aside, and collect
> more of the small wooden letters than your rivals. Gold letters are worth three, getting squashed costs you two, and the
> last ten seconds are a gold rush.
>
> **Ice skating.** Three laps of a frozen pond, racing the others.
>
> **Skateboard.** A minute in the skate park: kickers, a funbox and two rails.
> Airs, spins, grabs and grinds score points; the most points wins.
>
> **Snowboard.** Race down a mountain gully between the pines and hit the
> kickers. A clean trick gives you a burst of speed.
>
> **Explore.** Roam the island and visit the seven life stages a pet can grow
> through, from Egg to Mythic.
>
> Win a round to earn a crown; Nib wears a gold one, and the menu keeps count.
>
> **Controls**
> - Keyboard: WASD or arrows to move (or click the ground), Space to jump,
>   Shift to dive, drag to turn the camera, Esc for the menu.
>   R starts a race and T starts a storm.
> - Riding: A and D steer, W pushes, S brakes, Space jumps, A and D in the air
>   spin, Shift grabs.
> - Phone: on-screen stick, Jump and Dive buttons, tap the ground to walk.
>   When riding, the stick steers and the buttons are Jump and Grab.
>
> Plays in the browser on desktop and phones. Sound is on by default; switch it
> off in the menu. Best times and crowns are saved in your browser.
>
> **Credits:** built with three.js (MIT licence). Fonts: Alfa Slab One by the
> Alfa Slab One Project Authors and Work Sans by the Work Sans Project Authors,
> both under the SIL Open Font Licence. All three licences are in the download.

## 4. A 25-second clip

Record it vertical (9:16) for TikTok, YouTube Shorts and Reels. The game works
held upright on a phone, so the easiest way is to play it on your phone and use
the phone's own screen recorder (on iPhone it's in Control Centre, on Android in
Quick Settings), with sound on. Record a few takes and cut the best moments
together in CapCut or your phone's editor.

| Time | Show | Text on screen |
| --- | --- | --- |
| 0–2 s | Letter storm: a giant letterpress block thuds down right next to Nib | my wooden pet vs a storm of GIANT letters |
| 2–6 s | Nib collecting letters, the gold rush message popping up | collect the most letters to win |
| 6–9 s | Get squashed on purpose: the "Squashed!" moment, dizzy stars | …don't get squashed |
| 9–16 s | Obstacle run: 3-2-1 GO, jump the spinning sweeper, dive onto a platform | then race 3 rivals over the sea |
| 16–19 s | A fall into the sea: "Splash! Back to the checkpoint" | it's harder than it looks |
| 19–23 s | The win screen, then Nib wearing its crown | win = crown 👑 |
| 23–25 s | The menu with the title | Nib's Island · free in your browser · link in bio |

The first two seconds decide whether people keep watching, so open on the
biggest moment, not the menu.

**Caption:** I made a calm little 3D party game with wooden toys 🏝️ Free to
play in your browser, link in bio.

**Hashtags:** #indiegame #gamedev #indiedev #browsergame #cozygames #partygame

Put the itch.io link in your profile bio, since most apps don't make links in
captions clickable.

## 5. What to watch

- Post two or three different cuts over a week, such as a storm-only clip and
  a fail compilation from the obstacle run. Different cuts reach different
  people.
- itch.io's analytics show views, plays and donations. Give it about two
  weeks before you judge it.
- Read the comments. What people ask for (more courses, more pets, playing
  with friends) tells you what to build next, and what they might pay for.
