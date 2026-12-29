"""Reusable JSON-driven typewriter dialogue and branching-choice system.

Designed to stay lightweight on integrated graphics and strictly decoupled from
scene implementations: state mutations go through GameState, while UI/scene
actions (such as opening a popup or sleeping in bed) are returned to the caller.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import pygame

from settings import HEIGHT, INTERACTION_KEY, WIDTH
from systems.game_state import GameState

DIALOGUE_VERSION = 1
MAX_CHAIN_DEPTH = 16


class DialogueError(ValueError):
    """Raised when a dialogue JSON file or node definition is invalid."""


def _evaluate_npc_condition(state: GameState, cond: Mapping[str, Any]) -> bool:
    npc_id = cond.get("id")
    if not isinstance(npc_id, str) or not npc_id:
        raise DialogueError(f"NPC condition requires non-empty 'id', got {cond!r}")
    npc = state.get_npc(npc_id)
    if "corrupted" in cond and npc.corrupted is not bool(cond["corrupted"]):
        return False
    checks = (
        ("min_trust", npc.trust, ">="),
        ("max_trust", npc.trust, "<="),
        ("min_fear", npc.fear, ">="),
        ("max_fear", npc.fear, "<="),
        ("min_suspicion", npc.suspicion, ">="),
        ("max_suspicion", npc.suspicion, "<="),
        ("min_stability", npc.stability, ">="),
        ("max_stability", npc.stability, "<="),
    )
    for key, actual, op in checks:
        if key not in cond:
            continue
        bound = cond[key]
        if op == ">=" and actual < bound:
            return False
        if op == "<=" and actual > bound:
            return False
    return True


def evaluate_conditions(state: GameState | None, conditions: Mapping[str, Any] | None) -> bool:
    """Return True when every condition matches the current GameState."""
    if not conditions:
        return True
    if state is None:
        return False

    if "has_flag" in conditions:
        keys = conditions["has_flag"]
        if isinstance(keys, str):
            keys = [keys]
        if any(not state.has_flag(key) for key in keys):
            return False

    if "not_flag" in conditions:
        keys = conditions["not_flag"]
        if isinstance(keys, str):
            keys = [keys]
        if any(state.has_flag(key) for key in keys):
            return False

    if "has_item" in conditions:
        spec = conditions["has_item"]
        if isinstance(spec, str):
            if state.item_count(spec) < 1:
                return False
        elif isinstance(spec, Mapping):
            item_id = spec.get("id")
            needed = int(spec.get("count", 1))
            if not isinstance(item_id, str) or state.item_count(item_id) < needed:
                return False

    if "in_dream" in conditions and state.in_dream is not bool(conditions["in_dream"]):
        return False

    if "min_death_count" in conditions and state.death_count < int(conditions["min_death_count"]):
        return False

    if "npc" in conditions:
        npc_specs = conditions["npc"]
        if isinstance(npc_specs, Mapping):
            npc_specs = [npc_specs]
        if any(not _evaluate_npc_condition(state, spec) for spec in npc_specs):
            return False

    return True


def apply_effects(state: GameState | None, effects: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Apply GameState mutations and return scene-level action dicts."""
    actions: list[dict[str, Any]] = []
    for effect in effects:
        etype = effect.get("type")
        if etype == "set_flag":
            if state is not None:
                state.set_flag(str(effect["key"]), bool(effect.get("value", True)))
        elif etype == "adjust_npc":
            if state is not None:
                state.adjust_npc(
                    str(effect["npc"]),
                    trust=int(effect.get("trust", 0)),
                    fear=int(effect.get("fear", 0)),
                    suspicion=int(effect.get("suspicion", 0)),
                    stability=int(effect.get("stability", 0)),
                )
        elif etype == "corrupt_npc":
            if state is not None:
                state.corrupt_npc(str(effect["npc"]))
        elif etype == "restore_npc":
            if state is not None:
                state.restore_npc(
                    str(effect["npc"]),
                    str(effect["item"]),
                    trust_penalty=int(effect.get("trust_penalty", 10)),
                    fear_penalty=int(effect.get("fear_penalty", 15)),
                )
        elif etype == "give_item":
            if state is not None:
                state.add_item(str(effect["item"]), int(effect.get("count", 1)))
        elif etype == "consume_item":
            if state is not None:
                state.consume_item(str(effect["item"]), int(effect.get("count", 1)))
        elif etype == "set_checkpoint":
            if state is not None:
                pos = effect["position"]
                state.set_checkpoint(
                    str(effect["scene"]),
                    (int(pos[0]), int(pos[1])),
                    str(effect.get("facing", "down")),
                    str(effect.get("label", "")),
                )
        else:
            # Forward scene-specific actions (e.g. open_popup, sleep_in_bed) cleanly.
            actions.append(dict(effect))
    return actions


@dataclass
class DialoguePage:
    text: str
    speaker: str | None = None
    portrait: str | None = None
    conditions: dict[str, Any] | None = None


@dataclass
class DialogueChoice:
    label: str
    next: str | None = None
    conditions: dict[str, Any] | None = None
    effects: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class DialogueNode:
    node_id: str
    speaker: str = ""
    portrait: str | None = None
    pages: list[DialoguePage] = field(default_factory=list)
    choices: list[DialogueChoice] = field(default_factory=list)
    next: str | None = None
    effects: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class DialogueBank:
    nodes: dict[str, DialogueNode]

    def has_node(self, node_id: str) -> bool:
        return node_id in self.nodes

    def get_node(self, node_id: str) -> DialogueNode:
        if node_id not in self.nodes:
            raise DialogueError(f"Unknown dialogue node: {node_id!r}")
        return self.nodes[node_id]

    def primary_text(self, node_id: str) -> str:
        node = self.nodes.get(node_id)
        if not node or not node.pages:
            return ""
        return node.pages[0].text


def _parse_effects(raw: Any, context: str) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise DialogueError(f"{context}.effects must be a list")
    parsed: list[dict[str, Any]] = []
    for idx, item in enumerate(raw):
        if not isinstance(item, Mapping) or not isinstance(item.get("type"), str):
            raise DialogueError(f"{context}.effects[{idx}] must be an object with string 'type'")
        parsed.append(dict(item))
    return parsed


def _parse_conditions(raw: Any, context: str) -> dict[str, Any] | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise DialogueError(f"{context}.conditions must be an object")
    return dict(raw)


def load_dialogue_file(path: str | Path) -> DialogueBank:
    """Load and validate a versioned JSON dialogue file."""
    file_path = Path(path)
    try:
        raw_text = file_path.read_text(encoding="utf-8")
        payload = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        raise DialogueError(f"Failed to read dialogue file {file_path}: {exc}") from exc

    if not isinstance(payload, Mapping):
        raise DialogueError(f"{file_path}: root payload must be an object")
    version = payload.get("version")
    if isinstance(version, bool) or version != DIALOGUE_VERSION:
        raise DialogueError(f"{file_path}: unsupported dialogue version {version!r} (expected {DIALOGUE_VERSION})")

    raw_nodes = payload.get("nodes")
    if not isinstance(raw_nodes, Mapping):
        raise DialogueError(f"{file_path}: 'nodes' must be an object")

    nodes: dict[str, DialogueNode] = {}
    for node_id, raw_node in raw_nodes.items():
        if not isinstance(node_id, str) or not isinstance(raw_node, Mapping):
            raise DialogueError(f"{file_path}: invalid node entry {node_id!r}")
        ctx = f"{file_path}:{node_id}"
        speaker = raw_node.get("speaker", "")
        if not isinstance(speaker, str):
            raise DialogueError(f"{ctx}.speaker must be a string")
        portrait = raw_node.get("portrait")
        if portrait is not None and not isinstance(portrait, str):
            raise DialogueError(f"{ctx}.portrait must be a string or null")

        pages: list[DialoguePage] = []
        raw_pages = raw_node.get("pages")
        if raw_pages is None and "text" in raw_node:
            raw_pages = [{"text": raw_node["text"]}]
        if not isinstance(raw_pages, list):
            raise DialogueError(f"{ctx}.pages must be a list")
        for idx, raw_page in enumerate(raw_pages):
            if isinstance(raw_page, str):
                pages.append(DialoguePage(text=raw_page))
                continue
            if not isinstance(raw_page, Mapping) or not isinstance(raw_page.get("text"), str):
                raise DialogueError(f"{ctx}.pages[{idx}] must be a string or object with 'text'")
            p_speaker = raw_page.get("speaker")
            if p_speaker is not None and not isinstance(p_speaker, str):
                raise DialogueError(f"{ctx}.pages[{idx}].speaker must be a string or null")
            p_portrait = raw_page.get("portrait")
            if p_portrait is not None and not isinstance(p_portrait, str):
                raise DialogueError(f"{ctx}.pages[{idx}].portrait must be a string or null")
            pages.append(
                DialoguePage(
                    text=raw_page["text"],
                    speaker=p_speaker,
                    portrait=p_portrait,
                    conditions=_parse_conditions(raw_page.get("conditions"), f"{ctx}.pages[{idx}]"),
                )
            )

        choices: list[DialogueChoice] = []
        raw_choices = raw_node.get("choices", [])
        if not isinstance(raw_choices, list):
            raise DialogueError(f"{ctx}.choices must be a list")
        for idx, raw_choice in enumerate(raw_choices):
            if not isinstance(raw_choice, Mapping) or not isinstance(raw_choice.get("label"), str):
                raise DialogueError(f"{ctx}.choices[{idx}] must be an object with string 'label'")
            nxt = raw_choice.get("next")
            if nxt is not None and not isinstance(nxt, str):
                raise DialogueError(f"{ctx}.choices[{idx}].next must be a string or null")
            choices.append(
                DialogueChoice(
                    label=raw_choice["label"],
                    next=nxt,
                    conditions=_parse_conditions(raw_choice.get("conditions"), f"{ctx}.choices[{idx}]"),
                    effects=_parse_effects(raw_choice.get("effects"), f"{ctx}.choices[{idx}]"),
                )
            )

        nxt = raw_node.get("next")
        if nxt is not None and not isinstance(nxt, str):
            raise DialogueError(f"{ctx}.next must be a string or null")

        nodes[node_id] = DialogueNode(
            node_id=node_id,
            speaker=speaker,
            portrait=portrait,
            pages=pages,
            choices=choices,
            next=nxt,
            effects=_parse_effects(raw_node.get("effects"), ctx),
        )

    return DialogueBank(nodes=nodes)


def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    """Word-wrap text preserving explicit line breaks without overflowing max_width."""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] > max_width and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
    return lines or [""]


class DialogueBox:
    """GBA-inspired bottom dialogue & branching-choice panel with typewriter reveal."""

    def __init__(
        self,
        bank: DialogueBank,
        state: GameState | None = None,
        *,
        chars_per_tick: float = 1.6,
        portraits: dict[str, pygame.Surface] | None = None,
    ):
        self.bank = bank
        self.state = state
        self.chars_per_tick = chars_per_tick
        self.portraits = dict(portraits or {})
        self.active = False
        self.current_node: DialogueNode | None = None
        self.pages: list[DialoguePage] = []
        self.page_index = 0
        self.choices: list[DialogueChoice] = []
        self.selected_choice = 0
        self.revealed_chars = 0.0
        self.cursor_tick = 0
        self.body_font = pygame.font.Font(None, 26)
        self.name_font = pygame.font.Font(None, 20)
        self.hint_font = pygame.font.Font(None, 18)

    @property
    def current_page(self) -> DialoguePage | None:
        if not self.active or not (0 <= self.page_index < len(self.pages)):
            return None
        return self.pages[self.page_index]

    @property
    def is_typing(self) -> bool:
        page = self.current_page
        return bool(page and self.revealed_chars < len(page.text))

    @property
    def showing_choices(self) -> bool:
        return (
            self.active
            and not self.is_typing
            and self.page_index == len(self.pages) - 1
            and bool(self.choices)
        )

    def start(self, node_id: str, *, _depth: int = 0) -> list[dict[str, Any]]:
        """Open a dialogue node, filtering pages/choices against GameState."""
        if _depth > MAX_CHAIN_DEPTH:
            self.close()
            raise DialogueError(f"Dialogue node chain exceeded max depth at {node_id!r}")

        node = self.bank.get_node(node_id)
        visible_pages = [p for p in node.pages if evaluate_conditions(self.state, p.conditions)]
        visible_choices = [c for c in node.choices if evaluate_conditions(self.state, c.conditions)]

        if not visible_pages:
            actions = apply_effects(self.state, node.effects)
            if node.next:
                actions.extend(self.start(node.next, _depth=_depth + 1))
                return actions
            self.close()
            return actions

        self.active = True
        self.current_node = node
        self.pages = visible_pages
        self.page_index = 0
        self.choices = visible_choices
        self.selected_choice = 0
        self.revealed_chars = 0.0
        self.cursor_tick = 0
        return []

    def close(self) -> None:
        self.active = False
        self.current_node = None
        self.pages = []
        self.page_index = 0
        self.choices = []
        self.selected_choice = 0
        self.revealed_chars = 0.0

    def handle_escape(self) -> bool:
        if not self.active:
            return False
        self.close()
        return True

    def advance(self) -> list[dict[str, Any]]:
        """Fast-forward typing, step to next page, confirm choice, or close node."""
        page = self.current_page
        node = self.current_node
        if page is None or node is None:
            return []

        if self.revealed_chars < len(page.text):
            self.revealed_chars = float(len(page.text))
            return []

        if self.page_index + 1 < len(self.pages):
            self.page_index += 1
            self.revealed_chars = 0.0
            return []

        if self.choices:
            choice = self.choices[self.selected_choice]
            actions = apply_effects(self.state, node.effects)
            actions.extend(apply_effects(self.state, choice.effects))
            next_id = choice.next
            if next_id:
                actions.extend(self.start(next_id))
            else:
                self.close()
            return actions

        actions = apply_effects(self.state, node.effects)
        next_id = node.next
        if next_id:
            actions.extend(self.start(next_id))
        else:
            self.close()
        return actions

    def update(self, events=None) -> list[dict[str, Any]]:
        """Advance typewriter and handle E/Space/Enter/Up/Down events."""
        if not self.active:
            return []
        self.cursor_tick += 1
        page = self.current_page
        if page and self.revealed_chars < len(page.text):
            self.revealed_chars = min(float(len(page.text)), self.revealed_chars + self.chars_per_tick)

        actions: list[dict[str, Any]] = []
        for event in events or ():
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                self.close()
                return actions
            if self.showing_choices and event.key in (pygame.K_UP, pygame.K_w):
                self.selected_choice = (self.selected_choice - 1) % len(self.choices)
            elif self.showing_choices and event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_choice = (self.selected_choice + 1) % len(self.choices)
            elif event.key in (INTERACTION_KEY, pygame.K_RETURN, pygame.K_SPACE):
                actions.extend(self.advance())
                if not self.active:
                    break
        return actions

    def _resolve_portrait(self, page: DialoguePage) -> pygame.Surface | None:
        key = page.portrait if page.portrait is not None else (
            self.current_node.portrait if self.current_node else None
        )
        if not key:
            return None
        return self.portraits.get(key)

    def draw(self, screen: pygame.Surface) -> None:
        page = self.current_page
        node = self.current_node
        if page is None or node is None:
            return

        panel_w = min(WIDTH - 120, 880)
        panel_x = (WIDTH - panel_w) // 2
        text_x = panel_x + 24
        portrait = self._resolve_portrait(page)
        portrait_right = panel_x + 94
        max_text_w = panel_x + panel_w - 26 - (portrait_right + 18 if portrait is not None else text_x)
        visible_text = page.text[: int(self.revealed_chars)]
        # Pre-wrap full page text so box height never jumps mid-typing.
        full_lines = wrap_text(self.body_font, page.text, max_text_w)
        lines = wrap_text(self.body_font, visible_text, max_text_w)
        text_block_h = max(1, min(3, len(full_lines))) * 26

        choice_rows = len(self.choices) if self.showing_choices else 0
        min_body_h = 98 if portrait is not None else 76
        panel_h = max(min_body_h, 22 + text_block_h + 26) + (choice_rows * 26 + 8 if choice_rows else 0)
        panel = pygame.Rect(panel_x, HEIGHT - panel_h - 18, panel_w, panel_h)

        backdrop = pygame.Surface(panel.size, pygame.SRCALPHA)
        backdrop.fill((30, 34, 42, 238))
        screen.blit(backdrop, panel.topleft)
        pygame.draw.rect(screen, (198, 147, 92), panel, 2, border_radius=4)
        pygame.draw.rect(screen, (97, 72, 53), panel.inflate(-10, -10), 1, border_radius=2)

        speaker = page.speaker if page.speaker is not None else node.speaker
        if speaker:
            tag_surf = self.name_font.render(speaker.upper(), False, (244, 222, 184))
            tag_w = max(92, tag_surf.get_width() + 26)
            tag_rect = pygame.Rect(panel.x + 18, panel.y - 24, tag_w, 26)
            tag_bg = pygame.Surface(tag_rect.size, pygame.SRCALPHA)
            tag_bg.fill((30, 34, 42, 242))
            screen.blit(tag_bg, tag_rect.topleft)
            pygame.draw.rect(screen, (198, 147, 92), tag_rect, 2, border_radius=3)
            screen.blit(tag_surf, (tag_rect.centerx - tag_surf.get_width() // 2, tag_rect.y + 6))

        if portrait is not None:
            p_rect = pygame.Rect(panel.x + 18, panel.y + 18, 76, 76)
            pygame.draw.rect(screen, (20, 22, 28), p_rect)
            pygame.draw.rect(screen, (140, 108, 72), p_rect, 1)
            scaled = portrait if portrait.get_size() == (72, 72) else pygame.transform.scale(portrait, (72, 72))
            screen.blit(scaled, (p_rect.x + 2, p_rect.y + 2))
            text_x = p_rect.right + 18

        y = panel.y + 22
        for line in lines[:3]:
            screen.blit(self.body_font.render(line, False, (246, 237, 219)), (text_x, y))
            y += 26

        if self.showing_choices:
            cy = panel.y + 22 + text_block_h + 12
            for idx, choice in enumerate(self.choices):
                selected = idx == self.selected_choice
                row_rect = pygame.Rect(text_x - 6, cy - 2, panel.right - text_x - 20, 24)
                if selected:
                    pygame.draw.rect(screen, (58, 52, 46), row_rect, border_radius=3)
                    pygame.draw.rect(screen, (225, 183, 106), row_rect, 1, border_radius=3)
                prefix = "> " if selected else "  "
                color = (244, 214, 146) if selected else (216, 206, 188)
                screen.blit(self.body_font.render(f"{prefix}{choice.label}", False, color), (text_x, cy))
                cy += 26
        elif not self.is_typing:
            bob = 2 if (self.cursor_tick // 18) % 2 else 0
            hint = "E  NEXT" if self.page_index + 1 < len(self.pages) else "E  CLOSE"
            hint_surf = self.hint_font.render(hint, False, (225, 183, 106))
            screen.blit(hint_surf, (panel.right - hint_surf.get_width() - 20, panel.bottom - 24 + bob))
