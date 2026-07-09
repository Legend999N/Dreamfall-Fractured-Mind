import pygame
from systems.scene import Scene


class Bedroom(Scene):

    def start(self):
        print("Entered Bedroom Scene")


    def update(self):
        pass


    def draw(self, screen):

        screen.fill((80, 70, 90))

        font = pygame.font.Font(None, 50)

        text = font.render(
            "Reality - Bedroom",
            True,
            (255,255,255)
        )

        screen.blit(
            text,
            (400,300)
        )
        