import pygame

from systems.scene import Scene
from entities.player import Player
from systems.tilemap import TileMap
from systems.camera import Camera
from settings import WIDTH, HEIGHT


class Bedroom(Scene):

    def start(self):

        print("Entered Bedroom Scene")

        self.map = TileMap(
            [
                [1,1,1,1,1,1,1,1,1,1],
                [1,0,0,0,0,0,0,0,0,1],
                [1,0,2,0,0,0,0,0,0,1],
                [1,0,0,0,0,0,0,0,0,1],
                [1,0,0,0,0,0,0,0,0,1],
                [1,1,1,1,1,1,1,1,1,1]
            ]
        )

        self.player = Player()
        self.camera = Camera(
            WIDTH,
            HEIGHT
        )




    def update(self):

        self.player.movement()
        self.player.interact()
        self.camera.update(
            self.player
            )


    def draw(self, screen):
       self.map.draw(
           screen,
           self.camera
           )
       player_position = self.camera.apply(
           self.player.rect
           )
       pygame.draw.rect(
           screen,
           (220,220,255),
           player_position
           )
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