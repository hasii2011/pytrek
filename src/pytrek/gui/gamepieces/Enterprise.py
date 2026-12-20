
from logging import Logger
from logging import getLogger

from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.gui.gamepieces.GamePiece import GamePiece
from pytrek.gui.gamepieces.SmoothMotion import SmoothMotion
from pytrek.gui.gamepieces.SmoothMotion import RadianInfo


class Enterprise(
    GamePiece,
    SmoothMotion
):

    FILENAME:       str   = 'EnterpriseD.png'
    ROTATION_ANGLE: int   = 270   # Orientation of sprite;  Zero is point straight right
    SPRITE_SCALE:   float = 0.0625

    def __init__(self):

        self.logger: Logger = getLogger(__name__)

        GamePiece.__init__(self, filename=Enterprise.FILENAME, scale=Enterprise.SPRITE_SCALE)
        SmoothMotion.__init__(self)

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):

        if self.inMotion is True:

            radianInfo: RadianInfo = self.computeArcadeMotion(currentPoint=ArcadePoint(x=self.center_x, y=self.center_y),
                                                              destinationPoint=self.destinationPoint,
                                                              spriteRotationAngle=self.angle,
                                                              rotationalSpeed=self.rotationSpeed)

            self.doMotion(gamePiece=self, destinationPoint=self.destinationPoint,
                          angleDiffRadians=radianInfo.angleDiffRadians, actualAngleRadians=radianInfo.actualAngleRadians)

    def __str__(self) -> str:

        depiction: str = (
            f'Enterprise('
            f'Sector coordinates={self.gameCoordinates}'
            f')'
        )
        return depiction

    def __repr__(self) -> str:
        return self.__str__()
