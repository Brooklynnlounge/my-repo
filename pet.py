#!/usr/bin/env python3
"""A digital pet that grows on the characters you type to Claude.

Hook it into Claude Code's UserPromptSubmit event and every prompt you write
feeds it: characters make it bigger, new words make it wiser, showing up day
after day makes it bond with you, and silence makes it sleepy.

    python3 pet.py install    # add the hook to your Claude Code settings
    python3 pet.py status     # look at your pet
    python3 pet.py gallery    # see every life stage

Standard library only. State lives in one small JSON file.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

STATE_VERSION = 1
VOCAB_CAP = 3000
PHONE_URL = "https://claude.ai/code/artifact/9f820d91-c13d-429a-aa02-7b39ce41b5b1"
WORLD_URL = "https://claude.ai/artifact/T3yX1ttrEECaBoYRkPUiqR"
ENERGY_DRAIN_PER_HOUR = 2.0
WORD_RE = re.compile(r"[a-z][a-z0-9'-]*")

# Cumulative characters typed, and the name of the stage it unlocks.
STAGES: list[tuple[int, str]] = [
    (0, "Egg"),
    (500, "Wisp"),
    (2_000, "Sprout"),
    (8_000, "Critter"),
    (25_000, "Beast"),
    (75_000, "Sage"),
    (200_000, "Mythic"),
]

BADGES = ["(o)", "~", "*", "^", "#", "@", "%"]

# {E} is a 3-character face, {M} a 3-character mouth. Sprites do not need to
# align with each other, only with themselves.
SPRITES: list[str] = [
    # Egg
    r"""
   .-----.
  /  ' '  \
  |  {E}  |
  \  {M}  /
   `-----'
""",
    # Wisp
    r"""
     ,
   .-'---.
  /       \
  |  {E}  |
  \  {M}  /
   `--v--'
""",
    # Sprout
    r"""
    \ | /
   .--v--.
  /       \
  |  {E}  |
  \  {M}  /
   `-o-o-'
""",
    # Critter
    r"""
    /\_/\
   .-----.
 <(       )>
  |  {E}  |
  \  {M}  /
   `-o-o-'
""",
    # Beast
    r"""
   \\_ _//
   .-----.
 <(       )>
  |  {E}  |
  \  {M}  /
   `-U-U-'
""",
    # Sage
    r"""
   ,=====,
   .-----.
 <(       )>
  |  {E}  |
  \  {M}  /
  /`-----'\
 '   ~ ~   `
""",
    # Mythic
    r"""
  *   ,===,   *
   \\ .-----. //
    <(       )>
     |  {E}  |
     \  {M}  /
    // `---' \\
   *    ^ ^    *
""",
]

# energy floor -> (label, eyes, mouth)
MOODS: list[tuple[float, str, str, str]] = [
    (75, "radiant", "^ ^", r"\_/"),
    (45, "content", "o o", "---"),
    (15, "sleepy", "- -", "~~~"),
    (0, "faint", "x x", "..."),
]


# --------------------------------------------------------------------------
# state
# --------------------------------------------------------------------------

def state_path() -> Path:
    """Where the pet lives. PET_STATE wins, then PET_HOME, then ~/.claude/pet."""
    override = os.environ.get("PET_STATE")
    if override:
        return Path(override).expanduser()
    home = os.environ.get("PET_HOME")
    base = Path(home).expanduser() if home else Path.home() / ".claude" / "pet"
    return base / "state.json"


def new_state() -> dict:
    return {
        "version": STATE_VERSION,
        "name": "Nib",
        "born": time.time(),
        "chars": 0,
        "words": 0,
        "prompts": 0,
        "vocab": [],
        "last_fed": 0.0,
        "last_day": "",
        "streak": 0,
        "best_streak": 0,
    }


def load_state(path: Path | None = None) -> dict:
    path = path or state_path()
    state = new_state()
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return state
    if isinstance(stored, dict):
        state.update({k: v for k, v in stored.items() if k in state})
    return state


def save_state(state: dict, path: Path | None = None) -> None:
    path = path or state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".pet-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# --------------------------------------------------------------------------
# growth
# --------------------------------------------------------------------------

def stage_index(chars: int) -> int:
    idx = 0
    for i, (threshold, _) in enumerate(STAGES):
        if chars >= threshold:
            idx = i
    return idx


def stage_name(chars: int) -> str:
    return STAGES[stage_index(chars)][1]


def next_stage(chars: int) -> tuple[str, int] | None:
    """(name, characters still needed) for the next stage, or None at the cap."""
    idx = stage_index(chars)
    if idx + 1 >= len(STAGES):
        return None
    threshold, name = STAGES[idx + 1]
    return name, threshold - chars


def stage_progress(chars: int) -> float:
    """How far through the current stage, 0.0 to 1.0."""
    idx = stage_index(chars)
    if idx + 1 >= len(STAGES):
        return 1.0
    floor = STAGES[idx][0]
    ceiling = STAGES[idx + 1][0]
    return (chars - floor) / (ceiling - floor)


def energy(state: dict, now: float | None = None) -> float:
    """Full after a prompt, draining steadily while you stay quiet."""
    now = time.time() if now is None else now
    last = state.get("last_fed") or 0.0
    if not last:
        return 0.0
    hours = max(0.0, (now - last) / 3600.0)
    return max(0.0, min(100.0, 100.0 - hours * ENERGY_DRAIN_PER_HOUR))


def mood(state: dict, now: float | None = None) -> tuple[str, str, str]:
    """(label, eyes, mouth) for the pet's current energy."""
    level = energy(state, now)
    for floor, label, eyes, mouth in MOODS:
        if level >= floor:
            return label, eyes, mouth
    return MOODS[-1][1:]


def tokenize(text: str) -> list[str]:
    return [w for w in WORD_RE.findall(text.lower()) if 2 <= len(w) <= 30]


def bump_streak(state: dict, today: date | None = None) -> None:
    today = today or date.today()
    last = state.get("last_day") or ""
    if last == today.isoformat():
        return
    if last == (today - timedelta(days=1)).isoformat():
        state["streak"] = int(state.get("streak") or 0) + 1
    else:
        state["streak"] = 1
    state["last_day"] = today.isoformat()
    state["best_streak"] = max(int(state.get("best_streak") or 0), state["streak"])


def feed(state: dict, text: str, now: float | None = None,
         today: date | None = None) -> dict:
    """Grow the pet on one prompt. Returns a summary of what changed."""
    now = time.time() if now is None else now
    before = stage_index(int(state.get("chars") or 0))

    words = tokenize(text)
    vocab = set(state.get("vocab") or [])
    learned = 0
    if len(vocab) < VOCAB_CAP:
        for word in words:
            if word not in vocab:
                vocab.add(word)
                learned += 1
                if len(vocab) >= VOCAB_CAP:
                    break

    state["chars"] = int(state.get("chars") or 0) + len(text)
    state["words"] = int(state.get("words") or 0) + len(words)
    state["prompts"] = int(state.get("prompts") or 0) + 1
    state["vocab"] = sorted(vocab)
    state["last_fed"] = now
    bump_streak(state, today)

    after = stage_index(state["chars"])
    return {
        "gained": len(text),
        "learned": learned,
        "evolved": STAGES[after][1] if after > before else None,
    }


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------

def sprite(state: dict, now: float | None = None) -> str:
    idx = stage_index(int(state.get("chars") or 0))
    _, eyes, mouth = mood(state, now)
    if idx == 0:  # still in the shell, no face yet
        eyes, mouth = ". .", "___"
    return SPRITES[idx].strip("\n").replace("{E}", eyes).replace("{M}", mouth)


def bar(fraction: float, width: int = 24) -> str:
    filled = max(0, min(width, round(fraction * width)))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def age_days(state: dict, now: float | None = None) -> int:
    now = time.time() if now is None else now
    born = state.get("born") or now
    return max(0, int((now - born) // 86400))


def one_liner(state: dict, result: dict | None = None,
              now: float | None = None) -> str:
    """The compact line the hook prints back into the conversation."""
    chars = int(state.get("chars") or 0)
    label, _, _ = mood(state, now)
    parts = [
        f"{BADGES[stage_index(chars)]} {state.get('name', 'Nib')} the {stage_name(chars)}",
        f"{chars:,} chars",
    ]
    nxt = next_stage(chars)
    if nxt:
        parts.append(f"{nxt[1]:,} to {nxt[0]}")
    else:
        parts.append("fully grown")
    parts.append(f"{label}, {int(state.get('streak') or 0)}d streak")
    line = "[pet] " + " | ".join(parts)
    if result and result.get("evolved"):
        line += f"\n[pet] It evolved into a {result['evolved']}!"
    return line


def status(state: dict, now: float | None = None) -> str:
    chars = int(state.get("chars") or 0)
    label, _, _ = mood(state, now)
    nxt = next_stage(chars)
    goal = (f"{nxt[1]:,} characters to {nxt[0]}" if nxt
            else "fully grown - nothing left to become")

    level = energy(state, now)
    prompts = int(state.get("prompts") or 0)

    lines = [""]
    lines += ["  " + row for row in sprite(state, now).splitlines()]
    lines += [
        "",
        f"  {state.get('name', 'Nib')} the {stage_name(chars)}"
        f"  ({age_days(state, now)}d old, {label})",
        "",
        f"  size    {bar(stage_progress(chars))}  {chars:,} chars",
        f"  energy  {bar(level / 100)}  {round(level)}%",
        f"  wisdom  {len(state.get('vocab') or []):,} distinct words"
        f" of {int(state.get('words') or 0):,}",
        f"  bond    {int(state.get('streak') or 0)}d streak"
        f"  (best {int(state.get('best_streak') or 0)}d,"
        f" {prompts:,} prompt{'' if prompts == 1 else 's'})",
        "",
        f"  {goal}",
        "",
    ]
    return "\n".join(lines)


def gallery() -> str:
    out = [""]
    for i, (threshold, name) in enumerate(STAGES):
        art = SPRITES[i].strip("\n").replace("{E}", ". ." if i == 0 else "^ ^")
        art = art.replace("{M}", "___" if i == 0 else r"\_/")
        out.append(f"  {name}  ({threshold:,}+ chars)")
        out += ["  " + row for row in art.splitlines()]
        out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------
# hook wiring
# --------------------------------------------------------------------------

def read_prompt(stream) -> str:
    """Pull the prompt out of a Claude Code hook payload, or take raw text."""
    try:
        raw = stream.read()
    except (OSError, UnicodeDecodeError):
        return ""
    if not raw or not raw.strip():
        return ""
    try:
        payload = json.loads(raw)
    except ValueError:
        return raw
    if isinstance(payload, dict):
        for key in ("prompt", "user_prompt", "message", "text"):
            value = payload.get(key)
            if isinstance(value, str):
                return value
        return ""
    return raw


def encode_state(state: dict) -> str:
    """Pack the pet into a short URL-safe token.

    Only what the phone screen shows travels: the vocabulary list itself stays
    on your machine, just its size goes. ASCII-only so the token survives any
    copy-paste path.
    """
    packed = [
        str(state.get("name") or "Nib")[:24],
        int(state.get("chars") or 0),
        int(state.get("words") or 0),
        int(state.get("prompts") or 0),
        len(state.get("vocab") or []),
        int(state.get("last_fed") or 0),
        int(state.get("streak") or 0),
        int(state.get("best_streak") or 0),
        int(state.get("born") or 0),
    ]
    blob = json.dumps(packed, ensure_ascii=True, separators=(",", ":"))
    token = base64.urlsafe_b64encode(blob.encode("ascii")).decode("ascii")
    return token.rstrip("=")


def share_url(state: dict, base: str = PHONE_URL) -> str:
    return f"{base}#{encode_state(state)}"


def settings_file(project: bool) -> Path:
    if project:
        return Path.cwd() / ".claude" / "settings.json"
    return Path.home() / ".claude" / "settings.json"


def hook_command(script: Path) -> str:
    return f'python3 "{script}" feed'


def is_pet_hook(hook: object, script: Path) -> bool:
    """True for a hook entry that runs this script's feed command."""
    if not isinstance(hook, dict):
        return False
    command = str(hook.get("command", ""))
    return str(script) in command and command.rstrip().endswith("feed")


def add_hook(settings: dict, script: Path) -> bool:
    """Insert the UserPromptSubmit hook. False if it was already there."""
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        hooks = {}
        settings["hooks"] = hooks
    events = hooks.setdefault("UserPromptSubmit", [])
    if not isinstance(events, list):
        events = []
        hooks["UserPromptSubmit"] = events

    for group in events:
        for hook in (group or {}).get("hooks", []) if isinstance(group, dict) else []:
            if is_pet_hook(hook, script):
                return False

    events.append({
        "hooks": [{"type": "command", "command": hook_command(script), "timeout": 10}]
    })
    return True


def remove_hook(settings: dict, script: Path) -> bool:
    """Strip our hook back out. False if there was nothing to remove."""
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return False
    events = hooks.get("UserPromptSubmit")
    if not isinstance(events, list):
        return False

    changed = False
    kept_groups = []
    for group in events:
        if not isinstance(group, dict):
            kept_groups.append(group)
            continue
        original = group.get("hooks", [])
        kept = [h for h in original if not is_pet_hook(h, script)]
        if len(kept) != len(original):
            changed = True
        if kept or not original:
            group["hooks"] = kept
            kept_groups.append(group)

    if not changed:
        return False
    if kept_groups:
        hooks["UserPromptSubmit"] = kept_groups
    else:
        hooks.pop("UserPromptSubmit", None)
    if not hooks:
        settings.pop("hooks", None)
    return True


def edit_settings(path: Path, script: Path, install: bool) -> str:
    original_text = None
    try:
        original_text = path.read_text(encoding="utf-8")
        settings = json.loads(original_text)
        if not isinstance(settings, dict):
            return f"{path} is not a JSON object; leaving it alone."
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError) as exc:
        return f"Could not read {path} ({exc}); leaving it alone."

    changed = add_hook(settings, script) if install else remove_hook(settings, script)
    if not changed:
        return (f"Hook already installed in {path}." if install
                else f"No pet hook found in {path}.")

    if original_text is not None:
        path.with_suffix(path.suffix + ".bak").write_text(
            original_text, encoding="utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")

    if install:
        return (f"Installed into {path}\n"
                f"  {hook_command(script)}\n"
                "Start a new Claude Code session and start typing.")
    return f"Removed the pet hook from {path}"


# --------------------------------------------------------------------------
# cli
# --------------------------------------------------------------------------

def cmd_feed(args: argparse.Namespace) -> int:
    # A hook must never break the prompt it is attached to.
    try:
        text = args.text if args.text is not None else read_prompt(sys.stdin)
        if not text:
            return 0
        path = state_path()
        state = load_state(path)
        result = feed(state, text)
        save_state(state, path)
        if not os.environ.get("PET_QUIET"):
            print(one_liner(state, result))
    except Exception:
        pass
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state()
    if not state.get("prompts"):
        print(status(state))
        print("  Nothing has fed it yet. Run:  python3 pet.py install\n")
        return 0
    print(status(state))
    return 0


def cmd_gallery(args: argparse.Namespace) -> int:
    print(gallery())
    return 0


def cmd_name(args: argparse.Namespace) -> int:
    path = state_path()
    state = load_state(path)
    old = state.get("name", "Nib")
    state["name"] = args.new_name.strip()[:24] or old
    save_state(state, path)
    print(f"{old} is now called {state['name']}.")
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    if not args.yes:
        print("This erases your pet for good. Re-run with --yes to confirm.")
        return 1
    path = state_path()
    save_state(new_state(), path)
    print(f"A fresh egg is waiting in {path}.")
    return 0


def cmd_share(args: argparse.Namespace) -> int:
    state = load_state()
    url = share_url(state, args.url)
    if not state.get("prompts"):
        print("Nothing has fed your pet yet, so this link shows an empty egg.\n")
    print(f"{state.get('name', 'Nib')} the {stage_name(int(state.get('chars') or 0))}"
          f" - open on your phone:\n")
    print(url)
    print("\nThe pet travels inside the link, so it shows the moment you made it."
          "\nRun this again whenever you want fresher numbers.")
    return 0


def cmd_world(args: argparse.Namespace) -> int:
    state = load_state()
    url = share_url(state, args.url)
    if not state.get("prompts"):
        print("Nothing has fed your pet yet, so its island holds an empty egg.\n")
    print(f"{state.get('name', 'Nib')}'s island, in 3D - open in a browser:\n")
    print(url)
    print("\nWalk it around, gather letters, and visit the pedestals to see every"
          "\nstage it can grow into. Like share, the link is a snapshot.")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    script = Path(__file__).resolve()
    print(edit_settings(settings_file(args.project), script, install=True))
    return 0


def cmd_uninstall(args: argparse.Namespace) -> int:
    script = Path(__file__).resolve()
    print(edit_settings(settings_file(args.project), script, install=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pet.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("feed", help="grow the pet (reads a hook payload on stdin)")
    p.add_argument("--text", help="feed this text instead of reading stdin")
    p.set_defaults(func=cmd_feed)

    p = sub.add_parser("status", help="look at your pet")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("gallery", help="show every life stage")
    p.set_defaults(func=cmd_gallery)

    p = sub.add_parser("name", help="rename your pet")
    p.add_argument("new_name")
    p.set_defaults(func=cmd_name)

    p = sub.add_parser("reset", help="start over from an egg")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_reset)

    p = sub.add_parser("share", help="get a link to view your pet on your phone")
    p.add_argument("--url", default=PHONE_URL, help="use a different viewer page")
    p.set_defaults(func=cmd_share)

    p = sub.add_parser("world", help="get a link to your pet's 3D island")
    p.add_argument("--url", default=WORLD_URL, help="use a different world page")
    p.set_defaults(func=cmd_world)

    p = sub.add_parser("install", help="add the hook to your Claude Code settings")
    p.add_argument("--project", action="store_true",
                   help="use ./.claude/settings.json instead of ~/.claude")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("uninstall", help="remove the hook")
    p.add_argument("--project", action="store_true")
    p.set_defaults(func=cmd_uninstall)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        return cmd_status(args)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
