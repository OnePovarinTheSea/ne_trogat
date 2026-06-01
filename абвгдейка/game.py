from direct.showbase.ShowBase import ShowBase
from panda3d.core import loadPrcFile

loadPrcFile('settings.prc')


class Game(ShowBase):

    def __init__(self):
        ShowBase.__init__(self)

        base_env = 'models/environment'

        my_models = [
            'models/environment', 'Blimp.egg', "BlimpTexture.tif",
            'Boeing707.egg', 'BoeingTexture.tif', 'Fighter.egg',
            'FighterTexture.tif', 'Sailboat.egg', 'SailTexture.tif']
        # загружаем модель
        self.env = self.loader.loadModel(base_env)
        self.model1 = self.loader.loadModel('models/' + my_models[1])
        self.model2 = self.loader.loadModel('models/' + my_models[3])
        self.model3 = self.loader.loadModel('models/' + my_models[5])
        self.model4 = self.loader.loadModel('models/' + my_models[7])

        # перемещение модели в рендер, смена родителя
        self.env.reparentTo(self.render)
        self.model1.reparentTo(self.render)
        self.model2.reparentTo(self.render)
        self.model3.reparentTo(self.render)
        self.model4.reparentTo(self.render)

        # смена угла обзора
        # попробуйте поменять размер модели
        self.env.setScale(0.2)
        self.model1.setScale(0.3)
        self.model2.setScale(0.3)
        self.model3.setScale(0.3)
        self.model4.setScale(0.3)
        # попробуйте переместить модель по всем осям
        self.model1.setPos(-100, 0, 50)
        self.model2.setPos(-50, 0, 50)
        self.model3.setPos(50, 0, 50)
        self.model4.setPos(100, 0, 50)

        base.camLens.setFov(45)


game = Game()
game.run()