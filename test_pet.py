#!/usr/bin/env python3
"""Tests for pet.py. Run with: python3 -m unittest -v"""

import io
import json
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

import pet


class TestGrowth(unittest.TestCase):
    def test_stage_thresholds(self):
        self.assertEqual(pet.stage_name(0), "Egg")
        self.assertEqual(pet.stage_name(499), "Egg")
        self.assertEqual(pet.stage_name(500), "Wisp")
        self.assertEqual(pet.stage_name(1_999), "Wisp")
        self.assertEqual(pet.stage_name(2_000), "Sprout")
        self.assertEqual(pet.stage_name(10_000_000), "Mythic")

    def test_next_stage_counts_down(self):
        self.assertEqual(pet.next_stage(0), ("Wisp", 500))
        self.assertEqual(pet.next_stage(499), ("Wisp", 1))
        self.assertIsNone(pet.next_stage(200_000))

    def test_stage_progress_spans_the_stage(self):
        self.assertAlmostEqual(pet.stage_progress(0), 0.0)
        self.assertAlmostEqual(pet.stage_progress(250), 0.5)
        self.assertAlmostEqual(pet.stage_progress(200_000), 1.0)

    def test_every_stage_has_a_sprite(self):
        self.assertEqual(len(pet.SPRITES), len(pet.STAGES))
        self.assertEqual(len(pet.BADGES), len(pet.STAGES))

    def test_sprites_render_without_placeholders(self):
        for i, (threshold, _) in enumerate(pet.STAGES):
            state = dict(pet.new_state(), chars=threshold, last_fed=time.time())
            art = pet.sprite(state)
            self.assertNotIn("{E}", art, f"stage {i}")
            self.assertNotIn("{M}", art, f"stage {i}")


class TestFeeding(unittest.TestCase):
    def test_characters_accumulate(self):
        state = pet.new_state()
        pet.feed(state, "hello there")
        pet.feed(state, "again")
        self.assertEqual(state["chars"], len("hello there") + len("again"))
        self.assertEqual(state["prompts"], 2)

    def test_vocabulary_counts_distinct_words(self):
        state = pet.new_state()
        pet.feed(state, "otter otter Otter badger")
        self.assertEqual(sorted(state["vocab"]), ["badger", "otter"])
        self.assertEqual(state["words"], 4)

    def test_vocabulary_is_capped(self):
        state = pet.new_state()
        pet.feed(state, " ".join(f"word{i}" for i in range(pet.VOCAB_CAP + 500)))
        self.assertEqual(len(state["vocab"]), pet.VOCAB_CAP)

    def test_evolution_is_reported_once(self):
        state = pet.new_state()
        first = pet.feed(state, "x" * 499)
        self.assertIsNone(first["evolved"])
        second = pet.feed(state, "x")
        self.assertEqual(second["evolved"], "Wisp")
        third = pet.feed(state, "x")
        self.assertIsNone(third["evolved"])

    def test_feed_reports_gain(self):
        state = pet.new_state()
        result = pet.feed(state, "hello")
        self.assertEqual(result["gained"], 5)
        self.assertEqual(result["learned"], 1)


class TestStreak(unittest.TestCase):
    def test_same_day_does_not_double_count(self):
        state = pet.new_state()
        today = date(2026, 8, 14)
        pet.feed(state, "hi", today=today)
        pet.feed(state, "hi", today=today)
        self.assertEqual(state["streak"], 1)

    def test_consecutive_days_extend_the_streak(self):
        state = pet.new_state()
        day = date(2026, 8, 14)
        for offset in range(3):
            pet.feed(state, "hi", today=day + timedelta(days=offset))
        self.assertEqual(state["streak"], 3)

    def test_a_gap_resets_but_keeps_the_record(self):
        state = pet.new_state()
        day = date(2026, 8, 14)
        pet.feed(state, "hi", today=day)
        pet.feed(state, "hi", today=day + timedelta(days=1))
        pet.feed(state, "hi", today=day + timedelta(days=9))
        self.assertEqual(state["streak"], 1)
        self.assertEqual(state["best_streak"], 2)


class TestEnergy(unittest.TestCase):
    def test_full_right_after_feeding(self):
        state = pet.new_state()
        now = time.time()
        pet.feed(state, "hi", now=now)
        self.assertEqual(pet.energy(state, now), 100.0)

    def test_drains_over_time(self):
        state = pet.new_state()
        now = time.time()
        pet.feed(state, "hi", now=now)
        self.assertAlmostEqual(pet.energy(state, now + 3600), 98.0)
        self.assertEqual(pet.energy(state, now + 3600 * 100), 0.0)

    def test_mood_follows_energy(self):
        state = pet.new_state()
        now = time.time()
        pet.feed(state, "hi", now=now)
        self.assertEqual(pet.mood(state, now)[0], "radiant")
        self.assertEqual(pet.mood(state, now + 3600 * 20)[0], "content")
        self.assertEqual(pet.mood(state, now + 3600 * 45)[0], "faint")

    def test_unfed_pet_has_no_energy(self):
        self.assertEqual(pet.energy(pet.new_state()), 0.0)


class TestHookPayload(unittest.TestCase):
    def test_reads_claude_code_json(self):
        payload = json.dumps({
            "session_id": "abc",
            "hook_event_name": "UserPromptSubmit",
            "prompt": "how do I center a div",
        })
        self.assertEqual(pet.read_prompt(io.StringIO(payload)),
                         "how do I center a div")

    def test_falls_back_to_raw_text(self):
        self.assertEqual(pet.read_prompt(io.StringIO("just words")), "just words")

    def test_empty_input_is_harmless(self):
        self.assertEqual(pet.read_prompt(io.StringIO("")), "")
        self.assertEqual(pet.read_prompt(io.StringIO("   ")), "")

    def test_json_without_a_prompt_field(self):
        self.assertEqual(pet.read_prompt(io.StringIO('{"other": 1}')), "")


class TestStatePersistence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "state.json"
        self.addCleanup(self.tmp.cleanup)

    def test_round_trip(self):
        state = pet.new_state()
        pet.feed(state, "hello world")
        pet.save_state(state, self.path)
        self.assertEqual(pet.load_state(self.path)["chars"], 11)

    def test_missing_file_gives_a_fresh_egg(self):
        self.assertEqual(pet.load_state(self.path)["chars"], 0)

    def test_corrupt_file_gives_a_fresh_egg(self):
        self.path.write_text("{not json", encoding="utf-8")
        self.assertEqual(pet.load_state(self.path)["chars"], 0)

    def test_unknown_keys_are_dropped(self):
        self.path.write_text(json.dumps({"chars": 5, "junk": True}),
                             encoding="utf-8")
        loaded = pet.load_state(self.path)
        self.assertEqual(loaded["chars"], 5)
        self.assertNotIn("junk", loaded)


class TestHookInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = Path(self.tmp.name) / "settings.json"
        self.script = Path("/opt/pet/pet.py")
        self.addCleanup(self.tmp.cleanup)

    def read(self):
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def test_creates_settings_when_absent(self):
        pet.edit_settings(self.settings, self.script, install=True)
        hooks = self.read()["hooks"]["UserPromptSubmit"]
        self.assertIn("pet.py", hooks[0]["hooks"][0]["command"])

    def test_install_is_idempotent(self):
        pet.edit_settings(self.settings, self.script, install=True)
        pet.edit_settings(self.settings, self.script, install=True)
        self.assertEqual(len(self.read()["hooks"]["UserPromptSubmit"]), 1)

    def test_preserves_existing_settings_and_hooks(self):
        self.settings.write_text(json.dumps({
            "model": "opus",
            "hooks": {
                "UserPromptSubmit": [
                    {"hooks": [{"type": "command", "command": "echo hi"}]}
                ],
                "Stop": [{"hooks": [{"type": "command", "command": "echo bye"}]}],
            },
        }), encoding="utf-8")
        pet.edit_settings(self.settings, self.script, install=True)
        data = self.read()
        self.assertEqual(data["model"], "opus")
        self.assertEqual(len(data["hooks"]["UserPromptSubmit"]), 2)
        self.assertIn("Stop", data["hooks"])

    def test_backs_up_before_editing(self):
        self.settings.write_text('{"model": "opus"}', encoding="utf-8")
        pet.edit_settings(self.settings, self.script, install=True)
        backup = self.settings.with_suffix(".json.bak")
        self.assertEqual(json.loads(backup.read_text()), {"model": "opus"})

    def test_uninstall_removes_only_our_hook(self):
        self.settings.write_text(json.dumps({
            "hooks": {"UserPromptSubmit": [
                {"hooks": [{"type": "command", "command": "echo hi"}]}
            ]},
        }), encoding="utf-8")
        pet.edit_settings(self.settings, self.script, install=True)
        pet.edit_settings(self.settings, self.script, install=False)
        events = self.read()["hooks"]["UserPromptSubmit"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["hooks"][0]["command"], "echo hi")

    def test_uninstall_when_nothing_installed(self):
        self.settings.write_text('{"model": "opus"}', encoding="utf-8")
        message = pet.edit_settings(self.settings, self.script, install=False)
        self.assertIn("No pet hook", message)

    def test_refuses_to_touch_a_non_object_settings_file(self):
        self.settings.write_text("[1, 2, 3]", encoding="utf-8")
        pet.edit_settings(self.settings, self.script, install=True)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "[1, 2, 3]")


class TestShareLink(unittest.TestCase):
    def decode(self, token):
        import base64
        padded = token + "=" * (-len(token) % 4)
        return json.loads(base64.urlsafe_b64decode(padded).decode("ascii"))

    def test_round_trips_the_fields_the_phone_shows(self):
        state = pet.new_state()
        state["name"] = "Mochi"
        pet.feed(state, "hello world", now=1_700_000_000.0)
        packed = self.decode(pet.encode_state(state))
        self.assertEqual(packed[0], "Mochi")
        self.assertEqual(packed[1], 11)
        self.assertEqual(packed[5], 1_700_000_000)

    def test_sends_the_vocabulary_size_not_the_words(self):
        state = pet.new_state()
        pet.feed(state, "alpha beta gamma")
        packed = self.decode(pet.encode_state(state))
        self.assertEqual(packed[4], 3)
        self.assertNotIn("alpha", json.dumps(packed))

    def test_token_is_url_safe_and_ascii(self):
        state = pet.new_state()
        state["name"] = "Mochi あい 🐣"
        token = pet.encode_state(state)
        self.assertTrue(all(c.isalnum() or c in "-_" for c in token), token)
        self.assertEqual(self.decode(token)[0], "Mochi あい 🐣")

    def test_token_stays_short(self):
        state = pet.new_state()
        pet.feed(state, "x" * 500)
        self.assertLess(len(pet.encode_state(state)), 160)

    def test_share_url_puts_the_pet_in_the_fragment(self):
        url = pet.share_url(pet.new_state(), "https://example.com/pet")
        head, _, token = url.partition("#")
        self.assertEqual(head, "https://example.com/pet")
        self.assertEqual(self.decode(token)[0], "Nib")


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        path = Path(self.tmp.name) / "state.json"
        import os
        os.environ["PET_STATE"] = str(path)
        os.environ["PET_QUIET"] = "1"
        self.addCleanup(os.environ.pop, "PET_STATE", None)
        self.addCleanup(os.environ.pop, "PET_QUIET", None)

    def test_feed_never_fails(self):
        import argparse
        args = argparse.Namespace(text="hello", func=None)
        self.assertEqual(pet.cmd_feed(args), 0)

    def test_feed_survives_an_unwritable_state_path(self):
        import argparse
        import os
        os.environ["PET_STATE"] = "/proc/definitely/not/writable/state.json"
        args = argparse.Namespace(text="hello")
        self.assertEqual(pet.cmd_feed(args), 0)

    def test_one_liner_is_a_single_line_without_evolution(self):
        state = pet.new_state()
        pet.feed(state, "hello")
        self.assertEqual(len(pet.one_liner(state).splitlines()), 1)

    def test_one_liner_announces_evolution(self):
        state = pet.new_state()
        result = pet.feed(state, "x" * 500)
        text = pet.one_liner(state, result)
        self.assertIn("evolved into a Wisp", text)

    def test_world_prints_a_link_to_the_island(self):
        import contextlib
        pet.save_state(dict(pet.new_state(), prompts=3, chars=900))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(pet.main(["world"]), 0)
        self.assertIn(pet.WORLD_URL + "#", out.getvalue())


class TestItchBuild(unittest.TestCase):
    def test_package_loads_nothing_from_the_web(self):
        import re
        import zipfile
        import build_itch
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = build_itch.build(Path(tmp))
            with zipfile.ZipFile(zip_path) as z:
                names = set(z.namelist())
                html = z.read("index.html").decode("utf-8")
        self.assertTrue({"index.html", "three.min.js", "fonts/alfa-slab-one-400.woff2", "fonts/work-sans-600.woff2",
                         "licenses/three.js-MIT.txt", "licenses/alfa-slab-one-OFL.txt", "licenses/work-sans-OFL.txt"} <= names)
        self.assertEqual(re.findall(r'(?:src|href)="https?:', html), [])
        for text in ("url(http", "run pet.py", "claude:search"):
            self.assertFalse(text in html, text)


if __name__ == "__main__":
    unittest.main()
