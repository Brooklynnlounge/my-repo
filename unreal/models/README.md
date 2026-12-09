# Character models

![Nib at its seven stages, then Pip, Tumble, Bram and the crown](preview.jpg)

These are the browser game's characters as 3D models, ready to bring into
Unreal. They were exported straight from `buildPet` and `crownMesh` in
`world.html`, so they have the same shapes, colours and sizes as in the game.

| File | What it is |
| --- | --- |
| `Nib_0_Egg.glb` to `Nib_6_Mythic.glb` | Nib at each life stage: Egg, Wisp, Sprout, Critter, Beast, Sage, Mythic |
| `Pip.glb`, `Tumble.glb`, `Bram.glb` | The three rivals |
| `Crown.glb` | The gold crown Nib wears after winning a round |

**Bringing them into Unreal:** drag the `.glb` files into the Content Browser,
for example into a `Characters` folder. Recent versions of Unreal 5 import
glTF files directly.

**Size:** they are at the game's own scale, in metres, which Unreal turns into
centimetres on import. That is the same scale as the numbers in `PLAN.md`.

**Which way they face:** the faces point along glTF's forward axis. If a model
faces sideways after import, rotate it inside the character Blueprint so the
face points along the Blueprint's forward arrow, the way the Third Person
template turns its own mannequin.

**Parts:** each model keeps its pieces separate: `body`, the eyes, cheeks and
details (`part_1`, `part_2` and so on), and, on the ones that stand, `leg_L` and
`leg_R`, each with a `_peg` and a `_foot`. The legs can then swing when the
character walks, as they do in the browser game. The pivot is at ground level, under the feet.

**Materials:** plain colours with a satin finish. The cheeks are a soft
see-through blush that ignores lighting. For the full lacquered look, give the
bodies a glossy Unreal material in the same colour.

The models are simple and light (about 5,000 to 7,000 triangles each), so they
are fine for the first playable version. For extra polish later, see "How to
make them" in `PLAN.md`.
