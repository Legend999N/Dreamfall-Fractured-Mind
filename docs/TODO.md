# DreamFall — Development Checklist

## ENGINE

- [x] Player (64×80 4×4 sprite sheet, float-accumulated 2.6 px/frame movement)
- [x] Camera (fixed centered 8 px crop for active `1280×736` bedroom)
- [x] Tile Rendering (`TiledTileMap` + retained Python fallback)
- [x] Collision (room walls + 16 non-overlapping aligned furniture solids in active V5)
- [x] Animated Sprites (teenage boy MC, `protagonist_walk_candidate.png`)
- [x] Scene escape handling (`ESC` closes active popup before quitting)
- [ ] Dialogue (`systems/dialogue.py` stub)
- [ ] Game State & Save Manager (`systems/game_state.py`, `systems/save_manager.py` stubs)
- [ ] NPC & Trust System

## GAMEPLAY

- [~] Bedroom (Milestone 1 — V5 Concept A **Warm Zoned Loft** promoted to active runtime; automated tests & scripted Windows QA passed; final human playtest & approved commit pending)
- [ ] Apartment
- [ ] Dream Town

## ART

- [x] Player Idle & Walk (upgraded 2× GBA pixel art, 64×80 frames)
- [x] Bed & Bedroom furniture props (upgraded 2× GBA pixel art)
- [x] Floorboards, wallpaper, wall trim, zone rugs, sunlight shafts, AO & entrance carpet (V5 2× GBA pixel art)
- [x] Picture frame artwork (child boy MC beside taller girl with naturally smudged/dusted face; `224×224` popup beside bed)
- [x] Smaller slippers (`32×20` canvas / `24×16` opaque beside bed)
- [ ] Door (sprite kept in `assets/bedroom/sprites/door.png` for later use; not placed in active V5 bedroom)
