
from unittest import TestSuite
from unittest import main as unitTestMain

from pytrek.GameState import GameState

from pytrek.engine.Computer import Computer
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.futures.EventEngine import EventEngine
from pytrek.engine.futures.FutureEvent import FutureEvent
from pytrek.engine.futures.FutureEventType import FutureEventType
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.MessageConsoleSection import MessageConsoleSection

from pytrek.gui.gamepieces.commander.Commander import Commander

from pytrek.mediators.GalaxyMediator import GalaxyMediator
from pytrek.mediators.QuadrantMediator import QuadrantMediator

from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import DeviceManagerState
from pytrek.model.FrozenStates import EventEngineState
from pytrek.model.FrozenStates import GameEngineState
from pytrek.model.Galaxy import Galaxy
from pytrek.model.Quadrant import Quadrant
from pytrek.model.SectorType import SectorType

from pytrek.settings.GameSettings import GameSettings

from tests.ProjectTestBase import ProjectTestBase

from pytrek.engine.futures.FutureEventHandlers import FutureEventHandlers

class TestFutureEventHandlers(ProjectTestBase):
    """
    """

    @classmethod
    def setUpClass(cls):
        ProjectTestBase.setUpClass()
        TestFutureEventHandlers.clsLogger.debug(f'Running TestFutureEventHandlers')

    def setUp(self):
        """
        Reset and construct singletons per test rather than at class declaration time.
        Other test modules call resetSingletons() during suite execution, which would
        orphan import-time instances, and per-test resets prevent cross-test state leakage.
        """
        super().setUp()

        ProjectTestBase.resetSingletons()

        self._gameSettings: GameSettings = GameSettings()
        self._gameState:    GameState    = GameState()
        self._gameEngine:   GameEngine   = GameEngine()
        self._intelligence: Intelligence = Intelligence()
        self._computer:     Computer     = Computer()
        self._galaxy:       Galaxy       = Galaxy()

        self._messageConsoleSection: MessageConsoleSection = MessageConsoleSection(left=0, bottom=0, width=100, height=100)
        self._messageConsoleProxy:   MessageConsoleProxy   = MessageConsoleProxy()
        self._messageConsoleProxy.console = self._messageConsoleSection

        self._quadrantMediator: QuadrantMediator = QuadrantMediator()
        self._galaxyMediator:   GalaxyMediator   = GalaxyMediator()

        self._eventEngine:   EventEngine         = EventEngine()
        self._eventHandlers: FutureEventHandlers = FutureEventHandlers(self._messageConsoleProxy)

    def testSuperNovaEventHandlerKlingonsAreDead(self):

        fEvent: FutureEvent = self._generateArtificialEvent(FutureEventType.SUPER_NOVA)
        self._testEnemyDeadHandler(fEvent=fEvent, enemyName='Klingon')

    def testSuperNovaEventHandlerCommandersAreDead(self):

        fEvent: FutureEvent = self._generateArtificialEvent(FutureEventType.SUPER_NOVA)
        self._testEnemyDeadHandler(fEvent=fEvent, enemyName='Commander')

    def testSuperNovaEventHandlerSuperCommandersAreDead(self):

        fEvent: FutureEvent = self._generateArtificialEvent(FutureEventType.SUPER_NOVA)
        self._testEnemyDeadHandler(fEvent=fEvent, enemyName='SuperCommander')

    def testSuperNovaEventStarBaseDestroyed(self):

        fEvent:                FutureEvent = self._generateArtificialEvent(FutureEventType.SUPER_NOVA)
        previousStarBaseCount: int         = self._gameState.starBaseCount

        self._eventHandlers.superNovaEventHandler(futureEvent=fEvent)

        if previousStarBaseCount != 0:
            expectedStarBaseCount: int = previousStarBaseCount - 1
        else:
            expectedStarBaseCount = 0

        actualStarBaseCount: int = self._gameState.starBaseCount

        self.assertEqual(expectedStarBaseCount, actualStarBaseCount, 'StarBase not properly destroyed')

    def testSuperNovaEventPlanetDestroyed(self):

        fEvent:              FutureEvent = self._generateArtificialEvent(FutureEventType.SUPER_NOVA)
        previousPlanetCount: int         = self._gameState.planetCount

        self._eventHandlers.superNovaEventHandler(futureEvent=fEvent)

        if previousPlanetCount != 0:
            expectedPlanetCount: int = previousPlanetCount - 1
        else:
            expectedPlanetCount = 0

        actualPlanetCount: int = self._gameState.planetCount

        self.assertEqual(expectedPlanetCount, actualPlanetCount, 'Planet not properly destroyed')

    def testSuperNovaEventStarBaseDestroyedNeverNegative(self):
        """
        Destroy all the StarBases and then try one more time
        """
        self.logger.debug(f'Before starbase count: {self._gameState.starBaseCount}')

        saveStarBaseCount: int         = self._gameState.starBaseCount
        gameState:         GameState   = self._gameState
        fEvent:            FutureEvent = FutureEvent(type=FutureEventType.SUPER_NOVA, starDate=self._gameState.starDate)

        while self._gameState.starBaseCount > 0:
            coordinates: Coordinates | None = self._galaxy.getStarBaseCoordinates()
            self.assertIsNotNone(coordinates, 'Expected a remaining StarBase in the galaxy')
            assert coordinates is not None

            fEvent.quadrantCoordinates = coordinates
            self._eventHandlers.superNovaEventHandler(futureEvent=fEvent)

            counts: str = (
                f'{coordinates=} '
                f'remainingKlingons={gameState.remainingKlingons} '
                f'remainingCommanders={gameState.remainingCommanders} '
                f'remainingSuperCommanders={gameState.remainingSuperCommanders} '
                f'starBaseCount={gameState.starBaseCount}'
            )
            self.logger.info(counts)

        self.assertEqual(0, self._gameState.starBaseCount, 'Did not destroy all StarBases')
        self.assertIsNone(self._galaxy.getStarBaseCoordinates(), 'Expected no remaining StarBases in the galaxy')

        fEvent.quadrantCoordinates = self._intelligence.generateQuadrantCoordinates()
        self._eventHandlers.superNovaEventHandler(futureEvent=fEvent)
        self.assertEqual(0, self._gameState.starBaseCount, 'Should be zero all StarBases destroyed')

        self._gameState.starBaseCount = saveStarBaseCount

    def testTractorBeamEventHandler(self):
        """
        """
        self.logger.debug(f'{self._gameState=}')

        # Simulate game start up
        enterprise: Enterprise = self._gameState.enterprise

        self._quadrant: Quadrant = self._galaxy.currentQuadrant

        self._gameState.currentQuadrantCoordinates = self._galaxy.currentQuadrant.coordinates

        self._quadrantMediator.enterQuadrant(quadrant=self._quadrant, enterprise=enterprise)

        eventHandlers: FutureEventHandlers = FutureEventHandlers(self._messageConsoleProxy)

        coordinates: Coordinates = self._galaxy.currentQuadrant.coordinates

        fEvent:   FutureEvent = FutureEvent()

        fEvent.type                = FutureEventType.SUPER_NOVA
        fEvent.starDate            = self._gameState.starDate
        fEvent.quadrantCoordinates = coordinates

        previousOpTime: float = self._gameState.opTime
        eventHandlers.tractorBeamEventHandler(futureEvent=fEvent)

        self.logger.debug(f'testTractorBeamEventHandler - {self._gameState=}')
        currentOptTime: float = self._gameState.opTime
        self.assertNotEqual(previousOpTime, currentOptTime, 'Operation time did not change')

    def testCommanderAttacksBaseEventHandler(self):
        """
        """
        self._eventEngine.makeUnSchedulable(FutureEventType.TRACTOR_BEAM)

        fEvent: FutureEvent = self._generateArtificialEvent(FutureEventType.COMMANDER_ATTACKS_BASE)

        self._eventHandlers.commanderAttacksBaseEventHandler(currentEvent=fEvent)

    def testCommanderAttacksBaseMovesCommanderIntoStarBaseQuadrant(self):
        """
        Verify issue #150: commanderAttacksBaseEventHandler relocates a live Commander
        from its source quadrant into the targeted StarBase quadrant and schedules
        COMMANDER_DESTROYS_BASE.
        """
        self._clearAllCommanders()
        enterpriseCoords: Coordinates = Coordinates(x=4, y=4)
        sourceCoords:     Coordinates = Coordinates(x=1, y=1)
        targetCoords:     Coordinates = Coordinates(x=2, y=2)

        self._gameState.currentQuadrantCoordinates = enterpriseCoords
        sourceQuadrant: Quadrant = self._galaxy.getQuadrant(sourceCoords)
        targetQuadrant: Quadrant = self._galaxy.getQuadrant(targetCoords)

        commander: Commander = sourceQuadrant.addCommander()
        self._gameState.remainingCommanders = 1
        oldSectorCoords: Coordinates = commander.gameCoordinates

        if targetQuadrant.hasStarBase is False:
            targetQuadrant.addStarBase()
            self._gameState.starBaseCount += 1

        attackEvent: FutureEvent = FutureEvent(
            type=FutureEventType.COMMANDER_ATTACKS_BASE,
            starDate=self._gameState.starDate,
            quadrantCoordinates=targetCoords
        )
        self._eventHandlers.commanderAttacksBaseEventHandler(currentEvent=attackEvent)

        self.assertEqual(0, sourceQuadrant.commanderCount, 'Source quadrant should no longer have the moved Commander')
        self.assertEqual(SectorType.EMPTY, sourceQuadrant.getSector(oldSectorCoords).type, 'Old Commander sector should be EMPTY')
        self.assertEqual(1, targetQuadrant.commanderCount, 'Target StarBase quadrant should now contain the attacking Commander')
        self.assertIn(commander, targetQuadrant.commanders, 'Moved Commander should be in target quadrant commanders list')
        self.assertEqual(SectorType.COMMANDER, targetQuadrant.getSector(commander.gameCoordinates).type, 'New Commander sector should be COMMANDER')

        destroyEvent: FutureEvent = self._eventEngine.getEvent(FutureEventType.COMMANDER_DESTROYS_BASE)
        self.assertEqual(targetCoords, destroyEvent.quadrantCoordinates, 'Destroy event should target the StarBase quadrant')
        self.assertGreater(destroyEvent.starDate, 0.0, 'Destroy event should be scheduled')

    def testCommanderAttacksBaseSkipsCommanderInEnterpriseQuadrant(self):
        """
        Verify issue #150: a Commander already fighting the Enterprise is not pulled
        out of the Enterprise quadrant to attack a distant StarBase.
        """
        self._clearAllCommanders()
        enterpriseCoords: Coordinates = Coordinates(x=1, y=1)
        targetCoords:     Coordinates = Coordinates(x=3, y=3)

        self._gameState.currentQuadrantCoordinates = enterpriseCoords
        enterpriseQuadrant: Quadrant = self._galaxy.getQuadrant(enterpriseCoords)
        targetQuadrant:     Quadrant = self._galaxy.getQuadrant(targetCoords)

        enterpriseQuadrant.addCommander()
        self._gameState.remainingCommanders = 1

        if targetQuadrant.hasStarBase is False:
            targetQuadrant.addStarBase()
            self._gameState.starBaseCount += 1

        attackEvent: FutureEvent = FutureEvent(
            type=FutureEventType.COMMANDER_ATTACKS_BASE,
            starDate=self._gameState.starDate,
            quadrantCoordinates=targetCoords
        )
        self._eventHandlers.commanderAttacksBaseEventHandler(currentEvent=attackEvent)

        self.assertEqual(1, enterpriseQuadrant.commanderCount, 'Commander in Enterprise quadrant must not be moved away')
        self.assertEqual(0, targetQuadrant.commanderCount, 'Target quadrant should remain without a Commander')
        destroyEvent: FutureEvent = self._eventEngine.getEvent(FutureEventType.COMMANDER_DESTROYS_BASE)
        self.assertEqual(0.0, destroyEvent.starDate, 'Destroy event should not be scheduled when no eligible Commander exists')

    def testCommanderDestroysBaseCancelledWhenAttackingCommanderKilled(self):
        """
        Verify issue #150: if the attacking Commander in the StarBase quadrant is
        destroyed before COMMANDER_DESTROYS_BASE fires, the StarBase survives even
        when other Commanders remain elsewhere in the galaxy.
        """
        self._clearAllCommanders()
        otherCoords:  Coordinates = Coordinates(x=1, y=1)
        targetCoords: Coordinates = Coordinates(x=4, y=4)

        otherQuadrant:  Quadrant = self._galaxy.getQuadrant(otherCoords)
        targetQuadrant: Quadrant = self._galaxy.getQuadrant(targetCoords)

        otherQuadrant.addCommander()
        self._gameState.remainingCommanders = 1

        if targetQuadrant.hasStarBase is False:
            targetQuadrant.addStarBase()
            self._gameState.starBaseCount += 1

        beforeStarBases: int = self._gameState.starBaseCount
        destroyEvent: FutureEvent = FutureEvent(
            type=FutureEventType.COMMANDER_DESTROYS_BASE,
            starDate=self._gameState.starDate,
            quadrantCoordinates=targetCoords
        )
        self._eventEngine.scheduleEvent(futureEvent=destroyEvent)
        self._eventHandlers.commanderDestroysBaseEventHandler(futureEvent=destroyEvent)

        self.assertTrue(targetQuadrant.hasStarBase, 'StarBase should survive when no Commander is in its quadrant')
        self.assertEqual(beforeStarBases, self._gameState.starBaseCount, 'StarBase count should be unchanged')
        self.assertEqual(0.0, self._eventEngine.getEvent(FutureEventType.COMMANDER_DESTROYS_BASE).starDate, 'Destroy event must be unscheduled')

    def testCommanderDestroysBaseRemovesStarBaseWhenCommanderPresent(self):
        """
        Verify COMMANDER_DESTROYS_BASE removes the StarBase and clears its sector
        when the attacking Commander is still present in the quadrant.
        """
        self._clearAllCommanders()
        targetCoords: Coordinates = Coordinates(x=5, y=5)
        targetQuadrant: Quadrant  = self._galaxy.getQuadrant(targetCoords)

        targetQuadrant.addCommander()
        self._gameState.remainingCommanders = 1

        if targetQuadrant.hasStarBase is False:
            targetQuadrant.addStarBase()
            self._gameState.starBaseCount += 1

        starBaseCoords:  Coordinates = targetQuadrant.starBase.gameCoordinates
        beforeStarBases: int         = self._gameState.starBaseCount
        destroyEvent: FutureEvent = FutureEvent(
            type=FutureEventType.COMMANDER_DESTROYS_BASE,
            starDate=self._gameState.starDate,
            quadrantCoordinates=targetCoords
        )
        self._eventEngine.scheduleEvent(futureEvent=destroyEvent)
        self._eventHandlers.commanderDestroysBaseEventHandler(futureEvent=destroyEvent)

        self.assertFalse(targetQuadrant.hasStarBase, 'StarBase should be destroyed')
        self.assertEqual(beforeStarBases - 1, self._gameState.starBaseCount, 'StarBase count should decrement by 1')
        self.assertEqual(SectorType.EMPTY, targetQuadrant.getSector(starBaseCoords).type, 'Destroyed StarBase sector should be EMPTY')
        self.assertEqual(0.0, self._eventEngine.getEvent(FutureEventType.COMMANDER_DESTROYS_BASE).starDate, 'Destroy event must be unscheduled')

    def testFreezeAndThawDeviceManagerEventEngineAndGameEngine(self):
        """
        Verify DeviceManager, EventEngine (with callback re-attachment), and
        GameEngine real-time clock survive freezeState/thawState round-trips.
        """
        deviceManager: DeviceManager = DeviceManager()
        deviceManager.setDeviceDamage(DeviceType.WarpEngines, 4.5)
        deviceManager.setDeviceStatus(DeviceType.WarpEngines, DeviceStatus.Damaged)
        savedDevices: DeviceManagerState = deviceManager.freezeState()

        self._gameEngine.updateRealTimeClock(deltaTime=12.5)
        savedEngine: GameEngineState = self._gameEngine.freezeState()

        targetCoords: Coordinates = Coordinates(x=2, y=3)
        scheduledEvent: FutureEvent = FutureEvent(
            type=FutureEventType.COMMANDER_DESTROYS_BASE,
            starDate=self._gameState.starDate + 5.0,
            quadrantCoordinates=targetCoords,
            schedulable=True
        )
        self._eventEngine.scheduleEvent(scheduledEvent)
        savedEvents: EventEngineState = self._eventEngine.freezeState()

        # Mutate in-place, then thaw
        deviceManager.setDeviceDamage(DeviceType.WarpEngines, 0.0)
        deviceManager.setDeviceStatus(DeviceType.WarpEngines, DeviceStatus.Up)
        deviceManager.thawState(deviceData=savedDevices)
        self.assertAlmostEqual(4.5, deviceManager.getDeviceDamage(DeviceType.WarpEngines))
        self.assertEqual(DeviceStatus.Damaged, deviceManager.getDeviceStatus(DeviceType.WarpEngines))

        self._gameEngine.updateRealTimeClock(deltaTime=100.0)
        self._gameEngine.thawState(engineData=savedEngine)
        self.assertAlmostEqual(12.5, self._gameEngine.gameClock)

        self._eventEngine.unScheduleEvent(FutureEventType.COMMANDER_DESTROYS_BASE)
        self._eventEngine.thawState(eventData=savedEvents)
        reloadedEvent: FutureEvent = self._eventEngine.getEvent(FutureEventType.COMMANDER_DESTROYS_BASE)
        self.assertEqual(targetCoords, reloadedEvent.quadrantCoordinates)
        self.assertIsNotNone(reloadedEvent.callback)

    def _clearAllCommanders(self):
        for quadrantRow in self._galaxy.quadrants:
            for quadrant in quadrantRow:
                while quadrant.commanderCount > 0:
                    quadrant.removeCommander()
        self._gameState.remainingCommanders = 0

    def _generateArtificialEvent(self, eventType: FutureEventType) -> FutureEvent:

        fEvent: FutureEvent = FutureEvent()
        fEvent.type = eventType
        fEvent.starDate = self._gameState.starDate

        quadrant: Quadrant = self._getATestEventQuadrant()
        fEvent.quadrantCoordinates = quadrant.coordinates

        return fEvent

    def _getATestEventQuadrant(self) -> Quadrant:
        """
        Ensure the game is in a legal state for
        Returns:
        """

        coordinates: Coordinates = self._intelligence.generateQuadrantCoordinates()
        quadrant:    Quadrant    = self._galaxy.getQuadrant(quadrantCoordinates=coordinates)

        self.logger.debug(f'{quadrant.hasSuperNova=}')
        quadrant.addKlingon()
        quadrant.addCommander()
        quadrant.addSuperCommander()

        if quadrant.hasPlanet is False:
            self._gameState.planetCount += 1
            quadrant.addPlanet()
        if quadrant.hasStarBase is False:
            self._gameState.starBaseCount += 1
            quadrant.addStarBase()
        #
        # Update the game state to reflect what I did here
        #
        self._gameState.remainingKlingons        += 1
        self._gameState.remainingCommanders      += 1
        self._gameState.remainingSuperCommanders += 1

        return quadrant

    def _testEnemyDeadHandler(self, fEvent: FutureEvent, enemyName: str):
        """
        Runs the appropriate count test

        Args:
            fEvent:     Artificial event
            enemyName:  The enemy name, 'Klingon', 'Commander', 'SuperCommander'

        I normally don't like to write dynamically generated codes like this.  However,
        I could not in good conscience duplicate this code three times;  I know it is
        very 'Pythonic', but very high maintenance
        """
        assert fEvent.quadrantCoordinates is not None, 'Test event must have quadrant coordinates'
        quadrant: Quadrant = self._galaxy.getQuadrant(fEvent.quadrantCoordinates)
        gsPropertyName: str = f'remaining{enemyName}s'
        qPropertyName:  str = f'{enemyName[0].lower()}{enemyName[1:]}Count'

        beforeEnemyCount:   int = getattr(self._gameState, gsPropertyName)
        quadrantEnemyCount: int = getattr(quadrant, qPropertyName)

        self._eventHandlers.superNovaEventHandler(futureEvent=fEvent)
        actualEnemyCount: int = getattr(quadrant, qPropertyName)
        self.assertEqual(0, actualEnemyCount, f'Not all {enemyName}s are dead')

        expectedRemainingEnemies: int = beforeEnemyCount - quadrantEnemyCount
        actualRemainingEnemies:   int = getattr(self._gameState, gsPropertyName)

        self.assertEqual(expectedRemainingEnemies, actualRemainingEnemies, f'Game State was not updated for {enemyName}s')


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestFutureEventHandlers))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
