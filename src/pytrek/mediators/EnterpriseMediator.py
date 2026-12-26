
from typing import List
from typing import cast
from typing import Callable
from typing import Optional

from logging import Logger
from logging import getLogger

from arcade import SpriteList

from arcade import schedule
from arcade import unschedule

from pytrek.Constants import MAX_QUADRANT_X_COORDINATE
from pytrek.Constants import MAX_QUADRANT_Y_COORDINATE
from pytrek.Constants import MAX_SECTOR_X_COORDINATE
from pytrek.Constants import MAX_SECTOR_Y_COORDINATE
from pytrek.Constants import MIN_QUADRANT_X_COORDINATE
from pytrek.Constants import MIN_QUADRANT_Y_COORDINATE
from pytrek.Constants import MIN_SECTOR_X_COORDINATE
from pytrek.Constants import MIN_SECTOR_Y_COORDINATE

from pytrek.SoundMachine import SoundMachine
from pytrek.SoundMachine import SoundType

from pytrek.commandparser.InvalidCommandValueException import InvalidCommandValueException

from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.engine.DirectionData import DirectionData
from pytrek.engine.Intelligence import CriticalHitDamage
from pytrek.engine.ShipCondition import ShipCondition
from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType

from pytrek.gui.ConsoleMessageType import ConsoleMessageType

from pytrek.gui.UITypes import WarpTravelCallbackV2

from pytrek.gui.WarpEffectSection import WarpEffectSection

from pytrek.mediators.base.MissesMediator import MissesMediator
from pytrek.mediators.base.BaseMediator import LineOfSightResponse

from pytrek.gui.gamepieces.base.BaseGamePiece import BaseGamePiece
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.GamePiece import GamePiece

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Sector import Sector
from pytrek.model.SectorType import SectorType

ImpulseCompleteCallback = Callable[[Quadrant], None]
WARP_EFFECT_CHECK_INTERVAL: float = 0.1


class EnterpriseMediator(MissesMediator):
    """
    This is not a singleton.
    It requires the injection of 2 properties at appropriate times

    The Enterprise Mediator class coordinate movement, warp effects, and navigation for the USS Enterprise.

    This class orchestrates manual and autopilot navigation systems (warp and impulse drives)
    for the player's starship.

    It manages
        * Coordinate validation
        * Collision avoidance/line-of-sight checks against stellar obstacles (planets, stars, star-bases, and enemy ships)
        * Triggers ship state transitions (Red/Green conditions)
        * Updates quadrant sectors
        * Schedules/unschedules callback events for the visual warp effect overlays
        * Plays navigation sound effects.

    Note:
        This class is not a singleton and requires `warpTravelCallback`, `impulseCompleteCallback`,
        and `warpEffectSection` to be injected externally at initialization via explicit `set...`
        methods rather than write-only properties. Explicit setter methods express one-way wiring
        clearly, avoid surprising AttributeError reads, and stay clean across IDEs and type checkers.

    """

    def __init__(self):
        """
        """
        super().__init__()

        self._warpTravelCallback:      WarpTravelCallbackV2              = cast(WarpTravelCallbackV2, None)   # noqa
        self._impulseCompleteCallback: Optional[ImpulseCompleteCallback] = None
        self._warpEffectSection:       WarpEffectSection                 = cast(WarpEffectSection,    None)   # noqa

        self.logger:                  Logger        = getLogger(__name__)
        self._soundMachine:           SoundMachine  = SoundMachine()
        self._deviceManager:          DeviceManager = DeviceManager()
        self._warpSpeed:              float         = 0.0

        self._destinationQuadrantsCoordinates: Coordinates  = cast(Coordinates, None)   # noqa
        self._destinationSectorCoordinates:    Coordinates  = cast(Coordinates, None)   # noqa
        """
        Use to store the warp coordinates use after the warp effect is complete
        """

    def setWarpEffectSection(self, newValue: WarpEffectSection):
        self._warpEffectSection = newValue

    def setWarpTravelCallback(self, newValue: WarpTravelCallbackV2):
        self._warpTravelCallback = newValue

    def setImpulseCompleteCallback(self, newValue: ImpulseCompleteCallback):
        self._impulseCompleteCallback = newValue

    def update(self, quadrant: Quadrant):

        enterprise: Enterprise = quadrant.enterprise

        arcadePoint: ArcadePoint = GamePiece.gamePositionToScreenPosition(quadrant.enterpriseCoordinates)
        arcadeX:     float       = arcadePoint.x
        arcadeY:     float       = arcadePoint.y
        if enterprise.inMotion:

            self.logger.debug(f'Enterprise arcade position: ({arcadeX},{arcadeY})')
            enterprise.destinationPoint = ArcadePoint(x=arcadeX, y=arcadeY)
            enterprise.update()
            if enterprise.inMotion is False and self._impulseCompleteCallback is not None:
                self._impulseCompleteCallback(quadrant)
        else:
            enterprise.center_x = arcadeX
            enterprise.center_y = arcadeY

    def doDeveloperImpulseMove(self, quadrant: Quadrant, arcadePoint: ArcadePoint):
        """
        TODO:   Make a debug option
        Keep this around for developer use;  So I can click on the board to move
        the Enterprise
        Args:
            quadrant:
            arcadePoint:
        """

        targetCoordinates:     Coordinates = self._computer.computeSectorCoordinates(x=arcadePoint.x, y=arcadePoint.y)
        enterpriseCoordinates: Coordinates = self._gameState.currentSectorCoordinates

        if targetCoordinates == enterpriseCoordinates:
            self._messageConsole.displayMessage("WTF.  You are already here!")
            self._soundMachine.playSound(SoundType.UnableToComply)
        else:
            startingPoint: ArcadePoint = GamePiece.gamePositionToScreenPosition(enterpriseCoordinates)
            endPoint:      ArcadePoint = arcadePoint

            results: LineOfSightResponse = self._doWeHaveLineOfSight(quadrant=quadrant, startingPoint=startingPoint, endPoint=endPoint)
            if results.answer is True:
                self.doInQuadrantWarpMove(quadrant=quadrant, enterpriseCoordinates=enterpriseCoordinates, targetCoordinates=targetCoordinates)
            else:
                self._doBlockedInQuadrantMove(quadrant=quadrant, enterpriseCoordinates=enterpriseCoordinates, results=results)

        # StarTrekScreen.quitIfTimeExpired()
        # self._dockIfAdjacentToStarBase()

    def manualMove(self, quadrant: Quadrant, deltaX: float, deltaY: float, inSectorMove: bool):

        if inSectorMove:
            self._doManualImpulseMove(deltaX, deltaY, quadrant)
        else:
            self._doManualWarpMove(int(deltaX), int(deltaY))

    def automaticMove(self, quadrantCoordinates: Coordinates, sectorCoordinates: Coordinates):
        """

        Args:
            quadrantCoordinates:    The quadrant coordinates where we are going
            sectorCoordinates:      The sector within the quadrant

        """
        self._destinationQuadrantsCoordinates = quadrantCoordinates
        self._destinationSectorCoordinates    = sectorCoordinates
        self._warpEffectSection.setup()
        self._warpEffectSection.enabled = True

        schedule(function_pointer=self._checkEffectComplete, interval=WARP_EFFECT_CHECK_INTERVAL)
        # schedule(function_pointer=self._checkEffectComplete, interval=1.0)

    def doImpulseMove(self, quadrant: Quadrant, enterpriseCoordinates: Coordinates, targetCoordinates: Coordinates):
        """
        Handle impulse move if we are not blocked by any obstacles.

        Args:
            quadrant:               The current quadrant
            enterpriseCoordinates:  Then enterprise sector coordinates
            targetCoordinates:      Where the player indicated we were moving
        """
        if self._deviceManager.isDamaged(DeviceType.ImpulseEngines) is True:
            self._messageConsole.displayMessage('Impulse engines are damaged.', messageType=ConsoleMessageType.Warning)
            self._soundMachine.playSound(SoundType.UnableToComply)
            return

        self._prepareInQuadrantMove(quadrant=quadrant, enterpriseCoordinates=enterpriseCoordinates, targetCoordinates=targetCoordinates)
        self._gameEngine.impulse(newCoordinates=targetCoordinates, quadrant=quadrant, enterprise=quadrant.enterprise)
        self._finishInQuadrantMove(quadrant=quadrant)

    def doInQuadrantWarpMove(self, quadrant: Quadrant, enterpriseCoordinates: Coordinates, targetCoordinates: Coordinates):
        """
        Handle an intra-quadrant warp move when not blocked by obstacles.

        Args:
            quadrant:               The current quadrant
            enterpriseCoordinates:  The enterprise sector coordinates
            targetCoordinates:      Where the player indicated we were moving
        """
        self._prepareInQuadrantMove(quadrant=quadrant, enterpriseCoordinates=enterpriseCoordinates, targetCoordinates=targetCoordinates)
        self._gameEngine.inQuadrantWarp(newCoordinates=targetCoordinates, quadrant=quadrant, enterprise=quadrant.enterprise)
        self._finishInQuadrantMove(quadrant=quadrant)

    def _prepareInQuadrantMove(self, quadrant: Quadrant, enterpriseCoordinates: Coordinates, targetCoordinates: Coordinates):
        self.__updateQuadrant(quadrant=quadrant, currentCoordinates=enterpriseCoordinates, targetCoordinates=targetCoordinates)
        quadrant.enterprise.destinationPoint = GamePiece.gamePositionToScreenPosition(gameCoordinates=targetCoordinates)
        quadrant.enterpriseCoordinates = targetCoordinates
        quadrant.enterprise.inMotion   = True

    def _finishInQuadrantMove(self, quadrant: Quadrant):
        self._soundMachine.playSound(SoundType.Impulse)
        if quadrant.klingonCount > 0 or quadrant.commanderCount > 0 or quadrant.superCommanderCount > 0:
            self._gameState.shipCondition = ShipCondition.Red
        else:
            self._gameState.shipCondition = ShipCondition.Green

    def _doManualImpulseMove(self, deltaX, deltaY, quadrant):

        enterpriseSectorCoordinates: Coordinates = self._gameState.currentSectorCoordinates
        targetSector: Coordinates = Coordinates()
        targetSector.x = enterpriseSectorCoordinates.x + int(deltaX * 10)
        targetSector.y = enterpriseSectorCoordinates.y + int(deltaY * 10)
        self._validateCoordinates(coordinate=targetSector,
                                  minX=MIN_SECTOR_X_COORDINATE,
                                  maxX=MAX_SECTOR_X_COORDINATE,
                                  minY=MIN_SECTOR_Y_COORDINATE,
                                  maxY=MAX_SECTOR_Y_COORDINATE)
        if targetSector == enterpriseSectorCoordinates:
            self._messageConsole.displayMessage("WTF.  You are already here!")
            self._soundMachine.playSound(SoundType.UnableToComply)
        else:
            arcadePoint: ArcadePoint = GamePiece.gamePositionToScreenPosition(gameCoordinates=targetSector)
            startingPoint: ArcadePoint = GamePiece.gamePositionToScreenPosition(enterpriseSectorCoordinates)
            endPoint: ArcadePoint = arcadePoint

            results: LineOfSightResponse = self._doWeHaveLineOfSight(quadrant=quadrant, startingPoint=startingPoint, endPoint=endPoint)
            if results.answer is True:
                self.doImpulseMove(quadrant=quadrant, enterpriseCoordinates=enterpriseSectorCoordinates, targetCoordinates=targetSector)
            else:
                self._doBlockedInQuadrantMove(quadrant=quadrant, enterpriseCoordinates=enterpriseSectorCoordinates, results=results)

    def _doManualWarpMove(self, deltaX: int, deltaY: int):

        enterpriseQuadrantCoordinates: Coordinates = self._gameState.currentQuadrantCoordinates
        targetQuadrantCoordinates:   Coordinates = Coordinates()
        targetQuadrantCoordinates.x = enterpriseQuadrantCoordinates.x + deltaX
        targetQuadrantCoordinates.y = enterpriseQuadrantCoordinates.y + deltaY

        self._validateCoordinates(coordinate=targetQuadrantCoordinates,
                                  minX=MIN_QUADRANT_X_COORDINATE,
                                  maxX=MAX_QUADRANT_X_COORDINATE,
                                  minY=MIN_QUADRANT_Y_COORDINATE,
                                  maxY=MAX_QUADRANT_Y_COORDINATE)

        self._destinationQuadrantsCoordinates = targetQuadrantCoordinates
        self._warpEffectSection.setup()
        self._warpEffectSection.enabled = True

        schedule(function_pointer=self._checkEffectComplete, interval=WARP_EFFECT_CHECK_INTERVAL)

    def _doBlockedInQuadrantMove(self, quadrant: Quadrant, enterpriseCoordinates: Coordinates, results: LineOfSightResponse):
        """
        Handle an impulse move where the Enterprise was blocked by an obstacle

        Args:
            quadrant:               The current quadrant
            enterpriseCoordinates:  Then enterprise sector coordinates
            results:                The results from the line of sight query
        """
        self._messageConsole.displayMessage(f'Destination is blocked by: {results.obstacle.id}')
        self._soundMachine.playSound(SoundType.PleaseRepeatRequest)

        baseGamePiece:      BaseGamePiece = cast(BaseGamePiece, results.obstacle)
        blockerCoordinates: Coordinates    = baseGamePiece.gameCoordinates
        stopEnergy:         float          = self._gameEngine.computeEnergyWhenBlocked(startSector=enterpriseCoordinates, endSector=blockerCoordinates)
        self._gameState.energy -= stopEnergy

        directionData: DirectionData = self._determineCloseCoordinatesToBlockedObject(quadrant=quadrant, targetCoordinates=blockerCoordinates)
        self.logger.info(f'Move Enterprise to: {directionData.coordinates}')

        self.__updateQuadrant(quadrant=quadrant, currentCoordinates=enterpriseCoordinates, targetCoordinates=directionData.coordinates)
        quadrant.enterprise.destinationPoint = GamePiece.gamePositionToScreenPosition(gameCoordinates=directionData.coordinates)
        quadrant.enterpriseCoordinates = directionData.coordinates
        quadrant.enterprise.inMotion   = True

        self._gameEngine.impulse(newCoordinates=directionData.coordinates, quadrant=quadrant, enterprise=quadrant.enterprise)
        self._applyCollisionDamage()
        self._soundMachine.playSound(SoundType.EnterpriseBlocked)

    def _applyCollisionDamage(self):
        """
        Applies SST2K collision / ramming damage to random ship devices and
        knocks shields down if they were up.
        """
        shieldsWereUp: bool                    = self._deviceManager.getDeviceStatus(DeviceType.Shields) == DeviceStatus.Up
        collisionHits: List[CriticalHitDamage] = self._intelligence.computeCollisionDamage(
            opTime=self._gameState.opTime,
            playerType=self._gameState.playerType
        )
        damagedNames: List[str] = []
        for collisionHit in collisionHits:
            self._deviceManager.incrementDeviceDamage(
                deviceType=collisionHit.deviceType,
                extraDamage=collisionHit.extraDamage
            )
            damagedNames.append(str(collisionHit.deviceType))

        if len(damagedNames) > 0:
            damagedSummary: str = ' and '.join(damagedNames)
            self._messageConsole.displayMessage(
                f'***COLLISION DAMAGE-- {damagedSummary} damaged.',
                messageType=ConsoleMessageType.Warning
            )

        if shieldsWereUp is True:
            self._deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Down)
            self._messageConsole.displayMessage('***Shields knocked down.', messageType=ConsoleMessageType.Warning)

    def _doWeHaveLineOfSight(self, quadrant: Quadrant, startingPoint: ArcadePoint, endPoint: ArcadePoint) -> LineOfSightResponse:
        """
        Check to see if planets, stars, other Klingons, Commanders, or StarBases prevent
        the Enterprise from traveling to the selected sector

        Args:
            startingPoint:

        Returns:  `True` if no obstructions, else `False`
        """
        obstacles: SpriteList = SpriteList()
        if quadrant.hasPlanet:
            obstacles.append(quadrant.planet)
        obstacles.extend(quadrant.klingons)
        obstacles.extend(quadrant.commanders)
        results: LineOfSightResponse = self._hasLineOfSight(startingPoint=startingPoint, endPoint=endPoint, obstacles=obstacles)

        self.logger.info(f'{results=}')
        return results

    def _determineCloseCoordinatesToBlockedObject(self, quadrant: Quadrant, targetCoordinates: Coordinates) -> DirectionData:
        """
        Get Enterprise "Close" coordinates to where it was 'blocked'
        Args:
            quadrant:           The quadrant we are in
            targetCoordinates:

        Returns:
        """
        directionData: DirectionData = self._gameEngine.computeCloseCoordinates(targetCoordinates=targetCoordinates)
        self.logger.info(f'{directionData=}')

        while directionData.coordinates.valid() is False or quadrant.isSectorEmpty(sectorCoordinates=directionData.coordinates) is False:
            directionData = self._gameEngine.computeCloseCoordinates(targetCoordinates=targetCoordinates)
            self.logger.info(f'Try again: {directionData=}')

        return directionData

    def cancelWarp(self):
        unschedule(self._checkEffectComplete)
        self._warpEffectSection.enabled = False

    def _checkEffectComplete(self, _deltaTime: float):
        """
        This method is scheduled to periodically query to see if the warp effect is done;
        If so the disables the warp effect section and calls the warp travel callback which
        does the actual work of warping the enterprise

        Args:
            _deltaTime
        """
        effectComplete: bool = self._warpEffectSection.isEffectComplete()
        if effectComplete:
            print('Warp effect is done')
            self.cancelWarp()
            self._warpTravelCallback(self._destinationQuadrantsCoordinates, self._destinationSectorCoordinates)

    def _validateCoordinates(self, coordinate: Coordinates, minX: int, maxX: int, minY: int, maxY: int):
        """

        Args:
            coordinate:  The coordinate
            minX:
            maxX:
            minY:
            maxY:

        Returns:  True if coordinate is value;  Else raises exception

        """
        valid: bool = True

        intXCoordinate: int = coordinate.x
        intYCoordinate: int = coordinate.y
        if intXCoordinate < minX or intXCoordinate > maxX:
            raise InvalidCommandValueException(message=f'Invalid X coordinate: {intXCoordinate}. Must be in range {minX},{maxX}')

        if intYCoordinate < minY or intYCoordinate > maxY:
            raise InvalidCommandValueException(message=f'Invalid Y coordinate: {intYCoordinate}. Must be in range {minY},{maxY}')

        return valid

    def __updateQuadrant(self, quadrant: Quadrant, currentCoordinates: Coordinates, targetCoordinates: Coordinates) -> Quadrant:
        """

        Args:
            quadrant:           What we are updating
            currentCoordinates: Where we are
            targetCoordinates:  Where we are going

        Returns: The updated input quadrant
        """

        currentSector: Sector = quadrant.getSector(currentCoordinates)
        targetSector:  Sector = quadrant.getSector(targetCoordinates)

        currentSector.type = SectorType.EMPTY
        targetSector.type  = SectorType.ENTERPRISE
        targetSector.sprite = currentSector.sprite
        currentSector.sprite = cast(GamePiece, None)       # noqa

        return quadrant
