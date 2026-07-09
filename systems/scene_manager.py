class SceneManager:

    def __init__(self):
        self.current_scene = None


    def change_scene(self, scene):
        self.current_scene = scene
        self.current_scene.start()


    def update(self):
        if self.current_scene:
            self.current_scene.update()


    def draw(self, screen):
        screen.fill((10,10,20))
        if self.current_scene:
            self.current_scene.draw(screen)