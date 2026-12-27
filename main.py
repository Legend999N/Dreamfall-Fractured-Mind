import pygame

from settings import FPS, HEIGHT, TITLE, WIDTH
from maps.bedroom import Bedroom
from systems.scene_manager import SceneManager


pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(TITLE)
clock = pygame.time.Clock()

scene_manager = SceneManager()
scene_manager.change_scene(Bedroom())

running = True
while running:
    clock.tick(FPS)
    events = pygame.event.get()
    for event in events:
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if not scene_manager.handle_escape():
                running = False

    scene_manager.update(events)
    scene_manager.draw(screen)
    pygame.display.flip()

pygame.quit()
