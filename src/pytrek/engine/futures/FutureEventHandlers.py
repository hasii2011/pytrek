
from logging import Logger
from logging import getLogger

from pytrek.GameState import GameState

from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.Intelligence import TractorBeamComputation

from pytrek.engine.futures.FutureEvent import FutureEvent
from pytrek.engine.futures.FutureEventType import FutureEventType

from pytrek.gui.ConsoleMessageType import ConsoleMessageType
from pytrek.engine.ShipCondition import ShipCondition

from pytrek.gui.gamepieces.GamePieceTypes import Enemies
from pytrek.gui.gamepieces.commander.Commander import Commander

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy

from pytrek.mediators.GalaxyMediator import GalaxyMediator
from pytrek.mediators.QuadrantMediator import QuadrantMediator

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Galaxy import Galaxy
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Sector import Sector
from pytrek.model.SectorType import SectorType


class FutureEventHandlers:
    """

    """
    def __init__(self, messageConsole: MessageConsoleProxy):

        self.logger:            Logger           = getLogger(__name__)
        self._gameState:        GameState        = GameState()
        self._galaxy:           Galaxy           = Galaxy()
        self._intelligence:     Intelligence     = Intelligence()
        self._galaxyMediator:   GalaxyMediator   = GalaxyMediator()
        self._quadrantMediator: QuadrantMediator = QuadrantMediator()

        self._messageConsole: MessageConsoleProxy = messageConsole

        self.logger.debug(f'FutureEventHandlers.__init__ - {self._gameState=}')

    def superNovaEventHandler(self, futureEvent: FutureEvent):
        """
        Destroy
            * Klingons, Commanders, SuperCommanders
            * Planets
            * Bases
            * Mark quadrant as having been destroyed
            * Check all enemies dead

        Args:
            The event that caused this invocation:
        """
        assert futureEvent.quadrantCoordinates is not None, 'Supernova event must have quadrant coordinates'
        quadrant: Quadrant = self._galaxy.getQuadrant(quadrantCoordinates=futureEvent.quadrantCoordinates)

        if quadrant.hasSuperNova is True:
            self.logger.info(f'Quadrant {quadrant.coordinates} already went supernova; ignoring repeat event')
            return

        self._standardAnnouncement(futureEvent.starDate)
        self._messageConsole.displayMessage(f'Supernova in {quadrant.coordinates}; caution advised.',
                                            messageType=ConsoleMessageType.Warning)

        self._decrementEnemyCount(quadrant=quadrant, enemyName='Klingon')
        self._decrementEnemyCount(quadrant=quadrant, enemyName='Commander')
        self._decrementEnemyCount(quadrant=quadrant, enemyName='SuperCommander')

        if quadrant.hasStarBase is True:
            self._gameState.starBaseCount -= 1
            quadrant.removeStarBase()
            self._messageConsole.displayMessage(f'Starbase in quadrant {quadrant.coordinates} destroyed')

        if quadrant.hasPlanet is True:
            self._gameState.planetCount -= 1
            quadrant.hasPlanet = False
            self._messageConsole.displayMessage(f'Planet in quadrant {quadrant.coordinates} destroyed')
        quadrant.hasSuperNova = True

    def tractorBeamEventHandler(self, futureEvent: FutureEvent):
        if self._gameState.remainingCommanders > 0:
            self._standardAnnouncement(futureEvent.starDate)
            self._messageConsole.displayMessage(f'Commander using tractor beam')
            #
            # Pick a random commander
            #
            cmdrCoordinates: Coordinates | None = self._galaxy.getCommanderCoordinates()
            if cmdrCoordinates is None:
                self.logger.warning('remainingCommanders > 0 but no Commander found in the galaxy')
            else:
                self._messageConsole.displayMessage(f'Enterprise yanked to quadrant: {cmdrCoordinates}', messageType=ConsoleMessageType.Warning)
                #
                # Yank the Enterprise to the commander quadrant
                #
                tractorBeamComputation: TractorBeamComputation = self._intelligence.computeTractorBeamFactors(energy=self._gameState.energy)
                self._messageConsole.displayMessage(f'Warp factor set to {tractorBeamComputation.warpFactor:.2f}',
                                                    messageType=ConsoleMessageType.Warning)
                currentQuadrant: Quadrant = self._galaxy.currentQuadrant
                self._galaxyMediator.doWarp(currentCoordinates=currentQuadrant.coordinates, destinationCoordinates=cmdrCoordinates)

                cmdrQuadrant: Quadrant = self._galaxy.getQuadrant(quadrantCoordinates=cmdrCoordinates)
                self._quadrantMediator.enterQuadrant(quadrant=cmdrQuadrant, enterprise=self._gameState.enterprise)

        else:
            from pytrek.engine.futures.EventEngine import EventEngine

            self.logger.info(f'All commanders are dead.')
            eventEngine: EventEngine = EventEngine()
            eventEngine.unScheduleEvent(FutureEventType.TRACTOR_BEAM)
            eventEngine.makeUnSchedulable(FutureEventType.TRACTOR_BEAM)

    def commanderAttacksBaseEventHandler(self, currentEvent: FutureEvent):
        """
        Relocates a random live Commander (outside the Enterprise's quadrant)
        into the targeted StarBase quadrant and schedules COMMANDER_DESTROYS_BASE.

        Args:
            currentEvent: The event that just occurred
        """
        from pytrek.engine.futures.EventEngine import EventEngine

        if self._canCommanderAttackAStarBase() is False:
            self.logger.info(f'Out of StarBases or all commanders are dead.  So no attacking StarBases')
            eventEngine: EventEngine = EventEngine()
            eventEngine.unScheduleEvent(FutureEventType.COMMANDER_ATTACKS_BASE)
            eventEngine.makeUnSchedulable(FutureEventType.COMMANDER_ATTACKS_BASE)
            return

        targetCoordinates: Coordinates | None = self._resolveAttackTargetCoordinates(currentEvent.quadrantCoordinates)
        if targetCoordinates is None:
            return

        sourceQuadrant: Quadrant | None = self._galaxy.findCommanderQuadrant(excludeCoordinates=self._gameState.currentQuadrantCoordinates)
        if sourceQuadrant is None:
            self.logger.info('No eligible Commander outside the Enterprise quadrant to attack StarBase')
            return

        targetQuadrant: Quadrant = self._galaxy.getQuadrant(targetCoordinates)
        if self._relocateCommanderToQuadrant(sourceQuadrant=sourceQuadrant, targetQuadrant=targetQuadrant) is False:
            return

        self._standardAnnouncement(currentEvent.starDate)
        self._messageConsole.displayMessage(f'Commander attacking StarBase in {targetCoordinates}',
                                            messageType=ConsoleMessageType.Warning)
        self._scheduleCommanderDestroysBaseEvent(targetCoordinates=targetCoordinates)

    def commanderDestroysBaseEventHandler(self, futureEvent: FutureEvent):
        from pytrek.engine.futures.EventEngine import EventEngine

        assert futureEvent.quadrantCoordinates is not None, 'Commander destroys base event must have quadrant coordinates'
        eventEngine: EventEngine = EventEngine()
        quadrant:    Quadrant    = self._galaxy.getQuadrant(futureEvent.quadrantCoordinates)

        if quadrant.hasStarBase is False or quadrant.commanderCount == 0 or self._gameState.remainingCommanders == 0:
            self.logger.info(f'StarBase in {futureEvent.quadrantCoordinates} already gone or attacking commander destroyed; cancelling destroy event')
        else:
            self._messageConsole.displayMessage(f'Commander destroyed StarBase in {futureEvent.quadrantCoordinates}',
                                                messageType=ConsoleMessageType.Warning)
            quadrant.removeStarBase()
            self._gameState.starBaseCount -= 1

        # Always unschedule this one-shot event in both branches so EventEngine._checkEvents()
        # does not re-fire it on subsequent ticks while currentStarDate >= eventStartDate.
        eventEngine.unScheduleEvent(FutureEventType.COMMANDER_DESTROYS_BASE)

    def _decrementEnemyCount(self, quadrant: Quadrant, enemyName: str):
        """
        Decrement the appropriate enemy count

        Args:
            quadrant:   A randomly generated quadrant
            enemyName:  The enemy name, 'Klingon', 'Commander', 'SuperCommander'

        I normally don't like to write dynamically generated codes like this.  However,
        I could not in good conscience duplicate this code three times;  I know it is
        very 'Pythonic', but very high maintenance
        """
        gsPropertyName: str = f'remaining{enemyName}s'
        qPropertyName:  str = f'{enemyName[0].lower()}{enemyName[1:]}s'

        enemies: Enemies = getattr(quadrant, qPropertyName)
        enemyCount: int = len(enemies)
        for enemy in enemies:
            quadrant.decrementEnemyCount(enemy)
            remainingEnemyCount: int = getattr(self._gameState, gsPropertyName)
            remainingEnemyCount -= 1
            assert remainingEnemyCount >= 0, f'{enemyName=}  Logic error;  Fix it !'
            setattr(self._gameState, gsPropertyName, remainingEnemyCount)

            enemy.power = 0
            enemy.remove_from_sprite_lists()
            sector: Sector = quadrant.getSector(enemy.gameCoordinates)
            sector.type = SectorType.EMPTY

        enemies.clear()

        if enemyCount > 1:
            message: str = f'{enemyCount} {enemyName}s destroyed'
        else:
            message = f'{enemyCount} {enemyName} destroyed'

        if enemyCount > 0:
            self._gameState.recomputeRemainingGameTime()
            self.logger.debug(f'{message}')
            self._messageConsole.displayMessage(message)

    def _resolveAttackTargetCoordinates(self, requestedCoordinates: Coordinates | None) -> Coordinates | None:
        if requestedCoordinates is not None and self._galaxy.getQuadrant(requestedCoordinates).hasStarBase is True:
            return requestedCoordinates

        fallbackCoordinates: Coordinates | None = self._galaxy.getStarBaseCoordinates()
        if fallbackCoordinates is None:
            self.logger.info('No live StarBases found; skipping Commander attack')
        return fallbackCoordinates

    def _relocateCommanderToQuadrant(self, sourceQuadrant: Quadrant, targetQuadrant: Quadrant) -> bool:
        """
        Relocates a Commander from sourceQuadrant into targetQuadrant.
        If the chosen Commander is already in the target StarBase quadrant
        (from initial galaxy placement or a prior relocation), returns True
        without redundantly moving it to a different sector.
        """
        relocated: bool = True

        if sourceQuadrant.coordinates != targetQuadrant.coordinates:
            commander: Commander | None = sourceQuadrant.removeCommander()
            if commander is None:
                self.logger.warning(f'Expected Commander in {sourceQuadrant.coordinates} but list was empty')
                relocated = False
            else:
                targetQuadrant.placeExistingCommander(commander=commander)
                if targetQuadrant.coordinates == self._gameState.currentQuadrantCoordinates:
                    self._quadrantMediator.commanderList.append(commander)
                    if self._gameState.shipCondition != ShipCondition.Docked:
                        self._gameState.shipCondition = ShipCondition.Red

        return relocated

    def _scheduleCommanderDestroysBaseEvent(self, targetCoordinates: Coordinates):
        from pytrek.engine.futures.EventEngine import EventEngine

        newEvent: FutureEvent = FutureEvent()
        newEvent.callback            = self.commanderDestroysBaseEventHandler
        newEvent.type                = FutureEventType.COMMANDER_DESTROYS_BASE
        newEvent.quadrantCoordinates = targetCoordinates
        newEvent.starDate            = self._gameState.starDate + self._intelligence.computeBaseDestroyedInterval()
        eventEngine: EventEngine = EventEngine()
        eventEngine.scheduleEvent(futureEvent=newEvent)

    def _canCommanderAttackAStarBase(self) -> bool:
        """
        There should be a commander and a star base

        Returns:  `True` if above is true, else `False`

        """
        if self._gameState.remainingCommanders == 0 or self._gameState.starBaseCount == 0:
            return False
        else:
            return True

    def _standardAnnouncement(self, starDate: float):
        self._messageConsole.displayMessage(f'Message from Starfleet Command Stardate {starDate:.2f}')
