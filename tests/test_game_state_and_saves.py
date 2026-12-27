import json
import tempfile
import unittest
from pathlib import Path

from systems.game_state import DEFAULT_BEDROOM_SPAWN, GameState, NPCState, SAVE_VERSION
from systems.save_manager import SaveError, SaveManager


class GameStateTests(unittest.TestCase):
    def test_defaults_match_episode_one_baseline(self):
        state = GameState()
        self.assertEqual(state.version, SAVE_VERSION)
        self.assertEqual(state.current_scene, "bedroom")
        self.assertEqual(state.player_position, DEFAULT_BEDROOM_SPAWN)
        self.assertEqual(state.player_facing, "down")
        self.assertEqual(state.episode, 1)
        self.assertFalse(state.in_dream)
        self.assertEqual(state.death_count, 0)
        self.assertIsNone(state.checkpoint)

    def test_flags_and_inventory_operations(self):
        state = GameState()
        self.assertFalse(state.has_flag("saw_photo"))
        state.set_flag("saw_photo")
        self.assertTrue(state.has_flag("saw_photo"))
        state.set_flag("saw_photo", False)
        self.assertFalse(state.has_flag("saw_photo"))

        state.add_item("charm", 2)
        self.assertEqual(state.item_count("charm"), 2)
        self.assertTrue(state.consume_item("charm", 1))
        self.assertEqual(state.item_count("charm"), 1)
        self.assertFalse(state.consume_item("charm", 2))
        self.assertTrue(state.consume_item("charm", 1))
        self.assertNotIn("charm", state.inventory)
        with self.assertRaises(ValueError):
            state.add_item("charm", 0)

    def test_npc_psychology_clamping_corruption_and_recovery(self):
        state = GameState()
        npc = state.adjust_npc("npc_a", trust=80, fear=-10, suspicion=150, stability=10)
        self.assertEqual((npc.trust, npc.fear, npc.suspicion, npc.stability), (100, 0, 100, 100))

        state.corrupt_npc("npc_a")
        self.assertTrue(npc.corrupted)
        self.assertEqual(npc.stability, 0)
        self.assertEqual(npc.trust, 70)
        self.assertGreaterEqual(npc.fear, 80)

        # Cannot restore without the rare approved recovery item.
        self.assertFalse(state.restore_npc("npc_a", "rare_recovery_item"))
        self.assertTrue(npc.corrupted)

        state.add_item("rare_recovery_item", 1)
        self.assertTrue(state.restore_npc("npc_a", "rare_recovery_item", trust_penalty=15))
        self.assertFalse(npc.corrupted)
        self.assertEqual(npc.times_restored, 1)
        self.assertEqual(state.item_count("rare_recovery_item"), 0)
        # Lasting consequences remain — trust dropped and stability did not snap to 100.
        self.assertEqual(npc.trust, 55)
        self.assertLess(npc.stability, 100)
        self.assertGreaterEqual(npc.fear, 40)

        # Restoring a non-corrupted NPC is a no-op and consumes nothing.
        state.add_item("rare_recovery_item", 1)
        self.assertFalse(state.restore_npc("npc_a", "rare_recovery_item"))
        self.assertEqual(state.item_count("rare_recovery_item"), 1)

    def test_death_lowers_trust_and_checkpoint_preserves_consequences(self):
        state = GameState(current_scene="apartment", player_position=(320, 400), in_dream=True)
        state.set_checkpoint("apartment", (160, 240), facing="right", label="Hallway")
        state.adjust_npc("npc_1", trust=10)
        state.corrupt_npc("npc_2")

        state.record_protagonist_death(trust_loss=15, stability_loss=10)
        self.assertEqual(state.death_count, 1)
        self.assertFalse(state.in_dream)
        self.assertEqual(state.get_npc("npc_1").trust, 45)
        self.assertEqual(state.get_npc("npc_1").stability, 90)
        self.assertTrue(state.get_npc("npc_2").corrupted)

        self.assertTrue(state.restore_checkpoint())
        self.assertEqual(state.current_scene, "apartment")
        self.assertEqual(state.player_position, (160, 240))
        self.assertEqual(state.player_facing, "right")
        # Consequences persist across checkpoint restore.
        self.assertEqual(state.death_count, 1)
        self.assertEqual(state.get_npc("npc_1").trust, 45)
        self.assertTrue(state.get_npc("npc_2").corrupted)

    def test_from_dict_rejects_bad_version_and_invalid_fields(self):
        bad = GameState().to_dict()
        bad["version"] = 999
        with self.assertRaises(ValueError):
            GameState.from_dict(bad)

        bad_npc = GameState().to_dict()
        bad_npc["npcs"] = {"x": {"corrupted": "yes"}}
        with self.assertRaises(ValueError):
            GameState.from_dict(bad_npc)

        self.assertEqual(NPCState.from_dict({"trust": -5, "fear": 120}).trust, 0)
        self.assertEqual(NPCState.from_dict({"trust": -5, "fear": 120}).fear, 100)


class SaveManagerTests(unittest.TestCase):
    def test_atomic_save_load_list_and_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = SaveManager(Path(tmp) / "saves")
            self.assertEqual(manager.list_slots(), [])
            self.assertFalse(manager.exists("slot1"))

            state = GameState(
                current_scene="bedroom",
                player_position=(898, 162),
                player_facing="up",
                in_dream=True,
                death_count=2,
            )
            state.set_flag("opened_photo")
            state.add_item("rare_recovery_item", 1)
            state.corrupt_npc("npc_1")
            state.set_checkpoint("bedroom", (207, 268), facing="down", label="Wake")

            saved_path = manager.save(state, "slot1")
            self.assertTrue(saved_path.is_file())
            self.assertTrue(manager.exists("slot1"))
            self.assertEqual(manager.list_slots(), ["slot1"])
            # No stray temp files left behind after atomic replace.
            self.assertEqual(list(manager.saves_dir.glob("*.tmp")), [])

            loaded = manager.load("slot1")
            self.assertEqual(loaded, state)
            self.assertTrue(manager.delete("slot1"))
            self.assertFalse(manager.exists("slot1"))
            self.assertFalse(manager.delete("slot1"))

    def test_corrupt_missing_version_and_traversal_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = SaveManager(tmp)
            with self.assertRaises(FileNotFoundError):
                manager.load("missing")

            with self.assertRaises(ValueError):
                manager.slot_path("../escape")

            corrupt_path = manager.slot_path("broken")
            corrupt_path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(SaveError):
                manager.load("broken")

            bad_version_path = manager.slot_path("oldver")
            payload = GameState().to_dict()
            payload["version"] = 2
            bad_version_path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SaveError):
                manager.load("oldver")


if __name__ == "__main__":
    unittest.main()
