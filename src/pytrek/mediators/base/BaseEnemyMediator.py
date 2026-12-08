
from typing import List
from typing import cast

from logging import Logger
from logging import getLogger

from random import shuffle

from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.engine.Direction import Direction

from pytrek.gui.gamepieces.base.BaseEnemy import BaseEnemy
from pytrek.gui.gamepieces.commander.Commander import Commander
from pytrek.gui.gamepieces.GamePiece import GamePiece
from pytrek.gui.gamepieces.klingon.Klingon import Klingon
from pytrek.gui.gamepieces.supercommander.SuperCommander import SuperCommander

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Sector import Sector
from pytrek.model.SectorType import SectorType

from pytrek.mediators.base.MissesMediator import MissesMediator


class BaseEnemyMediator(MissesMediator):
    """
    A base mediator class that orchestrates movement and tactical evasion for enemy ships.

    This class provides common control routines for managing active movement of enemy
    game pieces (Klingons, Commanders, and Super Commanders) within a local quadrant.

    Functionality
        * Enforces SST2K skill-gated movement eligibility
        * Supports both interval-based real-time movement and single-step turn movement
        * Selects valid empty adjacent evasion coordinates without unbounded retry loops
        * Preserves each enemy's SectorType when updating quadrant sector occupancy
        * Translates coordinates to Arcade display points and triggers movement sounds.

    """
    def __init__(self):

        self._baseEnemyMediatorLogger: Logger = getLogger(__name__)
        super().__init__()

    def moveEnemy(self, quadrant: Quadrant, enemy: BaseEnemy, immediate: bool = False):
        """
        Moves an eligible enemy within the quadrant.

        Args:
            quadrant:  The current quadrant.
            enemy:     The enemy ship to move.
            immediate: If True (TurnBased), moves immediately without waiting for moveInterval.
                       If False (RealTime), moves only after moveInterval has elapsed.
        """
        if self._canEnemyMove(quadrant=quadrant, enemy=enemy) is True:
            if immediate is True:
                self._executeMove(quadrant=quadrant, enemy=enemy)
            else:
                currentTime:    float = self._gameEngine.gameClock
                deltaClockTime: float = currentTime - enemy.timeSinceMovement
                if deltaClockTime > enemy.moveInterval:
                    self._executeMove(quadrant=quadrant, enemy=enemy)

    def _executeMove(self, quadrant: Quadrant, enemy: BaseEnemy):
        """
        Executes a single tactical movement step if an adjacent empty sector exists.
        """
        currentTime: float       = self._gameEngine.gameClock
        oldPosition: Coordinates = enemy.gameCoordinates
        newPosition: Coordinates = self._findValidAdjacentMove(quadrant=quadrant, oldPosition=oldPosition)

        enemy.timeSinceMovement = currentTime

        if newPosition != oldPosition:
            self._baseEnemyMediatorLogger.info(f'Enemy {enemy} moves from {oldPosition} to {newPosition}')
            self._enemyMovedUpdateQuadrant(
                quadrant=quadrant,
                enemy=enemy,
                newSectorCoordinates=newPosition,
                oldSectorCoordinates=oldPosition
            )

            enemy.gameCoordinates = newPosition
            self._toArcadePoint(enemy, newPosition)
            self._playMoveSound()

    def _playMoveSound(self):
        """
        Must be implemented by subclass, or you will hear nada if enemy moves
        """
        pass

    def _canEnemyMove(self, quadrant: Quadrant, enemy: BaseEnemy) -> bool:
        """
        Checks whether the enemy is alive, configured to move, and permitted to
        reposition at the current PlayerType skill level.
        """
        canMove: bool = False

        if enemy.power > 0.0 and enemy.moveInterval != BaseEnemy.NEVER_MOVE_INTERVAL:
            if isinstance(enemy, Klingon):
                commanderPresent: bool = quadrant.commanderCount > 0 or quadrant.superCommanderCount > 0
                canMove = self._intelligence.canKlingonMoveInQuadrant(
                    playerType=self._gameState.playerType,
                    commanderPresent=commanderPresent
                )
            else:
                canMove = True

        return canMove

    def _determineEnemySectorType(self, enemy: BaseEnemy) -> SectorType:
        """
        Maps an enemy game piece instance to its corresponding quadrant SectorType.
        """
        sectorType: SectorType = SectorType.COMMANDER

        if isinstance(enemy, Klingon):
            sectorType = SectorType.KLINGON
        elif isinstance(enemy, SuperCommander):
            sectorType = SectorType.SUPER_COMMANDER
        elif isinstance(enemy, Commander):
            sectorType = SectorType.COMMANDER

        return sectorType

    def _enemyMovedUpdateQuadrant(self, quadrant: Quadrant, enemy: BaseEnemy, newSectorCoordinates: Coordinates, oldSectorCoordinates: Coordinates):
        """
        Clears the enemy's previous sector and assigns its new sector using the
        enemy's actual SectorType.

        Args:
            quadrant:             Quadrant to modify
            enemy:                Sprite to place in sector
            newSectorCoordinates: Destination sector coordinates
            oldSectorCoordinates: Previous sector coordinates
        """
        oldSector: Sector = quadrant.getSector(sectorCoordinates=oldSectorCoordinates)

        oldSector.type   = SectorType.EMPTY
        oldSector.sprite = cast(GamePiece, None)    # noqa

        newSector: Sector = quadrant.getSector(sectorCoordinates=newSectorCoordinates)

        newSector.type   = self._determineEnemySectorType(enemy=enemy)
        newSector.sprite = enemy

    def _findValidAdjacentMove(self, quadrant: Quadrant, oldPosition: Coordinates) -> Coordinates:
        """
        Inspects all 8 adjacent directions in random order and returns the first
        in-bounds empty sector, or oldPosition if the enemy is completely boxed in.
        """
        selectedPosition: Coordinates     = oldPosition
        directions:       List[Direction] = list(Direction)
        shuffle(directions)

        for candidateDirection in directions:
            candidateCoordinates: Coordinates = oldPosition.newCoordinates(candidateDirection)
            self._baseEnemyMediatorLogger.debug(
                f'Candidate direction={candidateDirection.name} {oldPosition=} {candidateCoordinates=}'
            )
            if candidateCoordinates.valid() is True:
                if self._checkEnemyMoveIsValid(quadrant=quadrant, targetCoordinates=candidateCoordinates) is True:
                    selectedPosition = candidateCoordinates
                    break

        return selectedPosition

    def _checkEnemyMoveIsValid(self, quadrant: Quadrant, targetCoordinates: Coordinates) -> bool:

        isValid:      bool   = False
        targetSector: Sector = quadrant.getSector(targetCoordinates)

        if targetSector.type == SectorType.EMPTY:
            isValid = True
        else:
            self._baseEnemyMediatorLogger.info(
                f'Enemy cannot move to sector: {targetCoordinates} occupied by {targetSector.type}'
            )

        return isValid

    def _toArcadePoint(self, enemy: BaseEnemy, newPosition: Coordinates):
        """
        Sets the arcade points for the input enemy.
        Args:
            enemy:       The enemy that moved
            newPosition: The enemy new game position
        """
        arcadePoint: ArcadePoint = GamePiece.gamePositionToScreenPosition(newPosition)
        enemy.center_x = arcadePoint.x
        enemy.center_y = arcadePoint.y
