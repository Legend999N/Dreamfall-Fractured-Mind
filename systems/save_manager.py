"""Atomic JSON save/load persistence for DreamFall."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from systems.game_state import GameState

DEFAULT_SAVES_DIR = Path(__file__).resolve().parents[1] / "saves"
_SLOT_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")


class SaveError(Exception):
    """Raised when a save file cannot be parsed or fails schema validation."""


class SaveManager:
    """Stores GameState snapshots safely as pretty UTF-8 JSON files."""

    def __init__(self, saves_dir: Path | str | None = None) -> None:
        self.saves_dir = Path(saves_dir) if saves_dir is not None else DEFAULT_SAVES_DIR

    def slot_path(self, slot: str = "slot1") -> Path:
        if not isinstance(slot, str) or not _SLOT_PATTERN.match(slot):
            raise ValueError(f"Invalid save slot name: {slot!r}")
        return self.saves_dir / f"{slot}.json"

    def exists(self, slot: str = "slot1") -> bool:
        return self.slot_path(slot).is_file()

    def list_slots(self) -> list[str]:
        if not self.saves_dir.is_dir():
            return []
        return sorted(
            path.stem
            for path in self.saves_dir.glob("*.json")
            if _SLOT_PATTERN.match(path.stem)
        )

    def save(self, state: GameState, slot: str = "slot1") -> Path:
        target = self.slot_path(slot)
        self.saves_dir.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(state.to_dict(), indent=2, ensure_ascii=False) + "\n"

        # Write to a temp file in the same directory then atomically replace
        # so an unexpected crash never leaves a half-written save file behind.
        fd, temp_name = tempfile.mkstemp(prefix=f".{slot}_", suffix=".tmp", dir=self.saves_dir)
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, target)
        except Exception:
            if temp_path.exists():
                temp_path.unlink(missing_ok=True)
            raise
        return target

    def load(self, slot: str = "slot1") -> GameState:
        target = self.slot_path(slot)
        if not target.is_file():
            raise FileNotFoundError(f"Save slot not found: {target}")
        try:
            raw_text = target.read_text(encoding="utf-8")
            parsed = json.loads(raw_text)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SaveError(f"Failed to read save file {target.name}: {exc}") from exc
        try:
            return GameState.from_dict(parsed)
        except ValueError as exc:
            raise SaveError(f"Invalid save data in {target.name}: {exc}") from exc

    def delete(self, slot: str = "slot1") -> bool:
        target = self.slot_path(slot)
        if not target.is_file():
            return False
        target.unlink()
        return True
