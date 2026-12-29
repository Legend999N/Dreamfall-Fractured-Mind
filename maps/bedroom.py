from pathlib import Path
import xml.etree.ElementTree as ET

import pygame

from entities.player import Player
from settings import HEIGHT, INTERACTION_KEY, WIDTH
from systems.camera import Camera
from systems.dialogue import DialogueBox, load_dialogue_file
from systems.game_state import GameState
from systems.scene import Scene
from systems.tilemap import TileMap, TiledTileMap


ART = Path(__file__).resolve().parents[1] / "assets" / "bedroom"
DIALOGUE_FILE = Path(__file__).resolve().parents[1] / "data" / "dialogues" / "bedroom.json"


class Bedroom(Scene):
    USE_PYTHON_FALLBACK = False
    PARTIAL_OCCLUSION_PROPS = {"bed", "desk", "bookshelf"}

    def __init__(self, game_state=None):
        self.game_state = game_state if game_state is not None else GameState()

    def start(self):
        self.dialogue_bank = load_dialogue_file(DIALOGUE_FILE) if DIALOGUE_FILE.is_file() else None
        if self.USE_PYTHON_FALLBACK:
            self._load_python_fallback()
            self.player_spawn = (207, 268)
            self.player_sprite_path = None
            self.player_collision_size = (30, 20)
            self.proposed_wake_spawn = None
        else:
            self._load_tiled_room()
        self.player = Player(
            self.player_spawn,
            sprite_path=self.player_sprite_path,
            collision_size=self.player_collision_size,
        )
        vertical_crop = max(0, (self.map.height - HEIGHT) // 2) if not self.USE_PYTHON_FALLBACK else 0
        self.camera = Camera(
            WIDTH,
            HEIGHT,
            fixed_offset=(0, vertical_crop) if not self.USE_PYTHON_FALLBACK else None,
        )
        self.shadow_cache = {}
        self.painting_open = False
        self.sleeping_in_bed = False
        self.pre_sleep_pos = None
        bed_prop = next((prop for prop in self.props if prop["kind"] == "bed"), None)
        self.bed_overlay = None
        self.sleeping_head = None
        if not self.USE_PYTHON_FALLBACK and bed_prop:
            bed_asset = next(
                (o.properties.get("asset", "") for o in self.map.prop_layer if o.name == "bed"),
                "",
            )
            if bed_asset:
                bed_dir = self.map.resolve_asset_path(bed_asset).parent
                ov_path = bed_dir / "bed_blanket_overlay.png"
                hd_path = bed_dir / "sleeping_mc_head.png"
                if ov_path.is_file() and hd_path.is_file():
                    self.bed_overlay = pygame.image.load(str(ov_path)).convert_alpha()
                    self.sleeping_head = pygame.image.load(str(hd_path)).convert_alpha()
        painting = next((prop for prop in self.props if prop["kind"] == "picture_frame"), None)
        self.painting_image = painting["image"] if painting else None
        zoom_path = ART / "sprites" / "picture_frame_zoom.png"
        if not self.USE_PYTHON_FALLBACK and zoom_path.is_file():
            self.painting_preview = pygame.image.load(str(zoom_path)).convert_alpha()
        elif self.painting_image:
            self.painting_preview = pygame.transform.scale(self.painting_image, (224, 224))
        else:
            self.painting_preview = None
        self.painting_message = painting["message"] if painting else ""
        self.painting_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.painting_overlay.fill((15, 17, 24, 178))
        self.nearby = None
        self.notice = "The morning is quiet. Your first day is waiting."
        self.notice_frames = 240
        self.font = pygame.font.Font(None, 23)
        self.small_caps_font = pygame.font.Font(None, 17)
        self.dialogue = (
            DialogueBox(self.dialogue_bank, state=self.game_state)
            if self.dialogue_bank is not None
            else None
        )

    def _load_python_fallback(self):
        """Build the original Python-authored room for fallback/reference use."""
        self.room_tiles = self._room_layout()
        self.props = self._make_props()
        solids = [item["solid"] for item in self.props if item.get("solid")]
        self.map = TileMap(self.room_tiles, solids)

    def _load_tiled_room(self):
        map_path = Path(__file__).resolve().with_name("bedroom_candidate_v6.tmx")
        self.map = TiledTileMap(map_path)
        if self.map.player_spawn_layer is None:
            raise ValueError("Active bedroom map is missing the Player Spawn layer")
        spawn_objects = {obj.name: obj for obj in self.map.player_spawn_layer}
        if "player_spawn" not in spawn_objects:
            raise ValueError("Active bedroom map is missing the authoritative player_spawn object")
        spawn_object = spawn_objects["player_spawn"]
        self.player_spawn = (round(spawn_object.x), round(spawn_object.y))
        self.player_sprite_path = self.map.resolve_asset_path(spawn_object.properties["asset"])
        self.player_collision_size = (
            int(spawn_object.properties.get("collision_width", 30)),
            int(spawn_object.properties.get("collision_height", 20)),
        )
        self.proposed_wake_spawn = (
            (round(spawn_objects["proposed_wake_spawn"].x), round(spawn_objects["proposed_wake_spawn"].y))
            if "proposed_wake_spawn" in spawn_objects else None
        )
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
        existing_messages = self._existing_interaction_messages()

        self.props = []
        for tiled_object in self.map.prop_layer:
            kind = tiled_object.properties.get("kind", tiled_object.name)
            image = self.map.load_prop_image(tiled_object)
            size = (round(tiled_object.width), round(tiled_object.height))
            if image.get_size() != size:
                image = pygame.transform.scale(image, size)
            rect = pygame.Rect(
                round(tiled_object.x),
                round(tiled_object.y),
                round(tiled_object.width),
                round(tiled_object.height),
            )
            solid = collision_by_name.get(f"{kind}_collision")
            split_y = None
            if kind in self.PARTIAL_OCCLUSION_PROPS and solid:
                split_y = solid.top - rect.top
                if not 0 < split_y < rect.height:
                    raise ValueError(f"Invalid occlusion split for {kind!r}: {split_y}")

            opaque = image.get_bounding_rect()
            opaque_rect = (
                opaque.move(rect.x, rect.y) if opaque.width > 0 and opaque.height > 0 else rect.copy()
            )
            prop = {
                "kind": kind,
                "name": display_names.get(kind, kind.replace("_", " ").title()),
                "image": image,
                "rect": rect,
                "opaque_rect": opaque_rect,
                "message": tiled_object.properties.get("interaction") or existing_messages.get(kind),
                "solid": solid,
                "layer": tiled_object.properties.get("render_layer") or (
                    "rug" if kind in {"rug", "entrance_carpet"}
                    else "wall" if kind in wall_props
                    else "detail" if kind in detail_props
                    else "furniture"
                ),
                "depth_sort_y": int(
                    tiled_object.properties.get("depth_sort_y", round(tiled_object.y + tiled_object.height))
                ),
                "occlusion_split_y": split_y,
            }
            if split_y is not None:
                prop["occlusion_slices"] = {
                    "rear": {
                        "image": image.subsurface((0, 0, rect.width, split_y)),
                        "rect": pygame.Rect(rect.x, rect.y, rect.width, split_y),
                    },
                    "foreground": {
                        "image": image.subsurface((0, split_y, rect.width, rect.height - split_y)),
                        "rect": pygame.Rect(
                            rect.x, rect.y + split_y, rect.width, rect.height - split_y
                        ),
                    },
                }
            self.props.append(prop)

    def _existing_interaction_messages(self):
        """Prefer data/dialogues/bedroom.json; fall back to legacy bedroom.tmx if absent."""
        if getattr(self, "dialogue_bank", None) is not None:
            return {
                node_id: self.dialogue_bank.primary_text(node_id)
                for node_id in self.dialogue_bank.nodes
                if node_id not in {"bed_sleep", "nothing"}
            }
        legacy_map = Path(__file__).resolve().with_name("bedroom.tmx")
        root = ET.parse(legacy_map).getroot()
        prop_group = next(
            (group for group in root.findall("objectgroup") if group.get("name") == "Bedroom Props"),
            None,
        )
        if prop_group is None:
            return {}
        messages = {}
        for obj in prop_group.findall("object"):
            kind = obj.get("name")
            interaction = next(
                (
                    prop.get("value")
                    for prop in obj.findall("./properties/property")
                    if prop.get("name") == "interaction"
                ),
                None,
            )
            if interaction:
                messages[kind] = interaction
        return messages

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
            rect = pygame.Rect(x, y, image.get_width(), image.get_height())
            opaque = image.get_bounding_rect()
            opaque_rect = (
                opaque.move(rect.x, rect.y) if opaque.width > 0 and opaque.height > 0 else rect.copy()
            )
            return {
                "kind": kind or name,
                "name": label or name.replace("_", " ").title(),
                "image": image,
                "rect": rect,
                "opaque_rect": opaque_rect,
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

    @staticmethod
    def _rect_distance(a, b):
        dx = max(0, a.left - b.right, b.left - a.right)
        dy = max(0, a.top - b.bottom, b.top - a.bottom)
        return (dx * dx + dy * dy) ** 0.5

    def _find_nearby_prop(self):
        facing_vectors = {
            "up": (0, -1),
            "down": (0, 1),
            "left": (-1, 0),
            "right": (1, 0),
        }
        fx, fy = facing_vectors.get(self.player.direction, (0, 1))
        # Forward-biased proximity box (GBA RPG feel): keeps the initial spawn
        # quiet while facing down and lets players target what they face.
        reach = self.player.rect.move(fx * 12, fy * 12).inflate(24, 24)

        # The wall-mounted picture sits high on the plaster wall, so keep an
        # upward reach margin when facing up or standing directly underneath
        # without stealing interactions while facing away (e.g. left at the bed).
        picture = next((prop for prop in self.props if prop["kind"] == "picture_frame"), None)
        if picture and picture.get("message") and self.player.direction != "left":
            picture_reach = self.player.rect.inflate(48, 48)
            picture_reach.top -= 40
            picture_reach.height += 40
            picture_reach.left -= 12
            picture_reach.width += 24
            if picture_reach.colliderect(picture.get("opaque_rect", picture["rect"])):
                return picture

        candidates = []
        for prop in self.props:
            if not prop.get("message"):
                continue
            target = prop.get("opaque_rect", prop["rect"])
            if prop["layer"] == "detail":
                # Small tabletop props sit atop solid furniture. Check their
                # horizontal/vertical zone from the furniture edge so players can
                # still inspect the notebook, lamp, and alarm clock directly.
                probe = reach.inflate(18, 84)
                if not probe.colliderect(target):
                    continue
                if abs(self.player.rect.centerx - target.centerx) <= 22:
                    edge_dist = -4.0 if prop["kind"] != "open_notebook" else (
                        4.0 if 96 <= self.player.rect.centerx <= 148 else -4.0
                    )
                else:
                    edge_dist = self._rect_distance(self.player.rect, target) + 12.0
            elif prop["layer"] == "wall" and self.player.direction == "up":
                # Wall-mounted objects (window, mirror, photo) hang above the
                # baseboard seam, so extend upward reach cleanly when facing up.
                wall_probe = reach.inflate(0, 32)
                wall_probe.top -= 16
                if not wall_probe.colliderect(target):
                    continue
                anchor = prop["solid"] or target
                edge_dist = self._rect_distance(self.player.rect, anchor)
            else:
                if not reach.colliderect(target):
                    continue
                anchor = prop["solid"] or target
                edge_dist = self._rect_distance(self.player.rect, anchor)

            anchor = prop["solid"] or target
            vx = anchor.centerx - self.player.rect.centerx
            vy = anchor.centery - self.player.rect.centery
            length = max(1.0, (vx * vx + vy * vy) ** 0.5)
            alignment = (vx * fx + vy * fy) / length
            facing_bonus = -10.0 if alignment > 0.3 else (8.0 if alignment < -0.25 else 0.0)
            score = edge_dist + facing_bonus
            candidates.append((score, edge_dist, prop))

        if not candidates:
            return None
        return min(candidates, key=lambda entry: (entry[0], entry[1]))[2]

    def handle_escape(self):
        if self.painting_open:
            self.painting_open = False
            return True
        if self.dialogue and self.dialogue.handle_escape():
            return True
        if self.sleeping_in_bed:
            self._wake_from_bed()
            return True
        return False

    def _run_dialogue_actions(self, actions):
        for action in actions:
            atype = action.get("type")
            if atype == "sleep_in_bed" and self.bed_overlay is not None:
                self.pre_sleep_pos = self.player.rect.topleft
                self.sleeping_in_bed = True
                self.notice = "You slip under the covers. (E or move to get up)"
                self.notice_frames = 260
            elif atype == "open_popup" and action.get("target") == "picture_frame":
                self.painting_open = True
                self.notice = self.painting_message
                self.notice_frames = 260

    def _wake_from_bed(self):
        self.sleeping_in_bed = False
        if self.pre_sleep_pos is not None:
            self.player.rect.topleft = self.pre_sleep_pos
            self.player.pos.update(self.pre_sleep_pos)
            self.pre_sleep_pos = None
        self.notice = "You get out of bed."
        self.notice_frames = 140

    def update(self, events=None):
        events = events or ()
        if self.painting_open:
            if any(
                event.type == pygame.KEYDOWN and event.key in (INTERACTION_KEY, pygame.K_ESCAPE)
                for event in events
            ):
                self.painting_open = False
            return

        if self.dialogue and self.dialogue.active:
            actions = self.dialogue.update(events)
            self._run_dialogue_actions(actions)
            return

        if self.sleeping_in_bed:
            keys = pygame.key.get_pressed()
            move_pressed = any(
                keys[k] for k in (
                    pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d,
                    pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                )
            )
            e_pressed = any(
                event.type == pygame.KEYDOWN and event.key == INTERACTION_KEY for event in events
            )
            if move_pressed or e_pressed:
                self._wake_from_bed()
            return

        self.player.movement(self.map)
        self.camera.update(self.player, self.map.width, self.map.height)
        self.nearby = self._find_nearby_prop()
        if self.notice_frames:
            self.notice_frames -= 1
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == INTERACTION_KEY:
                if self.nearby and self.nearby["kind"] == "picture_frame":
                    self.game_state.set_flag("inspected_picture_frame", True)
                    self.painting_open = True
                    self.notice = self.painting_message
                    self.notice_frames = 260
                elif self.nearby and self.dialogue and self.dialogue_bank:
                    kind = self.nearby["kind"]
                    node_id = "bed_sleep" if (kind == "bed" and self.bed_overlay is not None) else kind
                    self.notice = self.nearby["message"] or ""
                    self.notice_frames = 260
                    if self.dialogue_bank.has_node(node_id):
                        actions = self.dialogue.start(node_id)
                        self._run_dialogue_actions(actions)
                elif self.nearby:
                    self.notice = self.nearby["message"]
                    self.notice_frames = 260
                else:
                    self.notice = (
                        self.dialogue_bank.primary_text("nothing")
                        if self.dialogue_bank and self.dialogue_bank.has_node("nothing")
                        else "Nothing nearby catches your attention."
                    )
                    self.notice_frames = 260

    def draw(self, screen):
        screen.fill((33, 31, 34))
        self.map.draw(screen, self.camera)
        for prop in self.props:
            if prop["layer"] in ("wall", "rug"):
                self._draw_prop(screen, prop)
                if prop["kind"] == "mirror" and not self.sleeping_in_bed:
                    self._draw_mirror_reflection(screen, prop)

        furniture_props = [prop for prop in self.props if prop["layer"] == "furniture"]
        split_props = [prop for prop in furniture_props if prop.get("occlusion_slices")]

        # Keep the rear of tall furniture behind actors. Its lower foreground
        # section remains in the foot-depth-sorted actor list below.
        for prop in split_props:
            self._draw_ground_shadow(screen, prop)
            self._draw_prop_slice(screen, prop, "rear")

        actors = []
        for prop in furniture_props:
            if prop.get("occlusion_slices"):
                foreground = prop["occlusion_slices"]["foreground"]
                actors.append({
                    **prop,
                    **foreground,
                    "render_part": "foreground",
                    "sort_y": prop.get("depth_sort_y", prop["rect"].bottom),
                })
            else:
                actors.append({
                    **prop,
                    "sort_y": prop.get("depth_sort_y", prop["rect"].bottom),
                })
        actors.append({"layer": "player", "sort_y": self.player.rect.bottom, "image": None})
        actors.sort(key=lambda actor: actor["sort_y"])
        for actor in actors:
            if actor["layer"] == "player":
                if not self.sleeping_in_bed:
                    self.player.draw(screen, self.camera)
            else:
                if actor.get("render_part") != "foreground":
                    self._draw_ground_shadow(screen, actor)
                self._draw_prop(screen, actor)
                if (
                    self.sleeping_in_bed
                    and actor.get("kind") == "bed"
                    and actor.get("render_part") == "foreground"
                    and self.bed_overlay is not None
                    and self.sleeping_head is not None
                ):
                    bed_prop = next(p for p in self.props if p["kind"] == "bed")
                    bx = bed_prop["rect"].x - int(self.camera.offset.x)
                    by = bed_prop["rect"].y - int(self.camera.offset.y)
                    # Draw MC head resting on the plump pillow, then blanket overlay on top!
                    screen.blit(self.sleeping_head, (bx + 32, by + 20))
                    screen.blit(self.bed_overlay, (bx, by))

        for prop in self.props:
            if prop["layer"] == "detail":
                self._draw_prop(screen, prop)

        dialogue_open = bool(self.dialogue and self.dialogue.active)
        self._draw_hud(screen, show_message_panel=not (self.painting_open or dialogue_open))
        if dialogue_open:
            self.dialogue.draw(screen)
        if self.painting_open:
            self._draw_painting_window(screen)

    def _draw_ground_shadow(self, screen, prop):
        # Anchor subtle contact shadows tightly beneath actual opaque pixels
        # rather than padded canvas bottoms so furniture never looks floating.
        # Back-wall furniture (resting flush against baseboard) uses a tighter flat
        # foot-line shadow so it never reads pulled away from the wall.
        anchor = prop.get("opaque_rect", prop["rect"])
        solid = prop.get("solid")
        wall_floor_y = (
            int(self.map.tmx.properties.get("floor_start_y", 160))
            if not self.USE_PYTHON_FALLBACK
            else 160
        )
        flush_wall = bool(solid and solid.top <= wall_floor_y + 2)
        width = max(24, min(142, int(anchor.width * (0.94 if flush_wall else 0.90))))
        height = 5 if flush_wall else max(6, min(10, width // 14))
        alpha = 46 if flush_wall else 56
        size = (width, height, alpha)
        if size not in self.shadow_cache:
            shadow = pygame.Surface((width, height), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (32, 23, 18, alpha), shadow.get_rect())
            self.shadow_cache[size] = shadow
        x = anchor.centerx - width // 2 - int(self.camera.offset.x)
        y = anchor.bottom - (3 if flush_wall else height // 2 - 1) - int(self.camera.offset.y)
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
        close_hint = self.small_caps_font.render("E / ESC   CLOSE", False, (226, 185, 111))
        screen.blit(close_hint, (panel.centerx - close_hint.get_width() // 2, panel.bottom - 30))

    def _draw_mirror_reflection(self, screen, mirror_prop):
        """Render a clipped, tinted live reflection of the protagonist inside the mirror glass."""
        mrect = mirror_prop["rect"].move(-int(self.camera.offset.x), -int(self.camera.offset.y))
        dist_x = abs(self.player.rect.centerx - mirror_prop["rect"].centerx)
        dist_y = self.player.rect.bottom - mirror_prop["rect"].bottom
        if dist_x > 160 or dist_y < -40 or dist_y > 260:
            return
        fade = max(0.0, 1.0 - max(0, dist_x - 35) / 125.0) * max(0.0, 1.0 - max(0, dist_y - 30) / 230.0)
        alpha = int(145 * fade)
        if alpha <= 8:
            return

        # Mirror faces south, so player walking up toward it sees their front face!
        reflected_dir = {"up": "down", "down": "up", "left": "left", "right": "right"}[self.player.direction]
        row = {"down": 0, "left": 1, "right": 2, "up": 3}[reflected_dir]
        src = pygame.Rect(
            self.player.frame * self.player.FRAME_WIDTH,
            row * self.player.FRAME_HEIGHT,
            self.player.FRAME_WIDTH,
            self.player.FRAME_HEIGHT,
        )
        frame = self.player.sprite.subsurface(src).copy()
        frame.set_alpha(alpha)

        glass = pygame.Rect(mrect.x + 16, mrect.y + 20, max(8, mrect.width - 32), max(8, mrect.height - 30))
        dx = self.player.rect.centerx - mirror_prop["rect"].centerx
        rx = glass.centerx + int(dx * 0.35) - self.player.FRAME_WIDTH // 2
        ry = glass.bottom - self.player.FRAME_HEIGHT + 2

        prev_clip = screen.get_clip()
        screen.set_clip(glass)
        screen.blit(frame, (rx, ry))
        screen.set_clip(prev_clip)

    def _draw_prop(self, screen, prop):
        rect = prop["rect"].move(-int(self.camera.offset.x), -int(self.camera.offset.y))
        screen.blit(prop["image"], rect.topleft)

    def _draw_prop_slice(self, screen, prop, part):
        image_and_rect = prop["occlusion_slices"][part]
        self._draw_prop(screen, {**prop, **image_and_rect, "render_part": part})

    def _draw_hud(self, screen, show_message_panel=True):
        framed = (
            bool(self.map.tmx.properties.get("framed_hud", False))
            if not self.USE_PYTHON_FALLBACK
            else False
        )
        top_y = 10 if framed else 35
        self._draw_panel(screen, pygame.Rect(24, top_y, 256, 38))
        screen.blit(self.small_caps_font.render("DREAMFALL  /  EPISODE 1", False, (232, 218, 194)), (36, top_y + 5))
        screen.blit(self.small_caps_font.render("REALITY", False, (225, 183, 106)), (36, top_y + 22))

        clock_panel = pygame.Rect(WIDTH - 137, top_y, 113, 35)
        self._draw_panel(screen, clock_panel)
        time_text = self.small_caps_font.render("7:14 AM", False, (240, 226, 204))
        screen.blit(time_text, (clock_panel.centerx - time_text.get_width() // 2, top_y + 11))

        if not show_message_panel:
            return
        msg_h = 72 if framed else 78
        msg_y = HEIGHT - 82 if framed else HEIGHT - 130
        message_panel = pygame.Rect(WIDTH - 466, msg_y, 442, msg_h)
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
