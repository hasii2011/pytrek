
from logging import Logger
from logging import getLogger

from collections import namedtuple

from arcade.types import PointList
from arcade import Sprite
from arcade import SpriteList

from shapely.geometry import LineString
from shapely.geometry import Polygon

from pytrek.GameState import GameState
from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.engine.Computer import Computer
from pytrek.gui.gamepieces.GamePiece import GamePiece

LineOfSightResponse = namedtuple('LineOfSightResponse', 'answer, obstacle')


class BaseMediator:
    """
    Has common stuff to handle pointing and shooting pre-checks

    This class serves as the base class for mediators that handle
        * combat
        * targeting,
        * weapon fire
    It manages:
    - Calculation and orientation adjustments for aiming at targets.
    - Custom line-of-sight validation utilizing Shapely geometry to identify specific
      intersecting obstacle sprites.
    """
    def __init__(self):
        self._baseMediatorLogger: Logger    = getLogger(__name__)
        self._computer:           Computer  = Computer()
        self._gameState:          GameState = GameState()

    def _pointAtTarget(self, shooter: Sprite, target: GamePiece, rotationAngle: int = 125):

        currentPoint:     ArcadePoint = ArcadePoint(x=shooter.center_x, y=shooter.center_y)
        destinationPoint: ArcadePoint = ArcadePoint(x=target.center_x,  y=target.center_y)

        normalAngle: float = self._computer.computeAngleToTarget(shooter=currentPoint, deadMeat=destinationPoint)
        # Arcade 3.x Sprite.angle rotates clockwise while computeAngleToTarget (atan2) returns counter-clockwise degrees
        shooter.angle = (-(normalAngle + rotationAngle)) % 360.0

        self._baseMediatorLogger.info(f'{normalAngle=} -  {shooter.angle=}')

    def _hasLineOfSight(self, startingPoint: ArcadePoint, endPoint: ArcadePoint, obstacles: SpriteList) -> LineOfSightResponse:
        """
        This is my replacement for Arcade's has_line_of_sight();  The function is only returning a boolean and not the sprite
        or sprite's that are obstacles

        Args:
            startingPoint:
            endPoint:
            obstacles:

        Returns:  A LineOfSightResponse named tuple
        """
        lineOfSight: LineString = LineString([(startingPoint.x, startingPoint.y), (endPoint.x, endPoint.y)])

        for obstacle in obstacles:

            pointList: PointList = obstacle.hit_box.get_adjusted_points()
            polygon:   Polygon   = Polygon(pointList)

            obstacleInLineOfSight: bool = polygon.crosses(lineOfSight)
            if obstacleInLineOfSight:
                return LineOfSightResponse(answer=False, obstacle=obstacle)

        return LineOfSightResponse(answer=True, obstacle=None)
