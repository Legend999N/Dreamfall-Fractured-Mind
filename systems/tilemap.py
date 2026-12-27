from pathlib import Path
import xml.etree.ElementTree as ET

import pygame
from pytmx import TiledMap as PyTMXMap
from pytmx.util_pygame import pygame_image_loader

from settings import TILE_SIZE


class TileMap:
    def __init__(self, map_data, solid_rects=None):
        self.map_data = map_data
        self.solid_rects = list(solid_rects or [])
        atlas_path = Path(__file__).resolve().parents[1] / "assets" / "bedroom" / "bedroom_tiles.png"
        atlas = pygame.image.load(str(atlas_path)).convert_alpha()
        self.tiles = [
            atlas.subsurface((index % 8 * TILE_SIZE, index // 8 * TILE_SIZE, TILE_SIZE, TILE_SIZE))
            for index in range(25)
        ]

    @property
    def width(self):
        return len(self.map_data[0]) * TILE_SIZE

    @property
    def height(self):
        return len(self.map_data) * TILE_SIZE

    def is_walkable(self, rect):
        points = (
            (rect.left + 1, rect.top + 1),
            (rect.right - 2, rect.top + 1),
            (rect.left + 1, rect.bottom - 2),
            (rect.right - 2, rect.bottom - 2),
        )
        for x, y in points:
            col = int(x // TILE_SIZE)
            row = int(y // TILE_SIZE)
            if row < 0 or row >= len(self.map_data) or col < 0 or col >= len(self.map_data[0]):
                return False
            if 8 <= self.map_data[row][col] <= 16:
                return False
        return not any(rect.colliderect(solid) for solid in self.solid_rects)

    def draw(self, screen, camera):
        for row_index, row in enumerate(self.map_data):
            for col_index, tile_id in enumerate(row):
                destination = pygame.Rect(
                    col_index * TILE_SIZE - int(camera.offset.x),
                    row_index * TILE_SIZE - int(camera.offset.y),
                    TILE_SIZE,
                    TILE_SIZE,
                )
                if destination.colliderect(screen.get_rect()):
                    screen.blit(self.tiles[tile_id], destination.topleft)


class TiledTileMap:
    """Runtime adapter for a finite, orthogonal Tiled TMX map.

    The existing Python-list TileMap remains available for the bedroom fallback.
    """

    RENDER_LAYERS = ("Floor", "Wall Kit")
    ROOM_ART_LAYER = "Room Art"
    COLLISION_LAYER = "Collision"
    PROP_LAYER = "Bedroom Props"
    FURNITURE_COLLISION_LAYER = "Furniture Collision"
    PLAYER_SPAWN_LAYER = "Player Spawn"

    def __init__(self, tmx_path):
        self.path = Path(tmx_path).resolve()
        # PyTMX 3.32 expects CSV values to be separated only by commas, while
        # Tiled writes legal row-separated CSV. Normalize row breaks to commas
        # in memory so the source TMX remains unchanged and relative asset paths
        # still resolve from its original directory.
        root = ET.parse(self.path).getroot()
        for data in root.findall(".//data[@encoding='csv']"):
            rows = [line.strip() for line in (data.text or "").splitlines() if line.strip()]
            data.text = ",".join(rows)
        self.tmx = PyTMXMap(image_loader=pygame_image_loader, invert_y=False)
        self.tmx.filename = str(self.path)
        self.tmx.parse_xml(root)
        polygon_property = root.find("./properties/property[@name='walkable_polygon']")
        self.walkable_polygon = []
        if polygon_property is not None:
            self.walkable_polygon = [
                tuple(float(coordinate) for coordinate in point.split(","))
                for point in polygon_property.get("value", "").split(";")
                if point
            ]
        self.tile_width = self.tmx.tilewidth
        self.tile_height = self.tmx.tileheight
        self.width = self.tmx.width * self.tile_width
        self.height = self.tmx.height * self.tile_height
        self.room_art_layer = self._get_layer(self.ROOM_ART_LAYER)
        image_layer_element = root.find(f"imagelayer[@name='{self.ROOM_ART_LAYER}']")
        self.room_art_visible = image_layer_element is None or image_layer_element.get("visible", "1") not in {
            "0", "false", "False"
        }
        self.floor_layer = self._get_layer("Floor")
        self.wall_layer = self._get_layer("Wall Kit")
        self.collision_layer = self._get_layer(self.COLLISION_LAYER)
        self.prop_layer = self._get_layer(self.PROP_LAYER)
        self.furniture_collision_layer = self._get_layer(self.FURNITURE_COLLISION_LAYER)
        self.player_spawn_layer = self._get_optional_layer(self.PLAYER_SPAWN_LAYER)
        self.solid_rects = [
            pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            for obj in self.furniture_collision_layer
        ]
        self._prop_image_cache = {}

    def _get_layer(self, name):
        try:
            return self.tmx.get_layer_by_name(name)
        except (KeyError, ValueError) as error:
            raise ValueError(f"TMX map is missing the required {name!r} layer") from error

    def _get_optional_layer(self, name):
        try:
            return self.tmx.get_layer_by_name(name)
        except (KeyError, ValueError):
            return None

    def resolve_asset_path(self, asset):
        """Resolve and validate an asset reference relative to this TMX file."""
        asset_path = (self.path.parent / asset).resolve()
        if not asset_path.is_file():
            raise FileNotFoundError(f"TMX asset not found: {asset_path}")
        return asset_path

    def load_prop_image(self, tiled_object):
        """Load an image-object sprite using its existing TMX asset property."""
        asset = tiled_object.properties.get("asset")
        if not asset:
            raise ValueError(f"TMX prop {tiled_object.name!r} has no 'asset' property")
        asset_path = self.resolve_asset_path(asset)
        if asset_path not in self._prop_image_cache:
            self._prop_image_cache[asset_path] = pygame.image.load(str(asset_path)).convert_alpha()
        return self._prop_image_cache[asset_path]

    def is_walkable(self, rect):
        points = (
            (rect.left + 1, rect.top + 1),
            (rect.right - 2, rect.top + 1),
            (rect.left + 1, rect.bottom - 2),
            (rect.right - 2, rect.bottom - 2),
        )
        if self.walkable_polygon and any(
            not self._inside_polygon(x, y, self.walkable_polygon) for x, y in points
        ):
            return False
        for x, y in points:
            col = int(x // self.tile_width)
            row = int(y // self.tile_height)
            if row < 0 or row >= self.tmx.height or col < 0 or col >= self.tmx.width:
                return False
            if self.collision_layer.data[row][col] != 0:
                return False
        return not any(rect.colliderect(solid) for solid in self.solid_rects)

    @staticmethod
    def _inside_polygon(x, y, polygon):
        inside = False
        previous = len(polygon) - 1
        for index, (point_x, point_y) in enumerate(polygon):
            previous_x, previous_y = polygon[previous]
            if ((point_y > y) != (previous_y > y)) and x < (
                (previous_x - point_x) * (y - point_y) / (previous_y - point_y) + point_x
            ):
                inside = not inside
            previous = index
        return inside

    def draw(self, screen, camera):
        if self.room_art_visible and self.room_art_layer.image:
            image = self.room_art_layer.image
            destination = pygame.Rect(
                round(getattr(self.room_art_layer, "offsetx", 0)) - int(camera.offset.x),
                round(getattr(self.room_art_layer, "offsety", 0)) - int(camera.offset.y),
                image.get_width(),
                image.get_height(),
            )
            if destination.colliderect(screen.get_rect()):
                screen.blit(image, destination.topleft)
        for layer in (self.floor_layer, self.wall_layer):
            if not getattr(layer, "visible", True):
                continue
            for col, row, image in layer.tiles():
                destination = pygame.Rect(
                    col * self.tile_width - int(camera.offset.x),
                    row * self.tile_height - int(camera.offset.y),
                    image.get_width(),
                    image.get_height(),
                )
                if destination.colliderect(screen.get_rect()):
                    screen.blit(image, destination.topleft)
