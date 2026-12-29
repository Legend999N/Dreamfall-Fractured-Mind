import os
import unittest
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from maps.bedroom import Bedroom
from settings import HEIGHT, WIDTH
from systems.tilemap import TiledTileMap


ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "maps" / "bedroom_candidate_v6.tmx"


class BedroomCandidateV6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))
        cls.root = ET.parse(MAP_PATH).getroot()
        cls.map = TiledTileMap(MAP_PATH)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_v6_dimensions_layers_assets_and_binary_alpha(self):
        self.assertEqual(
            tuple(int(self.root.get(key)) for key in ("width", "height", "tilewidth", "tileheight")),
            (40, 23, 32, 32),
        )
        self.assertEqual((self.map.width, self.map.height), (1280, 736))
        self.assertTrue(self.map.room_art_visible)
        self.assertFalse(self.map.floor_layer.visible)
        self.assertFalse(self.map.wall_layer.visible)
        self.assertFalse(self.map.collision_layer.visible)

        for tileset in self.root.findall("tileset"):
            tsx_path = (MAP_PATH.parent / tileset.get("source")).resolve()
            self.assertTrue(tsx_path.is_file(), str(tsx_path))
            for image in ET.parse(tsx_path).getroot().findall("image"):
                image_path = (tsx_path.parent / image.get("source")).resolve()
                self.assertTrue(image_path.is_file(), str(image_path))

        self.assertEqual(len(self.map.prop_layer), 31)
        translucent_overlays = {"window_sunlight", "lamp_glow_floor", "lamp_glow_desk"}
        for obj in self.map.prop_layer:
            image = self.map.load_prop_image(obj)
            self.assertEqual(image.get_size(), (round(obj.width), round(obj.height)), obj.name)
            if obj.name in translucent_overlays:
                continue
            alphas = {
                image.get_at((x, y)).a
                for y in range(image.get_height())
                for x in range(image.get_width())
            }
            self.assertTrue(alphas.issubset({0, 255}), f"{obj.name} has semi-alpha: {sorted(alphas)}")

    def test_v6_is_active_scene_with_framed_hud_and_style2_mc(self):
        scene = Bedroom()
        scene.start()
        self.assertEqual(Path(scene.map.path).resolve(), MAP_PATH.resolve())
        self.assertEqual(scene.player_spawn, (310, 288))
        self.assertEqual(scene.proposed_wake_spawn, (984, 320))
        self.assertEqual(scene.player.rect.topleft, (310, 288))
        self.assertEqual(scene.player.rect.size, (30, 20))
        self.assertEqual(scene.player.sprite.get_size(), (256, 320))
        self.assertTrue(str(scene.player_sprite_path).endswith("protagonist_style2.png"))
        self.assertTrue(scene.map.tmx.properties.get("framed_hud"))
        self.assertEqual(int(scene.map.tmx.properties.get("floor_start_y")), 192)
        self.assertEqual(scene.camera.offset, pygame.Vector2(0, 8))
        self.assertIsNone(scene._find_nearby_prop())
        self.assertIsNotNone(scene.bed_overlay)
        self.assertIsNotNone(scene.sleeping_head)

    def test_v6_solids_compact_bounds_and_floor_lamp_alignment(self):
        scene = Bedroom()
        scene.start()
        solids = {p["kind"]: p["solid"] for p in scene.props if p.get("solid")}
        self.assertEqual(len(solids), 16)
        items = list(solids.items())
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                self.assertFalse(
                    items[i][1].colliderect(items[j][1]),
                    f"{items[i][0]} overlaps {items[j][0]}",
                )
        props = {p["kind"]: p for p in scene.props}
        self.assertTrue(solids["floor_lamp"].colliderect(props["floor_lamp"]["rect"]))
        self.assertEqual(tuple(solids["floor_lamp"]), (886, 448, 28, 18))

        for blocked in (
            pygame.Rect(100, 300, 30, 20),   # left dark void
            pygame.Rect(1140, 300, 30, 20),  # right dark void
            pygame.Rect(500, 140, 30, 20),   # upper wall/void
            pygame.Rect(500, 620, 30, 20),   # bottom wall/void
            pygame.Rect(760, 210, 30, 20),   # bed
            pygame.Rect(240, 440, 30, 20),   # desk
            pygame.Rect(980, 220, 30, 20),   # bookshelf
            pygame.Rect(200, 210, 30, 20),   # wardrobe
            pygame.Rect(1005, 456, 24, 18),  # armchair
            pygame.Rect(932, 474, 24, 16),   # tea_table
            pygame.Rect(700, 272, 16, 10),   # slippers
        ):
            self.assertFalse(self.map.is_walkable(blocked), str(blocked))

    def test_v6_split_occlusion_behind_desk_and_no_rug_shadows(self):
        scene = Bedroom()
        scene.start()
        props = {p["kind"]: p for p in scene.props}
        self.assertEqual(
            {k: props[k]["occlusion_split_y"] for k in ("bed", "desk", "bookshelf")},
            {"bed": 80, "desk": 16, "bookshelf": 104},
        )
        self.assertLess(props["chair"]["depth_sort_y"], props["desk"]["depth_sort_y"])
        scene.player.rect.topleft = (280, 398)
        scene.player.direction = "down"
        self.assertTrue(self.map.is_walkable(scene.player.rect))
        self.assertLess(scene.player.rect.bottom, props["desk"]["depth_sort_y"])

        screen = pygame.Surface((WIDTH, HEIGHT))
        shadowed = []
        with patch.object(scene, "_draw_ground_shadow", side_effect=lambda _s, p: shadowed.append(p["kind"])):
            scene.draw(screen)
        for no_shadow in ("rug", "study_rug", "reading_rug", "entrance_carpet", "window_sunlight", "lamp_glow_floor", "lamp_glow_desk"):
            self.assertNotIn(no_shadow, shadowed)

    def test_v6_all_interactables_reachable_plus_bed_sleep_and_photo(self):
        scene = Bedroom()
        scene.start()

        # Verify window triggers directly in front and bed is not hijacked when facing left
        scene.player.rect.topleft = (520, 198)
        scene.player.direction = "up"
        self.assertEqual(scene._find_nearby_prop()["kind"], "window")
        scene.player.rect.topleft = (868, 224)
        scene.player.direction = "left"
        self.assertEqual(scene._find_nearby_prop()["kind"], "bed")

        # BFS reachability across all 14 interactables
        step = 8
        pw, ph = scene.player.rect.size
        start = (scene.player.rect.x // step * step, scene.player.rect.y // step * step)
        q = deque([start])
        visited = {start}
        found = set()
        targets = {p["kind"] for p in scene.props if p.get("message")}
        while q and len(found) < len(targets):
            x, y = q.popleft()
            scene.player.rect.topleft = (x, y)
            for direction in ("up", "down", "left", "right"):
                scene.player.direction = direction
                hit = scene._find_nearby_prop()
                if hit:
                    found.add(hit["kind"])
            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                nx, ny = x + dx, y + dy
                if (nx, ny) not in visited and 0 <= nx <= scene.map.width - pw and 0 <= ny <= scene.map.height - ph:
                    if scene.map.is_walkable(pygame.Rect(nx, ny, pw, ph)):
                        visited.add((nx, ny))
                        q.append((nx, ny))
        self.assertEqual(found, targets)

        # Bed interaction opens dialogue with Get back into bed / Stay up choice
        scene.player.rect.topleft = (712, 224)
        scene.player.pos.update(712, 224)
        scene.player.direction = "right"
        scene.update()
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.dialogue.active)
        self.assertFalse(scene.sleeping_in_bed)
        # Fast-forward typing, then confirm default "Get back into bed" choice
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.sleeping_in_bed)
        self.assertTrue(scene.handle_escape())
        self.assertFalse(scene.sleeping_in_bed)
        self.assertEqual(scene.player.rect.topleft, (712, 224))

        # Photo popup open/close & ESC priority
        scene.player.rect.topleft = (864, 200)
        scene.player.pos.update(864, 200)
        scene.player.direction = "up"
        scene.update()
        self.assertEqual(scene.nearby["kind"], "picture_frame")
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.painting_open)
        self.assertTrue(scene.handle_escape())
        self.assertFalse(scene.painting_open)

        # Render full scene including live mirror reflection without crashing
        screen = pygame.Surface((WIDTH, HEIGHT))
        scene.player.rect.topleft = (301, 210)
        scene.player.direction = "up"
        scene.draw(screen)


if __name__ == "__main__":
    unittest.main()
