# DreamFall — Development Checklist

## ENGINE

- [x] Player (64×80 4×4 sprite sheet, float-accumulated 2.6 px/frame movement)
- [x] Camera (fixed centered 8 px crop for active `1280×736` bedroom)
- [x] Tile Rendering (`TiledTileMap` + retained Python fallback)
- [x] Collision (compact framed room bounds + 16 non-overlapping aligned furniture solids in active V6, including fixed `floor_lamp_collision`)
- [x] Animated Sprites (distinct Style 2 teenage boy MC with ahoge & rust-amber scarf, `protagonist_style2.png`)
- [x] Scene escape handling (`ESC` closes active popup or wakes from bed before quitting)
- [ ] Dialogue (`systems/dialogue.py` stub — Phase 2)
- [x] Game State & Save Manager (`systems/game_state.py`, `systems/save_manager.py`, 7 unit tests passing — Phase 1, uncommitted)
- [ ] NPC & Trust System

## GAMEPLAY

- [~] Bedroom (Milestone 1 — Style 2 **V6** promoted to active runtime with live mirror reflection & bed sleep/wake; automated tests & scripted Windows QA passed; final human playtest & approved commit pending)
- [ ] Apartment
- [ ] Dream Town

## ART

- [x] Player Idle & Walk (Style 2 distinct teenage boy MC, `64×80` frames, `26` colors, binary alpha)
- [x] Bed & Bedroom furniture props (Style 2 slate-blue bed + blanket overlay + sleeping head, tall bookshelf, closed-back study chair, sculpted 3/4 wingback armchair, matching antique floor books)
- [x] Compact framed room backdrop (`960×416` interior, seamless vertical walnut floorboards, doorway threshold, `4×4` window sunlight + mullion shadows, framed outer HUD)
- [x] Picture frame artwork (byte-exact child boy MC beside taller girl with naturally smudged/dusted face; `224×224` popup beside bed)
- [x] Style 2 wool slippers (`32×20`, warm espresso selout, binary alpha, beside bed)
- [ ] Door (sprite kept in `assets/bedroom/sprites/door.png` for later use; doorway threshold built into V6 backdrop)
