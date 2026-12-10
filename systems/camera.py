import pygame


class Camera:

    def __init__(self, width, height):

        self.offset = pygame.Vector2(0,0)

        self.width = width
        self.height = height


    def update(self, target, world_width=None, world_height=None):

        offset_x = max(0, target.rect.centerx - self.width // 2)
        offset_y = max(0, target.rect.centery - self.height // 2)
        if world_width is not None:
            offset_x = min(offset_x, max(0, world_width - self.width))
        if world_height is not None:
            offset_y = min(offset_y, max(0, world_height - self.height))
        self.offset.x = offset_x
        self.offset.y = offset_y


    def apply(self, entity_rect):

        return entity_rect.move(
            -self.offset.x,
            -self.offset.y
        )
