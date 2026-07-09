import pygame
from settings import TILE_SIZE


class TileMap:

    def __init__(self, map_data):

        self.map_data = map_data

    def is_walkable(self, x, y):

        col = int(x // TILE_SIZE)
        row = int(y // TILE_SIZE)

        if row < 0 or row >= len(self.map_data):
            return False

        if col < 0 or col >= len(self.map_data[0]):
            return False

        tile = self.map_data[row][col]

        return tile != 1


    def draw(self, screen,camera):

        for row_index, row in enumerate(self.map_data):

            for col_index, tile in enumerate(row):

                x = col_index * TILE_SIZE
                y = row_index * TILE_SIZE


                if tile == 0:
                    color = (50,50,60)

                elif tile == 1:
                    color = (20,20,25)

                elif tile == 2:
                    color = (90,70,50)


                pygame.draw.rect(
                    screen,
                    color,
                (
                    x - camera.offset.x,
                    y - camera.offset.y,
                    TILE_SIZE,
                    TILE_SIZE
                )
)