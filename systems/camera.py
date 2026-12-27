import pygame


class Camera:

    def __init__(self, width, height, fixed_offset=None):

        self.fixed_offset = pygame.Vector2(fixed_offset) if fixed_offset is not None else None
        self.offset = pygame.Vector2(self.fixed_offset or (0, 0))

        self.width = width
        self.height = height


    def update(self, target, world_width=None, world_height=None):

        if self.fixed_offset is not None:
            max_x = max(0, world_width - self.width) if world_width is not None else self.fixed_offset.x
            max_y = max(0, world_height - self.height) if world_height is not None else self.fixed_offset.y
            self.offset.x = min(max(0, self.fixed_offset.x), max_x)
            self.offset.y = min(max(0, self.fixed_offset.y), max_y)
            return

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
