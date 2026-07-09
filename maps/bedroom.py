import pygame

from systems.scene import Scene
from entities.player import Player


class Bedroom(Scene):

    def start(self):

        print("Entered Bedroom Scene")

        self.player = Player()


    def update(self):

        self.player.movement()
        self.player.interact()


    def draw(self, screen):

        screen.fill((80, 70, 90))


        # Draw room title

        font = pygame.font.Font(None, 50)

        text = font.render(
            "Reality - Bedroom",
            True,
            (255,255,255)
        )

        screen.blit(
            text,
            (400,100)
        )


        # Draw player

        self.player.draw(screen)