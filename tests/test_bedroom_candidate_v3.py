import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from entities.player import Player
from maps.bedroom import Bedroom
from settings import HEIGHT, WIDTH
from systems.tilemap import TiledTileMap


ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "maps" / "bedroom_candidate_v3.tmx"


def make_v3_scene():
    orig_with_name = Path.with_name

    def patched_with_name(self, name):
        if name == "bedroom_candidate_v5.tmx":
            return orig_with_name(self, "bedroom_candidate_v3.tmx")
        return orig_with_name(self, name)

    with patch.object(Path, "with_name", patched_with_name):
        scene = Bedroom()
        scene.start()
    return scene


class PressedKeys:
    def __init__(self, *keys):
        self.keys = set(keys)

    def __getitem__(self, key):
        return key in self.keys


class BedroomCandidateV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))
        cls.root = ET.parse(MAP_PATH).getroot()
        cls.map = TiledTileMap(MAP_PATH)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_v3_dimensions_layers_and_tileset_images(self):
        self.assertEqual(
            tuple(int(self.root.get(key)) for key in ("width", "height", "tilewidth", "tileheight")),
            (40, 23, 32, 32),
        )
        self.assertEqual((self.map.width, self.map.height), (1280, 736))
        self.assertEqual(self.map.floor_layer.name, "Floor")
        self.assertEqual(self.map.wall_layer.name, "Wall Kit")
        self.assertFalse(self.map.room_art_visible)
        self.assertFalse(self.map.collision_layer.visible)
        self.assertGreater(len(list(self.map.floor_layer.tiles())), 0)
        self.assertGreater(len(list(self.map.wall_layer.tiles())), 0)

        for tileset in self.root.findall("tileset"):
            tsx_path = (MAP_PATH.parent / tileset.get("source")).resolve()
            self.assertTrue(tsx_path.is_file(), str(tsx_path))
            tileset_root = ET.parse(tsx_path).getroot()
            for image in tileset_root.findall("image"):
                image_path = (tsx_path.parent / image.get("source")).resolve()
                self.assertTrue(image_path.is_file(), str(image_path))

    def test_all_map_prop_images_resolve_at_their_tiled_sizes(self):
        self.assertEqual(len(self.map.prop_layer), 16)
        for obj in self.map.prop_layer:
            image = self.map.load_prop_image(obj)
            self.assertEqual(image.get_size(), (round(obj.width), round(obj.height)), obj.name)

    def test_spawn_sprite_and_collision_dimensions_come_from_tiled(self):
        scene = make_v3_scene()
        spawn_objects = {obj.name: obj for obj in self.map.player_spawn_layer}
        self.assertEqual(scene.player_spawn, (207, 268))
        self.assertEqual(scene.proposed_wake_spawn, (984, 320))
        self.assertEqual(scene.player.rect.topleft, (207, 268))
        self.assertEqual(scene.player.rect.size, (30, 20))
        self.assertEqual(scene.player.sprite.get_size(), (256, 320))
        self.assertEqual((scene.player.FRAME_WIDTH, scene.player.FRAME_HEIGHT), (64, 80))
        self.assertEqual(spawn_objects["player_spawn"].properties["depth_sort_y"], 288)
        self.assertEqual(scene.camera.offset, pygame.Vector2(0, 8))

    def test_each_furniture_collision_blocks_player_movement(self):
        furniture = {
            obj.name: pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            for obj in self.map.furniture_collision_layer
        }
        expected = {
            "bed_collision", "nightstand_collision", "desk_collision", "chair_collision",
            "bookshelf_collision", "plant_collision", "wardrobe_collision", "slippers_collision",
        }
        self.assertEqual(set(furniture), expected)
        self.assertEqual(len(self.map.solid_rects), len(expected))

        for name, solid in furniture.items():
            # Approach from north when clear of the top wall, otherwise from south
            # (bed, desk, and bookshelf intentionally block squeezing behind them).
            north = Player((solid.centerx - 15, solid.top - 21))
            if self.map.is_walkable(north.rect):
                player, key, check = north, pygame.K_s, lambda p, s=solid: self.assertLessEqual(p.rect.bottom, s.top, name)
            else:
                player = Player((solid.centerx - 15, solid.bottom + 1))
                self.assertTrue(self.map.is_walkable(player.rect), f"approach blocked: {name}")
                key = pygame.K_w
                check = lambda p, s=solid: self.assertGreaterEqual(p.rect.top, s.bottom, name)
            with patch("pygame.key.get_pressed", return_value=PressedKeys(key)):
                for _ in range(40):
                    player.movement(self.map)
            self.assertFalse(player.rect.colliderect(solid), name)
            check(player)

    def test_v3_player_moves_and_animates_in_four_directions_with_normalized_diagonal(self):
        scene = make_v3_scene()
        player = Player((500, 600), sprite_path=scene.player_sprite_path)
        directions = (
            (pygame.K_d, "right"), (pygame.K_w, "up"),
            (pygame.K_a, "left"), (pygame.K_s, "down"),
        )
        expected_frame = 0
        for key, direction in directions:
            start = player.rect.topleft
            with patch("pygame.key.get_pressed", return_value=PressedKeys(key)):
                for _ in range(8):
                    player.movement(self.map)
            expected_frame = (expected_frame + 1) % 4
            self.assertNotEqual(player.rect.topleft, start)
            self.assertEqual(player.direction, direction)
            self.assertEqual(player.frame, expected_frame)

        player.rect.topleft = (500, 600)
        start = pygame.Vector2(player.rect.topleft)
        with patch(
            "pygame.key.get_pressed",
            return_value=PressedKeys(pygame.K_d, pygame.K_s),
        ):
            for _ in range(10):
                player.movement(self.map)
        distance = pygame.Vector2(player.rect.topleft).distance_to(start)
        self.assertGreater(distance, 25)
        self.assertLess(distance, 27)

    def test_collision_grid_blocks_room_boundaries(self):
        outside_and_boundary = (
            pygame.Rect(-5, 120, 30, 20),
            pygame.Rect(120, -5, 30, 20),
            pygame.Rect(1260, 300, 30, 20),
            pygame.Rect(600, 720, 30, 20),
        )
        for rect in outside_and_boundary:
            self.assertFalse(self.map.is_walkable(rect), str(rect))

    def test_camera_uses_centered_crop_without_scaling(self):
        scene = make_v3_scene()
        scene.camera.update(scene.player, scene.map.width, scene.map.height)
        self.assertEqual((WIDTH, HEIGHT), (1280, 720))
        self.assertEqual((scene.map.width, scene.map.height), (1280, 736))
        self.assertEqual(scene.camera.offset, pygame.Vector2(0, 8))

    def test_picture_interaction_selects_opens_renders_and_dismisses(self):
        scene = make_v3_scene()
        # Stand at the nearest walkable corridor beside the bed headboard rather
        # than climbing onto the bed itself.
        scene.player.rect.topleft = (966, 160)
        scene.player.direction = "up"
        self.assertTrue(self.map.is_walkable(scene.player.rect))
        picture = next(prop for prop in scene.props if prop["kind"] == "picture_frame")
        bed = next(prop for prop in scene.props if prop["kind"] == "bed")
        ordinary_reach = scene.player.rect.inflate(48, 48)
        self.assertTrue(ordinary_reach.colliderect(bed["rect"]))
        self.assertFalse(ordinary_reach.colliderect(picture["rect"]))
        scene.nearby = scene._find_nearby_prop()
        self.assertIs(scene.nearby, picture)
        self.assertEqual(scene.painting_message, "A little picture you don't remember taking.")

        screen = pygame.Surface((WIDTH, HEIGHT))
        scene.draw(screen)
        closed_scene = screen.copy()
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.painting_open)
        self.assertEqual(scene.painting_preview.get_size(), (224, 224))

        panel = pygame.Rect(0, 0, 420, 370)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        preview_rect = scene.painting_preview.get_rect(center=(panel.centerx, panel.y + 153))
        self.assertEqual(panel.topleft, (430, 175))
        self.assertEqual(preview_rect.topleft, (528, 216))
        self.assertEqual(preview_rect.center, (WIDTH // 2, 328))

        scene.draw(screen)
        sample = next(
            (x, y)
            for y in range(224)
            for x in range(224)
            if scene.painting_preview.get_at((x, y)).a == 255
        )
        sample_point = preview_rect.x + sample[0], preview_rect.y + sample[1]
        self.assertEqual(screen.get_at(sample_point), scene.painting_preview.get_at(sample))
        self.assertNotEqual(screen.get_at((20, 200)), closed_scene.get_at((20, 200)))

        before = scene.player.rect.copy()
        with patch("pygame.key.get_pressed", return_value=PressedKeys(pygame.K_d)):
            scene.update([])
            self.assertEqual(scene.player.rect, before)
            self.assertTrue(scene.handle_escape())
        self.assertFalse(scene.painting_open)
        self.assertFalse(scene.handle_escape())
        self.assertEqual(scene.player.rect, before)

        # Re-open and confirm E still dismisses the popup.
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertTrue(scene.painting_open)
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertFalse(scene.painting_open)

    def test_bed_interaction_remains_independent_from_picture_popup(self):
        scene = make_v3_scene()
        scene.player.rect.topleft = (890, 320)
        scene.player.direction = "up"
        scene.nearby = scene._find_nearby_prop()
        self.assertEqual(scene.nearby["kind"], "bed")
        scene.update([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)])
        self.assertFalse(scene.painting_open)
        self.assertEqual(scene.notice, "The sheets are still warm. The alarm says 7:14.")

    def test_depth_sort_uses_feet_against_furniture_floor_edge(self):
        scene = make_v3_scene()
        bed = next(prop for prop in scene.props if prop["kind"] == "bed")
        self.assertEqual(bed["depth_sort_y"], 320)

        scene.player.rect.bottom = 319
        self.assertLess(scene.player.rect.bottom, bed["depth_sort_y"])
        scene.player.rect.bottom = 321
        self.assertGreater(scene.player.rect.bottom, bed["depth_sort_y"])

    def test_split_occlusion_edges_follow_existing_collision_edges(self):
        scene = make_v3_scene()
        props = {prop["kind"]: prop for prop in scene.props}
        self.assertEqual(
            {kind: props[kind]["occlusion_split_y"] for kind in ("bed", "desk", "bookshelf")},
            {"bed": 18, "desk": 18, "bookshelf": 10},
        )
        for prop in scene.props:
            if prop["kind"] not in {"bed", "desk", "bookshelf"}:
                self.assertIsNone(prop["occlusion_split_y"], prop["kind"])

    def test_bed_rear_player_and_foreground_order_behind_and_in_front(self):
        scene = make_v3_scene()
        screen = pygame.Surface((WIDTH, HEIGHT))

        def draw_order(player_bottom):
            scene.player.rect.bottom = player_bottom
            order = []

            def record_prop(_surface, prop):
                if prop["kind"] == "bed":
                    order.append(("bed", prop.get("render_part")))

            with patch.object(scene, "_draw_prop", side_effect=record_prop), patch.object(
                scene.player, "draw", side_effect=lambda *_args: order.append(("player", None))
            ), patch.object(scene, "_draw_ground_shadow"), patch.object(scene, "_draw_hud"):
                scene.draw(screen)
            return [entry for entry in order if entry[0] in {"bed", "player"}]

        self.assertEqual(draw_order(260), [
            ("bed", "rear"), ("player", None), ("bed", "foreground")
        ])
        self.assertEqual(draw_order(340), [
            ("bed", "rear"), ("bed", "foreground"), ("player", None)
        ])

    def test_split_depth_order_also_covers_desk_and_bookshelf(self):
        scene = make_v3_scene()
        screen = pygame.Surface((WIDTH, HEIGHT))
        for kind, behind_bottom, front_bottom in (
            ("desk", 240, 310),
            ("bookshelf", 230, 310),
        ):
            for player_bottom, expected in (
                (behind_bottom, ["rear", "player", "foreground"]),
                (front_bottom, ["rear", "foreground", "player"]),
            ):
                scene.player.rect.bottom = player_bottom
                order = []

                def record_prop(_surface, prop):
                    if prop["kind"] == kind:
                        order.append(prop.get("render_part"))

                with patch.object(scene, "_draw_prop", side_effect=record_prop), patch.object(
                    scene.player, "draw", side_effect=lambda *_args: order.append("player")
                ), patch.object(scene, "_draw_ground_shadow"), patch.object(scene, "_draw_hud"):
                    scene.draw(screen)
                self.assertEqual(order, expected, f"{kind} at feet y={player_bottom}")

    def test_upper_furniture_surfaces_block_walking_and_rear_walk_stays_visible(self):
        scene = make_v3_scene()
        # Solid surfaces prevent climbing onto bed, desk, bookshelf, and nightstand.
        for blocked in (
            pygame.Rect(880, 220, 30, 20),
            pygame.Rect(110, 200, 30, 20),
            pygame.Rect(1090, 210, 30, 20),
            pygame.Rect(780, 220, 30, 20),
        ):
            self.assertFalse(self.map.is_walkable(blocked), str(blocked))

        # Walking behind freestanding nightstand remains walkable and visible.
        nightstand = next(prop for prop in scene.props if prop["kind"] == "nightstand")
        scene.player.rect.topleft = (780, 170)
        scene.player.direction = "down"
        scene.player.frame = 0
        self.assertTrue(self.map.is_walkable(scene.player.rect))
        self.assertLess(scene.player.rect.bottom, nightstand["depth_sort_y"])

        frame = scene.player.sprite.subsurface((0, 0, 64, 80))
        sample = next(
            (x, y)
            for y in range(frame.get_height())
            for x in range(frame.get_width())
            if frame.get_at((x, y)).a == 255
        )
        world_x = scene.player.rect.centerx - 32 + sample[0]
        world_y = scene.player.rect.bottom - 80 + 1 + sample[1]
        screen = pygame.Surface((WIDTH, HEIGHT))
        scene.draw(screen)
        self.assertEqual(
            screen.get_at((world_x, world_y - int(scene.camera.offset.y))),
            frame.get_at(sample),
        )

    def test_spawn_has_no_prompt_desk_is_selectable_and_carpet_has_no_shadow(self):
        scene = make_v3_scene()
        self.assertIsNone(scene._find_nearby_prop())

        scene.player.rect.topleft = (110, 266)
        scene.player.direction = "up"
        self.assertEqual(scene._find_nearby_prop()["kind"], "desk")

        screen = pygame.Surface((WIDTH, HEIGHT))
        shadowed_kinds = []
        with patch.object(
            scene, "_draw_ground_shadow", side_effect=lambda _s, p: shadowed_kinds.append(p["kind"])
        ):
            scene.draw(screen)
        self.assertNotIn("entrance_carpet", shadowed_kinds)
        self.assertNotIn("rug", shadowed_kinds)

    def test_player_can_route_around_desk_and_bookshelf(self):
        def move(player, key, frames):
            with patch("pygame.key.get_pressed", return_value=PressedKeys(key)):
                for _ in range(frames):
                    player.movement(self.map)

        desk_player = Player((34, 268))
        move(desk_player, pygame.K_d, 85)
        self.assertGreater(desk_player.rect.left, 198)
        self.assertFalse(desk_player.rect.colliderect(pygame.Rect(58, 162, 140, 100)))

        shelf_player = Player((1200, 230))
        move(shelf_player, pygame.K_s, 30)
        move(shelf_player, pygame.K_a, 85)
        self.assertLess(shelf_player.rect.right, 1046)
        self.assertFalse(shelf_player.rect.colliderect(pygame.Rect(1046, 162, 116, 110)))


if __name__ == "__main__":
    unittest.main()
