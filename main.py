import pygame

from settings import *
from entities.player import Player


pygame.init()


screen = pygame.display.set_mode(
    (WIDTH, HEIGHT)
)

pygame.display.set_caption(TITLE)


clock = pygame.time.Clock()


player = Player()


running = True


while running:

    clock.tick(FPS)


    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False



    player.movement()
    player.interact()


    # Background
    screen.fill((10,10,20))


    player.draw(screen)


    pygame.display.update()



pygame.quit()