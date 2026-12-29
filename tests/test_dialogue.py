import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from maps.bedroom import Bedroom
from settings import HEIGHT, WIDTH
from systems.dialogue import (
    DialogueBox,
    DialogueError,
    evaluate_conditions,
    load_dialogue_file,
    wrap_text,
)
from systems.game_state import GameState


ROOT = Path(__file__).resolve().parents[1]
BEDROOM_JSON = ROOT / "data" / "dialogues" / "bedroom.json"


class PressedKeys:
    def __init__(self, *keys):
        self.keys = set(keys)

    def __getitem__(self, key):
        return key in self.keys


class DialogueSystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_bedroom_dialogue_json_loads_all_established_nodes(self):
        bank = load_dialogue_file(BEDROOM_JSON)
        expected = {
            "window", "picture_frame", "mirror", "bed", "bed_sleep", "nightstand",
            "desk", "chair", "bookshelf", "plant", "wardrobe", "slippers",
            "alarm_clock", "open_notebook", "lamp", "nothing",
        }
        self.assertEqual(set(bank.nodes), expected)
        self.assertEqual(bank.primary_text("mirror"), "You look more tired than you expected.")
        self.assertEqual(bank.primary_text("bed"), "The sheets are still warm. The alarm says 7:14.")
        self.assertEqual(bank.primary_text("picture_frame"), "A little picture you don't remember taking.")

    def test_invalid_dialogue_files_raise_dialogue_error(self):
        with self.assertRaises(DialogueError):
            load_dialogue_file(ROOT / "data" / "dialogues" / "missing.json")
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(DialogueError):
                load_dialogue_file(bad)

            wrong_ver = Path(tmp) / "ver.json"
            wrong_ver.write_text(json.dumps({"version": 99, "nodes": {}}), encoding="utf-8")
            with self.assertRaises(DialogueError):
                load_dialogue_file(wrong_ver)

            cycle = Path(tmp) / "cycle.json"
            cycle.write_text(
                json.dumps({
                    "version": 1,
                    "nodes": {
                        "a": {"pages": [{"text": "x", "conditions": {"has_flag": "never"}}], "next": "b"},
                        "b": {"pages": [{"text": "y", "conditions": {"has_flag": "never"}}], "next": "a"},
                    },
                }),
                encoding="utf-8",
            )
            box = DialogueBox(load_dialogue_file(cycle), GameState())
            with self.assertRaises(DialogueError):
                box.start("a")

    def test_conditions_branching_effects_and_corruption(self):
        state = GameState()
        self.assertTrue(evaluate_conditions(state, {"not_flag": "met_npc"}))
        self.assertFalse(evaluate_conditions(state, {"has_flag": "met_npc"}))
        state.add_item("charm", 1)
        self.assertTrue(evaluate_conditions(state, {"has_item": {"id": "charm", "count": 1}}))
        self.assertFalse(evaluate_conditions(state, {"has_item": {"id": "charm", "count": 2}}))

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "branch.json"
            path.write_text(
                json.dumps({
                    "version": 1,
                    "nodes": {
                        "start": {
                            "speaker": "Tester",
                            "portrait": "mc",
                            "pages": [
                                {"text": "First page."},
                                {"text": "Secret line.", "conditions": {"has_flag": "secret"}},
                                {"text": "Second page."},
                            ],
                            "choices": [
                                {
                                    "label": "Reveal dream",
                                    "next": "after",
                                    "effects": [
                                        {"type": "corrupt_npc", "npc": "guide"},
                                        {"type": "give_item", "item": "note", "count": 1},
                                        {"type": "open_popup", "target": "picture_frame"},
                                    ],
                                },
                                {
                                    "label": "Trust quietly",
                                    "next": None,
                                    "effects": [{"type": "adjust_npc", "npc": "guide", "trust": 10}],
                                },
                                {
                                    "label": "Hidden choice",
                                    "conditions": {"has_flag": "secret"},
                                    "next": None,
                                },
                            ],
                        },
                        "after": {
                            "speaker": "Tester",
                            "pages": [{"text": "Something shifted."}],
                            "effects": [{"type": "set_checkpoint", "scene": "dream", "position": [10, 20], "facing": "up"}],
                        },
                    },
                }),
                encoding="utf-8",
            )
            portrait = pygame.Surface((64, 64))
            portrait.fill((68, 130, 132))
            box = DialogueBox(load_dialogue_file(path), state, chars_per_tick=100, portraits={"mc": portrait})
            box.start("start")
            # Conditional middle page & hidden choice filtered out
            self.assertEqual([p.text for p in box.pages], ["First page.", "Second page."])
            self.assertEqual([c.label for c in box.choices], ["Reveal dream", "Trust quietly"])

            # Finish typing page 1 -> advance to page 2 -> finish typing -> choices visible
            box.update([])
            self.assertFalse(box.is_typing)
            box.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)])
            self.assertEqual(box.page_index, 1)
            box.update([])
            self.assertTrue(box.showing_choices)

            # Render speaker tag, portrait, and choices cleanly without crashing
            screen = pygame.Surface((WIDTH, HEIGHT))
            box.draw(screen)

            # Wrap choice cursor down/up back to index 0
            box.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)])
            self.assertEqual(box.selected_choice, 1)
            box.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)])
            self.assertEqual(box.selected_choice, 0)

            # Confirm "Reveal dream" -> applies corrupt_npc + give_item + emits open_popup + jumps to "after"
            actions = box.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])
            self.assertTrue(state.get_npc("guide").corrupted)
            self.assertEqual(state.item_count("note"), 1)
            self.assertEqual(actions, [{"type": "open_popup", "target": "picture_frame"}])
            self.assertEqual(box.current_node.node_id, "after")

            # Advance & close "after" -> checkpoint set
            box.update([])
            box.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
            self.assertFalse(box.active)
            self.assertIsNotNone(state.checkpoint)
            self.assertEqual(state.checkpoint.position, (10, 20))

    def test_wrap_text_respects_max_width_and_newlines(self):
        font = pygame.font.Font(None, 26)
        text = "A very quiet morning stretches across the floorboards.\nNothing feels wrong yet."
        lines = wrap_text(font, text, 260)
        self.assertGreaterEqual(len(lines), 3)
        for line in lines:
            self.assertLessEqual(font.size(line)[0], 260)

    def test_bedroom_dialogue_locks_movement_escape_and_sleep_choice(self):
        scene = Bedroom()
        scene.start()
        scene.player.rect.topleft = (301, 210)
        scene.player.pos.update(301, 210)
        scene.player.direction = "up"
        scene.update()
        self.assertEqual(scene.nearby["kind"], "mirror")

        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.dialogue.active)

        # Movement is locked while dialogue is open
        before = scene.player.rect.copy()
        with patch("pygame.key.get_pressed", return_value=PressedKeys(pygame.K_d)):
            scene.update([])
        self.assertEqual(scene.player.rect, before)

        # ESC closes dialogue without quitting the scene
        self.assertTrue(scene.handle_escape())
        self.assertFalse(scene.dialogue.active)
        self.assertFalse(scene.handle_escape())

        # Choosing "Stay up" on bed keeps player standing and sets inspected_bed
        scene.player.rect.topleft = (712, 224)
        scene.player.pos.update(712, 224)
        scene.player.direction = "right"
        scene.update()
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])  # skip typing
        self.assertTrue(scene.dialogue.showing_choices)
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)])  # Stay up
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertFalse(scene.dialogue.active)
        self.assertFalse(scene.sleeping_in_bed)
        self.assertTrue(scene.game_state.has_flag("inspected_bed"))


if __name__ == "__main__":
    unittest.main()
