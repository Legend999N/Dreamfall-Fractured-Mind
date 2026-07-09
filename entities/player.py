import pygame
from settings import *


class Player:

    def __init__(self):
        self.x = 100
        self.y = 100

        self.size = PLAYER_SIZE
        self.speed = PLAYER_SPEED

        self.direction = "down"

        self.rect = pygame.Rect(
            self.x,
            self.y,
            self.size,
            self.size
        )


    def movement(self,tilemap):

        keys = pygame.key.get_pressed()

        dx = 0
        dy = 0


        if keys[pygame.K_w]:
            dy = -self.speed
            self.direction = "up"

        elif keys[pygame.K_s]:
            dy = self.speed
            self.direction = "down"

        elif keys[pygame.K_a]:
            dx = -self.speed
            self.direction = "left"

        elif keys[pygame.K_d]:
            dx = self.speed
            self.direction = "right"


        new_rect = self.rect.copy()

        new_rect.x += dx

        if tilemap.is_walkable(new_rect.centerx, new_rect.centery):
            self.rect.x = new_rect.x

        new_rect = self.rect.copy()

        new_rect.y += dy

        if tilemap.is_walkable(new_rect.centerx, new_rect.centery):
            self.rect.y = new_rect.y

        # Keep player within screen bounds
        if self.rect.left < 0:
            self.rect.left = 0
        
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH
        
        if self.rect.top < 0:
            self.rect.top = 0
        
        if self.rect.bottom > HEIGHT:
            self.rect.bottom = HEIGHT
    def interact(self):

        keys = pygame.key.get_pressed()

        if keys[pygame.K_e]:
            print("Interactiion triggered!")


    def draw(self, screen):

        pygame.draw.rect(
            screen,
            (220,220,255),
            self.rect
        )