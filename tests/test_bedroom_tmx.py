import os
import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from entities.player import Player
from maps.bedroom import Bedroom
from systems.tilemap import TiledTileMap


ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "maps" / "bedroom.tmx"
ART_PATH = ROOT / "assets" / "bedroom" / "iso"


def csv_rows(layer):
    data = layer.find("data").text or ""
    return [
        [int(value.strip()) for value in line.split(",") if value.strip()]
        for line in data.splitlines()
        if line.strip()
    ]


def png_dimensions(path):
    with path.open("rb") as image_file:
        header = image_file.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"Not a PNG file: {path}")
    return struct.unpack(">II", header[16:24])


class BedroomTiledMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))
        cls.root = ET.parse(MAP_PATH).getroot()
        cls.layers = {layer.attrib["name"]: layer for layer in cls.root.findall("layer")}
        cls.groups = {group.attrib["name"]: group for group in cls.root.findall("objectgroup")}
        cls.tiled_map = TiledTileMap(MAP_PATH)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_map_dimensions_layers_and_floor_collision_grid(self):
        self.assertEqual(
            tuple(int(self.root.attrib[key]) for key in ("width", "height", "tilewidth", "tileheight")),
            (40, 23, 32, 32),
        )
        self.assertEqual(self.root.attrib["orientation"], "orthogonal")
        self.assertEqual(set(self.layers), {"Floor", "Wall Kit", "Collision"})
        self.assertEqual(set(self.groups), {"Bedroom Props", "Furniture Collision"})
        self.assertIsNotNone(self.root.find("imagelayer[@name='Room Art']"))
        self.assertEqual(self.layers["Collision"].attrib.get("visible"), "0")

        collision = csv_rows(self.layers["Collision"])
        self.assertEqual(len(collision), 23)
        self.assertTrue(all(len(row) == 40 for row in collision))
        self.assertEqual(set(value for row in collision for value in row), {0, 1})
        self.assertEqual(collision[8][6], 0, "the retained player spawn must be inside the room")
        for layer_name in ("Floor", "Wall Kit"):
            rows = csv_rows(self.layers[layer_name])
            self.assertEqual(len(rows), 23)
            self.assertTrue(all(not value for row in rows for value in row), layer_name)

        names = {obj.attrib["name"] for obj in self.groups["Bedroom Props"].findall("object")}
        self.assertIn("entrance_carpet", names)
        self.assertNotIn("door", names)

    def test_generated_room_and_prop_assets_resolve_and_match_tiled_sizes(self):
        image_layer = self.root.find("imagelayer[@name='Room Art']")
        backdrop_path = (MAP_PATH.parent / image_layer.find("image").attrib["source"]).resolve()
        self.assertTrue(backdrop_path.is_file())
        self.assertEqual(png_dimensions(backdrop_path), (1280, 736))

        props = self.groups["Bedroom Props"].findall("object")
        self.assertEqual(len(props), 16)
        for obj in props:
            properties = {p.attrib["name"]: p.attrib["value"] for p in obj.findall("properties/property")}
            asset_path = (MAP_PATH.parent / properties["asset"]).resolve()
            self.assertTrue(asset_path.is_file(), str(asset_path))
            self.assertEqual(
                tuple(map(int, (obj.attrib["width"], obj.attrib["height"]))),
                png_dimensions(asset_path),
                obj.attrib["name"],
            )
            self.assertEqual(properties["kind"], obj.attrib["name"])
            self.assertIn(properties["render_layer"], {"wall", "rug", "furniture", "detail"})

        sheet = ART_PATH / "protagonist_walk.png"
        self.assertEqual(png_dimensions(sheet), (256, 320))

    def test_tiled_map_loads_room_art_props_and_collision_objects(self):
        tiled_map = self.tiled_map
        self.assertEqual((tiled_map.width, tiled_map.height), (1280, 736))
        self.assertEqual(tiled_map.room_art_layer.image.get_size(), (1280, 736))
        self.assertEqual(len(tiled_map.prop_layer), 16)
        self.assertEqual(len(tiled_map.solid_rects), 8)
        self.assertEqual([tiled_map.floor_layer.name, tiled_map.wall_layer.name], ["Floor", "Wall Kit"])

        for obj in tiled_map.prop_layer:
            image = tiled_map.load_prop_image(obj)
            self.assertEqual(image.get_size(), (round(obj.width), round(obj.height)), obj.name)
        self.assertTrue(tiled_map.is_walkable(pygame.Rect(207, 268, 30, 20)))
        self.assertFalse(tiled_map.is_walkable(pygame.Rect(5, 100, 30, 20)))
        self.assertFalse(tiled_map.is_walkable(pygame.Rect(650, 710, 30, 20)))
        self.assertTrue(tiled_map.is_walkable(pygame.Rect(610, 640, 30, 20)))

    def test_furniture_collision_records_block_all_grounded_props(self):
        collision_objects = self.groups["Furniture Collision"].findall("object")
        self.assertEqual(
            {obj.attrib["name"] for obj in collision_objects},
            {
                "bed_collision", "nightstand_collision", "desk_collision", "chair_collision",
                "bookshelf_collision", "plant_collision", "wardrobe_collision", "slippers_collision",
            },
        )
        self.assertEqual(len(self.tiled_map.solid_rects), len(collision_objects))
        for obj, rect in zip(collision_objects, self.tiled_map.solid_rects):
            self.assertGreater(rect.width, 0, obj.attrib["name"])
            self.assertGreater(rect.height, 0, obj.attrib["name"])
            foot_probe = pygame.Rect(rect.centerx - 15, rect.centery - 10, 30, 20)
            self.assertFalse(self.tiled_map.is_walkable(foot_probe), obj.attrib["name"])

    def test_player_movement_stops_at_desk_bookshelf_and_slippers(self):
        class PressedKeys:
            def __init__(self, *keys):
                self.keys = set(keys)

            def __getitem__(self, key):
                return key in self.keys

        cases = (
            ((880, 400), pygame.K_s, "desk_collision"),
            ((1000, 380), pygame.K_d, "bookshelf_collision"),
            ((269, 475), pygame.K_d, "slippers_collision"),
        )
        colliders = {
            obj.name: pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            for obj in self.tiled_map.furniture_collision_layer
        }
        for position, key, collision_name in cases:
            player = Player(position)
            with patch("pygame.key.get_pressed", return_value=PressedKeys(key)):
                for _ in range(20):
                    player.movement(self.tiled_map)
            self.assertFalse(player.rect.colliderect(colliders[collision_name]), collision_name)

    def test_room_art_renders_but_collision_layer_never_does(self):
        screen = pygame.Surface((1280, 720))
        screen.fill((255, 0, 255))
        self.tiled_map.draw(screen, SimpleNamespace(offset=pygame.Vector2(0, 0)))
        # No tile layer contributes visible pixels; the image layer is the base.
        self.assertEqual(screen.get_at((640, 500)), self.tiled_map.room_art_layer.image.get_at((640, 500)))
        self.assertNotEqual(screen.get_at((0, 0)), (255, 0, 255, 255))

    def test_bedroom_uses_tiled_by_default_and_retains_python_fallback(self):
        scene = Bedroom()
        scene.start()
        self.assertIsInstance(scene.map, TiledTileMap)
        self.assertEqual(scene.player.rect.topleft, (207, 268))
        self.assertEqual(scene.player.rect.size, (30, 20))
        self.assertEqual(len(scene.props), 33)
        slippers = next(prop for prop in scene.props if prop["kind"] == "slippers")
        self.assertEqual(slippers["layer"], "furniture")
        self.assertIsNotNone(slippers["solid"])

        fallback = Bedroom()
        fallback.USE_PYTHON_FALLBACK = True
        fallback.start()
        self.assertNotIsInstance(fallback.map, TiledTileMap)
        self.assertEqual(fallback.player.rect.topleft, (207, 268))
        self.assertEqual(len(fallback.props), 16)

    def test_player_walk_sprites_animate_in_all_four_directions_and_diagonals(self):
        player = Player((500, 400))
        self.assertEqual(player.sprite.get_size(), (256, 320))
        self.assertEqual((player.FRAME_WIDTH, player.FRAME_HEIGHT), (64, 80))

        class PressedKeys:
            def __init__(self, *keys):
                self.keys = set(keys)

            def __getitem__(self, key):
                return key in self.keys

        directions = (
            (pygame.K_d, "right"), (pygame.K_w, "up"),
            (pygame.K_a, "left"), (pygame.K_s, "down"),
        )
        expected_frame = 0
        for key, direction in directions:
            with patch("pygame.key.get_pressed", return_value=PressedKeys(key)):
                for _ in range(8):
                    player.movement(self.tiled_map)
            expected_frame = (expected_frame + 1) % 4
            self.assertTrue(player.moving)
            self.assertEqual(player.direction, direction)
            self.assertEqual(player.frame, expected_frame)

        player.rect.topleft = (500, 520)
        start = player.rect.topleft
        with patch("pygame.key.get_pressed", return_value=PressedKeys(pygame.K_d, pygame.K_s)):
            for _ in range(10):
                player.movement(self.tiled_map)
        diagonal_distance = pygame.Vector2(player.rect.topleft).distance_to(start)
        self.assertGreater(diagonal_distance, 25)
        self.assertLess(diagonal_distance, 27)

    def test_player_and_furniture_are_depth_sorted_by_ground_position(self):
        scene = Bedroom()
        scene.start()
        screen = pygame.Surface((1280, 720))
        draw_order = []
        original_draw_prop = scene._draw_prop

        def record_prop(surface, prop):
            if prop["layer"] == "furniture":
                draw_order.append((prop["kind"], prop.get("render_part")))
            original_draw_prop(surface, prop)

        def record_player(*_args):
            draw_order.append(("player", None))

        scene.player.rect.topleft = (630, 610)
        with patch.object(scene, "_draw_prop", side_effect=record_prop), patch.object(
            scene.player, "draw", side_effect=record_player
        ):
            scene.draw(screen)
        self.assertGreater(draw_order.index(("player", None)), draw_order.index(("bed", "foreground")))

        draw_order.clear()
        scene.player.rect.topleft = (740, 220)
        with patch.object(scene, "_draw_prop", side_effect=record_prop), patch.object(
            scene.player, "draw", side_effect=record_player
        ):
            scene.draw(screen)
        self.assertLess(draw_order.index(("player", None)), draw_order.index(("bed", "foreground")))
        self.assertLess(draw_order.index(("bed", "rear")), draw_order.index(("player", None)))

    def test_painting_modal_closes_with_e_and_locks_movement(self):
        scene = Bedroom()
        scene.start()
        # Stand directly beneath the wall-mounted photograph beside the bed.
        scene.player.rect.topleft = (898, 162)
        scene.player.direction = "up"
        scene.nearby = scene._find_nearby_prop()
        self.assertEqual(scene.nearby["kind"], "picture_frame")

        press_e = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
        scene.update([press_e])
        self.assertTrue(scene.painting_open)
        screen = pygame.Surface((1280, 720))
        scene.draw(screen)

        class PressedKeys:
            def __getitem__(self, key):
                return key == pygame.K_d

        before = scene.player.rect.copy()
        with patch("pygame.key.get_pressed", return_value=PressedKeys()):
            scene.update([])
            self.assertEqual(scene.player.rect, before)
            scene.update([press_e])
            self.assertFalse(scene.painting_open)
            self.assertEqual(scene.player.rect, before)
            scene.player.rect.topleft = (500, 500)
            resumed_start_x = scene.player.rect.x
            scene.update([])
            self.assertGreater(scene.player.rect.x, resumed_start_x)


if __name__ == "__main__":
    unittest.main()
