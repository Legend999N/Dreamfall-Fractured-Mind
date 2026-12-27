"""Persistent gameplay state models for DreamFall.

Keeps story flags, inventory, protagonist death count, checkpoints, and per-NPC
psychology/corruption state in one serializable, Pygame-free structure so scenes,
dialogue, and save/load all share a single source of truth.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

SAVE_VERSION = 1
VALID_FACINGS = ("up", "down", "left", "right")
DEFAULT_BEDROOM_SPAWN = (207, 268)


def _clamp_stat(value: Any, low: int = 0, high: int = 100) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Expected numeric stat value, got {value!r}")
    return max(low, min(high, int(value)))


def _require_bool(value: Any, name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"Expected boolean for {name}, got {value!r}")
    return value


def _require_int(value: Any, name: str, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Expected integer for {name}, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value!r}")
    return value


def _require_str(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"Expected string for {name}, got {value!r}")
    return value


def _require_position(value: Any, name: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"Expected [x, y] position for {name}, got {value!r}")
    return (_require_int(value[0], f"{name}.x"), _require_int(value[1], f"{name}.y"))


def _require_facing(value: Any, name: str) -> str:
    facing = _require_str(value, name)
    if facing not in VALID_FACINGS:
        raise ValueError(f"Invalid facing for {name}: {facing!r}")
    return facing


@dataclass
class NPCState:
    """Psychological and corruption state for a single NPC.

    Corruption is distinct from death — NPCs cannot die under DreamFall rules.
    """

    trust: int = 50
    fear: int = 0
    suspicion: int = 0
    stability: int = 100
    corrupted: bool = False
    times_restored: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "trust": self.trust,
            "fear": self.fear,
            "suspicion": self.suspicion,
            "stability": self.stability,
            "corrupted": self.corrupted,
            "times_restored": self.times_restored,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> NPCState:
        if not isinstance(data, Mapping):
            raise ValueError(f"NPC state must be a mapping, got {data!r}")
        return cls(
            trust=_clamp_stat(data.get("trust", 50)),
            fear=_clamp_stat(data.get("fear", 0)),
            suspicion=_clamp_stat(data.get("suspicion", 0)),
            stability=_clamp_stat(data.get("stability", 100)),
            corrupted=_require_bool(data.get("corrupted", False), "corrupted"),
            times_restored=_require_int(data.get("times_restored", 0), "times_restored", minimum=0),
        )


@dataclass
class Checkpoint:
    """Saved respawn location preserving consequences of death and corruption."""

    scene: str
    position: tuple[int, int]
    facing: str = "down"
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "scene": self.scene,
            "position": [self.position[0], self.position[1]],
            "facing": self.facing,
            "label": self.label,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Checkpoint:
        if not isinstance(data, Mapping):
            raise ValueError(f"Checkpoint must be a mapping, got {data!r}")
        return cls(
            scene=_require_str(data.get("scene"), "checkpoint.scene"),
            position=_require_position(data.get("position"), "checkpoint.position"),
            facing=_require_facing(data.get("facing", "down"), "checkpoint.facing"),
            label=_require_str(data.get("label", ""), "checkpoint.label"),
        )


@dataclass
class GameState:
    """Single source of truth for persistent Episode 1 gameplay state."""

    version: int = SAVE_VERSION
    current_scene: str = "bedroom"
    player_position: tuple[int, int] = DEFAULT_BEDROOM_SPAWN
    player_facing: str = "down"
    episode: int = 1
    in_dream: bool = False
    death_count: int = 0
    flags: dict[str, bool] = field(default_factory=dict)
    inventory: dict[str, int] = field(default_factory=dict)
    npcs: dict[str, NPCState] = field(default_factory=dict)
    checkpoint: Checkpoint | None = None

    def set_flag(self, key: str, value: bool = True) -> None:
        self.flags[_require_str(key, "flag key")] = _require_bool(value, "flag value")

    def has_flag(self, key: str) -> bool:
        return bool(self.flags.get(key, False))

    def add_item(self, item_id: str, count: int = 1) -> None:
        item_key = _require_str(item_id, "item_id")
        amount = _require_int(count, "count", minimum=1)
        self.inventory[item_key] = self.inventory.get(item_key, 0) + amount

    def item_count(self, item_id: str) -> int:
        return self.inventory.get(item_id, 0)

    def consume_item(self, item_id: str, count: int = 1) -> bool:
        amount = _require_int(count, "count", minimum=1)
        current = self.inventory.get(item_id, 0)
        if current < amount:
            return False
        remaining = current - amount
        if remaining:
            self.inventory[item_id] = remaining
        else:
            del self.inventory[item_id]
        return True

    def get_npc(self, npc_id: str) -> NPCState:
        npc_key = _require_str(npc_id, "npc_id")
        if npc_key not in self.npcs:
            self.npcs[npc_key] = NPCState()
        return self.npcs[npc_key]

    def adjust_npc(
        self,
        npc_id: str,
        *,
        trust: int = 0,
        fear: int = 0,
        suspicion: int = 0,
        stability: int = 0,
    ) -> NPCState:
        npc = self.get_npc(npc_id)
        npc.trust = _clamp_stat(npc.trust + trust)
        npc.fear = _clamp_stat(npc.fear + fear)
        npc.suspicion = _clamp_stat(npc.suspicion + suspicion)
        npc.stability = _clamp_stat(npc.stability + stability)
        return npc

    def corrupt_npc(self, npc_id: str) -> NPCState:
        """Apply instant dream-revelation corruption to an NPC."""
        npc = self.get_npc(npc_id)
        npc.corrupted = True
        npc.stability = 0
        npc.fear = _clamp_stat(max(npc.fear, 80))
        npc.suspicion = _clamp_stat(max(npc.suspicion, 75))
        npc.trust = _clamp_stat(npc.trust - 30)
        return npc

    def restore_npc(
        self,
        npc_id: str,
        recovery_item_id: str,
        *,
        trust_penalty: int = 10,
        fear_penalty: int = 15,
    ) -> bool:
        """Restore a corrupted NPC using a rare recovery item with lasting tension."""
        npc = self.get_npc(npc_id)
        if not npc.corrupted:
            return False
        if not self.consume_item(recovery_item_id, 1):
            return False
        npc.corrupted = False
        npc.times_restored += 1
        npc.stability = 45
        npc.trust = _clamp_stat(npc.trust - max(0, trust_penalty))
        npc.fear = _clamp_stat(max(npc.fear, fear_penalty + 25))
        npc.suspicion = _clamp_stat(max(npc.suspicion, 40))
        return True

    def record_protagonist_death(
        self,
        *,
        trust_loss: int = 10,
        stability_loss: int = 5,
    ) -> None:
        """Handle protagonist death: wake up from dream with lower NPC trust."""
        self.death_count += 1
        self.in_dream = False
        for npc in self.npcs.values():
            npc.trust = _clamp_stat(npc.trust - max(0, trust_loss))
            if not npc.corrupted:
                npc.stability = _clamp_stat(npc.stability - max(0, stability_loss))

    def set_checkpoint(
        self,
        scene: str,
        position: tuple[int, int],
        facing: str = "down",
        label: str = "",
    ) -> Checkpoint:
        self.checkpoint = Checkpoint(
            scene=_require_str(scene, "checkpoint.scene"),
            position=_require_position(position, "checkpoint.position"),
            facing=_require_facing(facing, "checkpoint.facing"),
            label=_require_str(label, "checkpoint.label"),
        )
        return self.checkpoint

    def restore_checkpoint(self) -> bool:
        """Return to saved checkpoint while keeping death, trust, and corruption effects."""
        if self.checkpoint is None:
            return False
        self.current_scene = self.checkpoint.scene
        self.player_position = self.checkpoint.position
        self.player_facing = self.checkpoint.facing
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "current_scene": self.current_scene,
            "player_position": [self.player_position[0], self.player_position[1]],
            "player_facing": self.player_facing,
            "episode": self.episode,
            "in_dream": self.in_dream,
            "death_count": self.death_count,
            "flags": dict(self.flags),
            "inventory": dict(self.inventory),
            "npcs": {npc_id: npc.to_dict() for npc_id, npc in self.npcs.items()},
            "checkpoint": self.checkpoint.to_dict() if self.checkpoint is not None else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> GameState:
        if not isinstance(data, Mapping):
            raise ValueError(f"GameState payload must be a mapping, got {data!r}")
        version = _require_int(data.get("version"), "version", minimum=1)
        if version != SAVE_VERSION:
            raise ValueError(f"Unsupported save version: {version} (expected {SAVE_VERSION})")

        raw_flags = data.get("flags", {})
        if not isinstance(raw_flags, Mapping):
            raise ValueError(f"flags must be a mapping, got {raw_flags!r}")
        flags = {_require_str(k, "flag key"): _require_bool(v, f"flags.{k}") for k, v in raw_flags.items()}

        raw_inventory = data.get("inventory", {})
        if not isinstance(raw_inventory, Mapping):
            raise ValueError(f"inventory must be a mapping, got {raw_inventory!r}")
        inventory = {
            _require_str(k, "item key"): _require_int(v, f"inventory.{k}", minimum=1)
            for k, v in raw_inventory.items()
        }

        raw_npcs = data.get("npcs", {})
        if not isinstance(raw_npcs, Mapping):
            raise ValueError(f"npcs must be a mapping, got {raw_npcs!r}")
        npcs = {
            _require_str(npc_id, "npc key"): NPCState.from_dict(npc_data)
            for npc_id, npc_data in raw_npcs.items()
        }

        raw_checkpoint = data.get("checkpoint")
        checkpoint = Checkpoint.from_dict(raw_checkpoint) if raw_checkpoint is not None else None

        return cls(
            version=version,
            current_scene=_require_str(data.get("current_scene", "bedroom"), "current_scene"),
            player_position=_require_position(
                data.get("player_position", list(DEFAULT_BEDROOM_SPAWN)), "player_position"
            ),
            player_facing=_require_facing(data.get("player_facing", "down"), "player_facing"),
            episode=_require_int(data.get("episode", 1), "episode", minimum=1),
            in_dream=_require_bool(data.get("in_dream", False), "in_dream"),
            death_count=_require_int(data.get("death_count", 0), "death_count", minimum=0),
            flags=flags,
            inventory=inventory,
            npcs=npcs,
            checkpoint=checkpoint,
        )
