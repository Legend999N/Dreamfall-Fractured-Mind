import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from maps.bedroom import Bedroom
from settings import HEIGHT, WIDTH
from systems.tilemap import TiledTileMap


ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "maps" / "bedroom_candidate_v5.tmx"


def _load_v5_scene():
    orig = Path.with_name

    def patched(self, name):
        return orig(self, "bedroom_candidate_v5.tmx" if name == "bedroom_candidate_v6.tmx" else name)

    with patch.object(Path, "with_name", patched):
        scene = Bedroom()
        scene.start()
    return scene


class BedroomCandidateV5Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))
        cls.root = ET.parse(MAP_PATH).getroot()
        cls.map = TiledTileMap(MAP_PATH)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_v5_dimensions_layers_and_all_assets_resolve(self):
        self.assertEqual(
            tuple(int(self.root.get(key)) for key in ("width", "height", "tilewidth", "tileheight")),
            (40, 23, 32, 32),
        )
        self.assertEqual((self.map.width, self.map.height), (1280, 736))
        self.assertFalse(self.map.room_art_visible)
        self.assertFalse(self.map.collision_layer.visible)

        for tileset in self.root.findall("tileset"):
            tsx_path = (MAP_PATH.parent / tileset.get("source")).resolve()
            self.assertTrue(tsx_path.is_file(), str(tsx_path))
            for image in ET.parse(tsx_path).getroot().findall("image"):
                image_path = (tsx_path.parent / image.get("source")).resolve()
                self.assertTrue(image_path.is_file(), str(image_path))

        self.assertEqual(len(self.map.prop_layer), 33)
        for obj in self.map.prop_layer:
            image = self.map.load_prop_image(obj)
            self.assertEqual(image.get_size(), (round(obj.width), round(obj.height)), obj.name)

    def test_v5_loads_preserved_candidate_with_spawn_and_boy_mc(self):
        scene = _load_v5_scene()
        self.assertEqual(Path(scene.map.path).resolve(), MAP_PATH.resolve())
        self.assertEqual(scene.player_spawn, (207, 268))
        self.assertEqual(scene.proposed_wake_spawn, (984, 320))
        self.assertEqual(scene.player.rect.topleft, (207, 268))
        self.assertEqual(scene.player.rect.size, (30, 20))
        self.assertEqual(scene.player.sprite.get_size(), (256, 320))
        self.assertTrue(str(scene.player_sprite_path).endswith("protagonist_walk_candidate.png"))
        self.assertEqual(scene.camera.offset, pygame.Vector2(0, 8))
        self.assertIsNone(scene._find_nearby_prop())

    def test_v5_solids_do_not_overlap_and_block_furniture_surfaces(self):
        scene = _load_v5_scene()
        solids = [p for p in scene.props if p.get("solid")]
        self.assertEqual(len(solids), 16)
        for i in range(len(solids)):
            for j in range(i + 1, len(solids)):
                self.assertFalse(
                    solids[i]["solid"].colliderect(solids[j]["solid"]),
                    f"{solids[i]['kind']} overlaps {solids[j]['kind']}",
                )
        for rect in (
            pygame.Rect(770, 180, 30, 20),   # bed
            pygame.Rect(180, 450, 30, 20),   # desk
            pygame.Rect(1120, 180, 30, 20),  # bookshelf
            pygame.Rect(96, 180, 30, 20),    # wardrobe
            pygame.Rect(1085, 445, 24, 18),  # armchair
            pygame.Rect(1010, 465, 24, 16),  # tea_table
            pygame.Rect(700, 238, 16, 10),   # slippers
        ):
            self.assertFalse(self.map.is_walkable(rect), str(rect))

    def test_v5_photo_beside_bed_popup_and_smaller_slippers(self):
        scene = _load_v5_scene()
        props = {p["kind"]: p for p in scene.props}
        self.assertGreater(props["picture_frame"]["opaque_rect"].left, props["bed"]["opaque_rect"].right)
        self.assertEqual(props["slippers"]["opaque_rect"].size, (24, 16))
        self.assertEqual(scene.painting_preview.get_size(), (224, 224))

        scene.player.rect.topleft = (898, 162)
        scene.player.direction = "up"
        self.assertTrue(self.map.is_walkable(scene.player.rect))
        scene.nearby = scene._find_nearby_prop()
        self.assertEqual(scene.nearby["kind"], "picture_frame")
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.painting_open)
        self.assertTrue(scene.handle_escape())
        self.assertFalse(scene.painting_open)

    def test_v5_split_occlusion_rear_desk_and_no_rug_shadows(self):
        scene = _load_v5_scene()
        props = {p["kind"]: p for p in scene.props}
        self.assertEqual(
            {k: props[k]["occlusion_split_y"] for k in ("bed", "desk", "bookshelf")},
            {"bed": 52, "desk": 28, "bookshelf": 54},
        )
        scene.player.rect.topleft = (196, 400)
        scene.player.direction = "down"
        self.assertTrue(self.map.is_walkable(scene.player.rect))
        self.assertLess(scene.player.rect.bottom, props["desk"]["depth_sort_y"])

        screen = pygame.Surface((WIDTH, HEIGHT))
        shadowed = []
        with patch.object(scene, "_draw_ground_shadow", side_effect=lambda _s, p: shadowed.append(p["kind"])):
            scene.draw(screen)
        for no_shadow in ("rug", "study_rug", "reading_rug", "entrance_carpet", "wall_ao", "window_sunlight", "lamp_glow_floor"):
            self.assertNotIn(no_shadow, shadowed)


if __name__ == "__main__":
    unittest.main()
