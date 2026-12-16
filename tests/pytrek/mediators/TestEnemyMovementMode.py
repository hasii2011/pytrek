
from typing import Any

from unittest import TestSuite
from unittest import defaultTestLoader
from unittest import main as unitTestMain
from unittest.mock import MagicMock
from unittest.mock import patch

from pytrek.Constants import QUADRANT_COLUMNS
from pytrek.Constants import QUADRANT_ROWS
from pytrek.GameState import GameState
from pytrek.SoundMachine import SoundMachine

from pytrek.engine.Computer import Computer
from pytrek.engine.EnemyMovementMode import EnemyMovementMode
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.PlayerType import PlayerType

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.MessageConsoleSection import MessageConsoleSection
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.commander.Commander import Commander
from pytrek.gui.gamepieces.klingon.Klingon import Klingon
from pytrek.gui.gamepieces.supercommander.SuperCommander import SuperCommander

from pytrek.mediators.QuadrantMediator import QuadrantMediator

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Galaxy import Galaxy
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Sector import Sector
from pytrek.model.SectorType import SectorType

from pytrek.settings.GameSettings import GameSettings

from tests.ProjectTestBase import ProjectTestBase

ADVANCE_CLOCK_SECONDS: float = 50.0


class TestEnemyMovementMode(ProjectTestBase):
    """
    Verifies EnemyMovementMode (TurnBased, RealTime, Classic), SST2K PlayerType
    movement gating, SectorType preservation, boxed-in safety, and quadrant-entry
    timer resets.
    """

    @classmethod
    def setUpClass(cls):
        ProjectTestBase.setUpClass()
        TestEnemyMovementMode._setupGame()

    def setUp(self):
        super().setUp()

        self._gameSettings:     GameSettings     = GameSettings()
        self._gameState:        GameState        = GameState()
        self._gameEngine:       GameEngine       = GameEngine()
        self._quadrantMediator: QuadrantMediator = QuadrantMediator()

        self._savedMode:       EnemyMovementMode = self._gameSettings.enemyMovementMode
        self._savedPlayerType: PlayerType        = self._gameState.playerType

        self._soundPatcher: Any = patch.object(SoundMachine, 'playSound', MagicMock())
        self._soundPatcher.start()

    def tearDown(self):
        self._soundPatcher.stop()
        self._gameSettings.enemyMovementMode = self._savedMode
        self._gameState.playerType           = self._savedPlayerType
        super().tearDown()

    def testClassicModeKeepsAllEnemiesStationary(self):
        """
        In Classic mode, neither turn actions nor real-time updates move any enemy.
        """
        self._gameSettings.enemyMovementMode = EnemyMovementMode.Classic
        self._gameState.playerType           = PlayerType.Emeritus

        quadrant:       Quadrant       = Quadrant(coordinates=Coordinates(2, 2))
        enterprise:     Enterprise     = Enterprise()
        klingon:        Klingon        = quadrant.addKlingon()
        commander:      Commander      = quadrant.addCommander()
        superCommander: SuperCommander = quadrant.addSuperCommander()

        klingon.moveInterval        = 1
        commander.moveInterval      = 1
        superCommander.moveInterval = 1
        klingon.firingInterval        = 999
        commander.firingInterval      = 999
        superCommander.firingInterval = 999

        self._quadrantMediator.enterQuadrant(quadrant=quadrant, enterprise=enterprise)

        initialKlingonPos:        Coordinates = klingon.gameCoordinates
        initialCommanderPos:      Coordinates = commander.gameCoordinates
        initialSuperCommanderPos: Coordinates = superCommander.gameCoordinates

        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)
        self._gameEngine.updateRealTimeClock(deltaTime=5.0)
        self._quadrantMediator.update(quadrant=quadrant)

        self.assertEqual(initialKlingonPos, klingon.gameCoordinates, 'Classic mode must not move Klingon')
        self.assertEqual(initialCommanderPos, commander.gameCoordinates, 'Classic mode must not move Commander')
        self.assertEqual(initialSuperCommanderPos, superCommander.gameCoordinates, 'Classic mode must not move SuperCommander')

    def testTurnBasedGoodMovesCommandersOnly(self):
        """
        In TurnBased mode on Good skill, Commander and SuperCommander move and
        preserve their SectorTypes while ordinary Klingon stays stationary.
        """
        self._gameSettings.enemyMovementMode = EnemyMovementMode.TurnBased
        self._gameState.playerType           = PlayerType.Good

        quadrant:       Quadrant       = Quadrant(coordinates=Coordinates(3, 3))
        klingon:        Klingon        = quadrant.addKlingon()
        commander:      Commander      = quadrant.addCommander()
        superCommander: SuperCommander = quadrant.addSuperCommander()

        initialKlingonPos:        Coordinates = klingon.gameCoordinates
        initialCommanderPos:      Coordinates = commander.gameCoordinates
        initialSuperCommanderPos: Coordinates = superCommander.gameCoordinates

        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)

        self.assertEqual(initialKlingonPos, klingon.gameCoordinates, 'Good skill must keep ordinary Klingon stationary')
        self.assertNotEqual(initialCommanderPos, commander.gameCoordinates, 'Commander should move on TurnBased step')
        self.assertNotEqual(initialSuperCommanderPos, superCommander.gameCoordinates, 'SuperCommander should move on TurnBased step')
        self.assertEqual(SectorType.COMMANDER, quadrant.getSector(commander.gameCoordinates).type)
        self.assertEqual(SectorType.SUPER_COMMANDER, quadrant.getSector(superCommander.gameCoordinates).type)

    def testTurnBasedExpertKlingonMovesOnlyWithCommander(self):
        """
        In TurnBased mode on Expert skill, Klingon moves while a Commander is
        present (preserving SectorType.KLINGON) and stops once the Commander is dead.
        """
        self._gameSettings.enemyMovementMode = EnemyMovementMode.TurnBased
        self._gameState.playerType           = PlayerType.Expert

        quadrant:  Quadrant  = Quadrant(coordinates=Coordinates(3, 4))
        klingon:   Klingon   = quadrant.addKlingon()
        commander: Commander = quadrant.addCommander()

        initialKlingonPos: Coordinates = klingon.gameCoordinates
        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)
        movedKlingonPos: Coordinates = klingon.gameCoordinates

        self.assertNotEqual(initialKlingonPos, movedKlingonPos, 'Expert skill with Commander present should move Klingon')
        self.assertEqual(SectorType.KLINGON, quadrant.getSector(movedKlingonPos).type, 'Moved Klingon must preserve SectorType.KLINGON')

        commander.power = 0.0
        quadrant.removeDeadEnemies()

        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)
        self.assertEqual(movedKlingonPos, klingon.gameCoordinates, 'Expert Klingon without Commander must stay stationary')

    def testTurnBasedEmeritusMovesLoneKlingon(self):
        """
        In TurnBased mode on Emeritus skill, a lone Klingon moves and preserves SectorType.KLINGON.
        """
        self._gameSettings.enemyMovementMode = EnemyMovementMode.TurnBased
        self._gameState.playerType           = PlayerType.Emeritus

        quadrant:          Quadrant    = Quadrant(coordinates=Coordinates(3, 5))
        klingon:           Klingon     = quadrant.addKlingon()
        initialKlingonPos: Coordinates = klingon.gameCoordinates

        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)

        self.assertNotEqual(initialKlingonPos, klingon.gameCoordinates, 'Emeritus Klingon must move even without Commander')
        self.assertEqual(SectorType.KLINGON, quadrant.getSector(klingon.gameCoordinates).type)

    def testRealTimeModeWaitsForIntervalAfterEnterQuadrant(self):
        """
        Entering a quadrant resets enemy timers to gameClock so RealTime mode
        does not teleport enemies on frame 1, then moves them once moveInterval elapses.
        """
        self._gameSettings.enemyMovementMode = EnemyMovementMode.RealTime
        self._gameState.playerType           = PlayerType.Good

        quadrant:   Quadrant   = Quadrant(coordinates=Coordinates(4, 4))
        enterprise: Enterprise = Enterprise()
        commander:  Commander  = quadrant.addCommander()

        # Advance gameClock before entering quadrant to simulate mid-game warp arrival
        self._gameEngine.updateRealTimeClock(deltaTime=ADVANCE_CLOCK_SECONDS)
        self._quadrantMediator.enterQuadrant(quadrant=quadrant, enterprise=enterprise, sectorCoordinates=Coordinates(1, 1))

        arrivalCommanderPos: Coordinates = commander.gameCoordinates

        # Frame 1 update right after entry must NOT move the Commander
        self._quadrantMediator._updateQuadrant(quadrant=quadrant)
        self.assertEqual(arrivalCommanderPos, commander.gameCoordinates, 'Commander must not teleport immediately on quadrant entry')

        # Advancing past moveInterval triggers RealTime movement (and TurnBased helper is a no-op)
        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)
        self.assertEqual(arrivalCommanderPos, commander.gameCoordinates, 'TurnBased advance must be a no-op in RealTime mode')

        self._gameEngine.updateRealTimeClock(deltaTime=float(commander.moveInterval + 2))
        self._quadrantMediator._updateQuadrant(quadrant=quadrant)
        self.assertNotEqual(arrivalCommanderPos, commander.gameCoordinates, 'Commander should move once moveInterval elapses in RealTime mode')

    def testBoxedInEnemyStaysPutWithoutHanging(self):
        """
        If all surrounding sectors are occupied, executeMove returns cleanly
        keeping the enemy in its current sector instead of looping forever.
        """
        self._gameSettings.enemyMovementMode = EnemyMovementMode.TurnBased
        self._gameState.playerType           = PlayerType.Good

        quadrant:  Quadrant    = Quadrant(coordinates=Coordinates(5, 5))
        commander: Commander   = quadrant.addCommander()
        pinnedPos: Coordinates = commander.gameCoordinates

        for rowIdx in range(1, QUADRANT_ROWS + 1):
            for colIdx in range(1, QUADRANT_COLUMNS + 1):
                coord: Coordinates = Coordinates(x=colIdx, y=rowIdx)
                if coord != pinnedPos:
                    sector: Sector = quadrant.getSector(coord)
                    sector.type = SectorType.STAR

        self._quadrantMediator.advanceTurnEnemyMovement(quadrant=quadrant)

        self.assertEqual(pinnedPos, commander.gameCoordinates, 'Boxed-in Commander must remain in place without hanging')
        self.assertEqual(SectorType.COMMANDER, quadrant.getSector(pinnedPos).type)

    @classmethod
    def _setupGame(cls):
        ProjectTestBase.resetSingletons()

        GameSettings()
        GameState()
        GameEngine()
        Intelligence()
        Computer()
        Galaxy()

        consoleSection: MessageConsoleSection = MessageConsoleSection(left=0, bottom=0, width=100, height=100)
        consoleProxy:   MessageConsoleProxy   = MessageConsoleProxy()
        consoleProxy.console = consoleSection

        QuadrantMediator()


def suite() -> TestSuite:

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestEnemyMovementMode))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
