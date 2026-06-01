from direct.showbase.ShowBase import ShowBase
from panda3d.core import loadPrcFile

loadPrcFile('settings.prc')

class Game(ShowBase):
    def __init_(self):
        ShowBase.__init__(self)
        self.model = self.loader.loadModel('models/environment')
        self.model.reparentTo(self.render)
game = Game()
game.run()