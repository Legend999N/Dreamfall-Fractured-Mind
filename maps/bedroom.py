from pathlib import Path

import pygame

from entities.player import Player
from settings import HEIGHT, WIDTH
from systems.camera import Camera
from systems.scene import Scene
from systems.tilemap import TileMap, TiledTileMap


ART = Path(__file__).resolve().parents[1] / "assets" / "bedroom"


class Bedroom(Scene):
    USE_PYTHON_FALLBACK = False

    def start(self):
        if self.USE_PYTHON_FALLBACK:
            self._load_python_fallback()
        else:
            self._load_tiled_room()
        self.player = Player((207, 268))
        self.camera = Camera(WIDTH, HEIGHT)
        self.shadow_cache = {}
        self.painting_open = False
        painting = next((prop for prop in self.props if prop["kind"] == "picture_frame"), None)
        self.painting_image = painting["image"] if painting else None
        self.painting_preview = (
            pygame.transform.scale(self.painting_image, (224, 224))
            if self.painting_image else None
        )
        self.painting_message = painting["message"] if painting else ""
        self.painting_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.painting_overlay.fill((15, 17, 24, 178))
        self.nearby = None
        self.notice = "The morning is quiet. Your first day is waiting."
        self.notice_frames = 240
        self.font = pygame.font.Font(None, 23)
        self.small_caps_font = pygame.font.Font(None, 17)

    def _load_python_fallback(self):
        """Build the original Python-authored room for fallback/reference use."""
        self.room_tiles = self._room_layout()
        self.props = self._make_props()
        solids = [item["solid"] for item in self.props if item.get("solid")]
        self.map = TileMap(self.room_tiles, solids)

    def _load_tiled_room(self):
        map_path = Path(__file__).resolve().with_name("bedroom.tmx")
        self.map = TiledTileMap(map_path)
        collision_by_name = {
            obj.name: pygame.Rect(round(obj.x), round(obj.y), round(obj.width), round(obj.height))
            for obj in self.map.furniture_collision_layer
        }
        display_names = {
            "picture_frame": "Photo frame",
            "desk": "Study desk",
            "entrance_carpet": "Entrance carpet",
            "alarm_clock": "Alarm clock",
            "open_notebook": "Notebook",
            "lamp": "Bedside lamp",
        }
        wall_props = {"window", "picture_frame", "mirror"}
        detail_props = {"alarm_clock", "open_notebook", "lamp"}

        self.props = []
        for tiled_object in self.map.prop_layer:
            kind = tiled_object.properties.get("kind", tiled_object.name)
            image = self.map.load_prop_image(tiled_object)
            size = (round(tiled_object.width), round(tiled_object.height))
            if image.get_size() != size:
                image = pygame.transform.scale(image, size)
            prop = {
                "kind": kind,
                "name": display_names.get(kind, kind.replace("_", " ").title()),
                "image": image,
                "rect": pygame.Rect(
                    round(tiled_object.x),
                    round(tiled_object.y),
                    round(tiled_object.width),
                    round(tiled_object.height),
                ),
                "message": tiled_object.properties.get("interaction"),
                "solid": collision_by_name.get(f"{kind}_collision"),
                "layer": tiled_object.properties.get("render_layer") or (
                    "rug" if kind in {"rug", "entrance_carpet"}
                    else "wall" if kind in wall_props
                    else "detail" if kind in detail_props
                    else "furniture"
                ),
            }
            self.props.append(prop)

    @staticmethod
    def _room_layout():
        columns, rows = 40, 22
        layout = [[(x * 3 + y * 5) % 8 for x in range(columns)] for y in range(rows)]
        for x in range(columns):
            layout[0][x] = 8
            layout[rows - 1][x] = 12
        for y in range(1, rows - 1):
            layout[y][0] = 10
            layout[y][columns - 1] = 11
        layout[0][0] = 13
        layout[0][-1] = 14
        layout[-1][0] = 15
        layout[-1][-1] = 16
        layout[-1][4:7] = [0, 0, 0]
        # The second floor family keeps long boards from repeating too obviously.
        for y in range(1, rows - 1):
            for x in range(1, columns - 1):
                if (x * 11 + y * 7) % 9 == 0:
                    layout[y][x] = 17 + ((x * 2 + y) % 8)
        return layout

    def _make_props(self):
        sprite = lambda name: pygame.image.load(str(ART / "sprites" / f"{name}.png")).convert_alpha()

        def item(name, x, y, label=None, message=None, solid=None, layer="furniture", scale=None, kind=None):
            image = sprite(name)
            if scale:
                image = pygame.transform.scale(image, scale)
            return {
                "kind": kind or name,
                "name": label or name.replace("_", " ").title(),
                "image": image,
                "rect": pygame.Rect(x, y, image.get_width(), image.get_height()),
                "message": message,
                "solid": pygame.Rect(solid) if solid else None,
                "layer": layer,
            }

        return [
            item("rug", 512, 320, layer="rug"),
            item("window", 560, 0, "Window", "Pale morning light spills across the floor.", (575, 8, 128, 68), "wall"),
            item("picture_frame", 320, 0, "Photo frame", "A little picture you don't remember taking.", (336, 8, 32, 26), "wall"),
            item("mirror", 30, 278, "Mirror", "You look more tired than you expected.", (39, 288, 38, 85), "wall"),
            item("bed", 64, 76, "Bed", "The sheets are still warm. The alarm says 7:14.", (82, 94, 93, 126)),
            item("nightstand", 187, 128, "Nightstand", "A drawer is half open. There is nothing inside.", (204, 145, 65, 68)),
            item("desk", 800, 76, "Study desk", "Your notebook is open beside a quiet computer.", (817, 98, 125, 76)),
            item("chair", 836, 208, "Chair", "The chair is slightly out of place.", (853, 224, 54, 48)),
            item("bookshelf", 1045, 211, "Bookshelf", "A row of familiar titles. One space is empty.", (1058, 228, 95, 80)),
            item("plant", 1075, 77, "Plant", "The leaves turn toward the morning sun.", (1087, 110, 40, 48)),
            item("wardrobe", 1090, 391, "Wardrobe", "The wardrobe door is closed.", (1103, 409, 65, 120)),
            item("rug", 112, 576, "Entrance carpet", layer="rug", scale=(128, 96), kind="entrance_carpet"),
            item("slippers", 110, 243, "Slippers", "One slipper is turned toward the bed.", layer="detail", scale=(48, 30)),
            item("alarm_clock", 191, 110, "Alarm clock", "7:14 AM. The alarm never went off.", layer="detail"),
            item("open_notebook", 882, 93, "Notebook", "The last page is blank except for your name.", layer="detail"),
            item("lamp", 235, 96, "Bedside lamp", "The bedside lamp is still warm to the touch.", layer="detail"),
        ]

    def _find_nearby_prop(self):
        reach = self.player.rect.inflate(104, 92)
        candidates = [prop for prop in self.props if prop.get("message") and reach.colliderect(prop["rect"])]
        if not candidates:
            return None
        return min(
            candidates,
            key=lambda prop: abs(prop["rect"].centerx - self.player.rect.centerx)
            + abs(prop["rect"].centery - self.player.rect.centery),
        )

    def update(self, events=None):
        events = events or ()
        if self.painting_open:
            if any(event.type == pygame.KEYDOWN and event.key == pygame.K_e for event in events):
                self.painting_open = False
            return

        self.player.movement(self.map)
        self.camera.update(self.player, self.map.width, self.map.height)
        self.nearby = self._find_nearby_prop()
        if self.notice_frames:
            self.notice_frames -= 1
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                if self.nearby and self.nearby["kind"] == "picture_frame":
                    self.painting_open = True
                    self.notice = self.painting_message
                    self.notice_frames = 260
                else:
                    self.notice = self.nearby["message"] if self.nearby else "Nothing nearby catches your attention."
                    self.notice_frames = 260

    def draw(self, screen):
        screen.fill((33, 31, 34))
        self.map.draw(screen, self.camera)
        for prop in self.props:
            if prop["layer"] in ("wall", "rug"):
                if prop["kind"] == "entrance_carpet":
                    self._draw_ground_shadow(screen, prop)
                self._draw_prop(screen, prop)

        actors = [prop for prop in self.props if prop["layer"] == "furniture"]
        actors.append({"layer": "player", "rect": pygame.Rect(0, 0, 1, self.player.rect.bottom), "image": None})
        actors.sort(key=lambda actor: actor["rect"].bottom)
        for actor in actors:
            if actor["layer"] == "player":
                self.player.draw(screen, self.camera)
            else:
                self._draw_ground_shadow(screen, actor)
                self._draw_prop(screen, actor)

        for prop in self.props:
            if prop["layer"] == "detail":
                self._draw_prop(screen, prop)

        self._draw_hud(screen)
        if self.painting_open:
            self._draw_painting_window(screen)

    def _draw_ground_shadow(self, screen, prop):
        rect = prop["rect"]
        width = max(24, min(150, int(rect.width * 0.78)))
        height = max(8, min(16, width // 9))
        size = (width, height)
        if size not in self.shadow_cache:
            shadow = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (32, 23, 18, 76), shadow.get_rect())
            self.shadow_cache[size] = shadow
        x = rect.centerx - width // 2 - int(self.camera.offset.x)
        y = rect.bottom - height // 2 - int(self.camera.offset.y)
        screen.blit(self.shadow_cache[size], (x, y))

    def _draw_painting_window(self, screen):
        screen.blit(self.painting_overlay, (0, 0))

        panel = pygame.Rect(0, 0, 420, 370)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(screen, (39, 38, 42), panel, border_radius=5)
        pygame.draw.rect(screen, (220, 180, 122), panel, 2, border_radius=5)
        inner = panel.inflate(-12, -12)
        pygame.draw.rect(screen, (97, 72, 53), inner, 1, border_radius=3)

        title = self.small_caps_font.render("PICTURE FRAME", False, (244, 222, 184))
        screen.blit(title, (panel.centerx - title.get_width() // 2, panel.y + 16))
        image_rect = self.painting_preview.get_rect(center=(panel.centerx, panel.y + 153))
        screen.blit(self.painting_preview, image_rect.topleft)

        message = self.font.render(self.painting_message, False, (242, 232, 213))
        screen.blit(message, (panel.centerx - message.get_width() // 2, panel.y + 280))
        close_hint = self.small_caps_font.render("E  /  CLOSE", False, (226, 185, 111))
        screen.blit(close_hint, (panel.centerx - close_hint.get_width() // 2, panel.bottom - 30))

    def _draw_prop(self, screen, prop):
        rect = prop["rect"].move(-int(self.camera.offset.x), -int(self.camera.offset.y))
        screen.blit(prop["image"], rect.topleft)

    def _draw_hud(self, screen):
        self._draw_panel(screen, pygame.Rect(24, 35, 256, 38))
        screen.blit(self.small_caps_font.render("DREAMFALL  /  EPISODE 1", False, (232, 218, 194)), (36, 40))
        screen.blit(self.small_caps_font.render("REALITY", False, (225, 183, 106)), (36, 57))

        clock_panel = pygame.Rect(WIDTH - 137, 35, 113, 35)
        self._draw_panel(screen, clock_panel)
        time_text = self.small_caps_font.render("7:14 AM", False, (240, 226, 204))
        screen.blit(time_text, (clock_panel.centerx - time_text.get_width() // 2, 46))

        message_panel = pygame.Rect(WIDTH - 466, HEIGHT - 130, 442, 78)
        self._draw_panel(screen, message_panel)
        if self.notice_frames:
            text = self.notice
            max_width = message_panel.width - 28
            lines = []
            line = ""
            for word in text.split():
                candidate = f"{line} {word}".strip()
                if self.font.size(candidate)[0] > max_width and line:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            if line:
                lines.append(line)
            for index, message_line in enumerate(lines[:2]):
                rendered = self.font.render(message_line, False, (246, 237, 219))
                screen.blit(rendered, (message_panel.x + 13, message_panel.y + 11 + index * 22))
        hint = (
            f"E  /  {self.nearby['name'].upper()}" if self.nearby
            else "WASD / ARROWS  MOVE    E  LOOK"
        )
        rendered_hint = self.small_caps_font.render(hint, False, (225, 183, 106))
        screen.blit(rendered_hint, (message_panel.x + 13, message_panel.bottom - 22))

    @staticmethod
    def _draw_panel(screen, rect):
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((34, 39, 48, 228))
        screen.blit(panel, rect.topleft)
        pygame.draw.rect(screen, (198, 147, 92), rect, 1)
