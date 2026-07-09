import pygame

from settings import *
from systems.scene_manager import SceneManager
from maps.bedroom import Bedroom


pygame.init()


screen = pygame.display.set_mode(
    (WIDTH, HEIGHT)
)

pygame.display.set_caption(TITLE)


clock = pygame.time.Clock()


scene_manager = SceneManager()


bedroom = Bedroom()


scene_manager.change_scene(
    bedroom
)


running = True


while running:

    clock.tick(FPS)


    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False



    scene_manager.update()


    scene_manager.draw(screen)


    pygame.display.update()



pygame.quit()