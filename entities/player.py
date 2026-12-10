from pathlib import Path

import pygame

from settings import PLAYER_SPEED


class Player:
    FRAME_WIDTH = 64
    FRAME_HEIGHT = 80

    def __init__(self, position=(0, 0)):
        self.speed = PLAYER_SPEED
        self.direction = "down"
        # This rectangle is the grounded foot area; the sprite extends upward
        # from it so movement remains precise while the character reads larger.
        self.rect = pygame.Rect(position[0], position[1], 30, 20)
        sprite_path = (
            Path(__file__).resolve().parents[1]
            / "assets" / "bedroom" / "iso" / "protagonist_walk.png"
        )
        self.sprite = pygame.image.load(str(sprite_path)).convert_alpha()
        self.frame = 0
        self.animation_clock = 0
        self.moving = False
        self.shadow = pygame.Surface((42, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (31, 23, 19, 104), self.shadow.get_rect())

    def movement(self, tilemap):
        keys = pygame.key.get_pressed()
        dx = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])
        self.moving = bool(dx or dy)
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071
        if dx:
            self.direction = "right" if dx > 0 else "left"
        elif dy:
            self.direction = "down" if dy > 0 else "up"

        candidate = self.rect.copy()
        candidate.x += round(dx * self.speed)
        if tilemap.is_walkable(candidate):
            self.rect.x = candidate.x
        candidate = self.rect.copy()
        candidate.y += round(dy * self.speed)
        if tilemap.is_walkable(candidate):
            self.rect.y = candidate.y

        if self.moving:
            self.animation_clock += 1
            if self.animation_clock >= 8:
                self.frame = (self.frame + 1) % 4
                self.animation_clock = 0
        else:
            self.frame = 0
            self.animation_clock = 0

    def draw(self, screen, camera):
        row = {"down": 0, "left": 1, "right": 2, "up": 3}[self.direction]
        source = pygame.Rect(
            self.frame * self.FRAME_WIDTH,
            row * self.FRAME_HEIGHT,
            self.FRAME_WIDTH,
            self.FRAME_HEIGHT,
        )
        frame = self.sprite.subsurface(source)
        screen.blit(
            self.shadow,
            (self.rect.centerx - 21 - int(camera.offset.x), self.rect.bottom - 8 - int(camera.offset.y)),
        )
        screen.blit(
            frame,
            (
                self.rect.centerx - self.FRAME_WIDTH // 2 - int(camera.offset.x),
                self.rect.bottom - self.FRAME_HEIGHT + 1 - int(camera.offset.y),
            ),
        )
