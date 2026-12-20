
from typing import cast

from unittest import TestSuite
from unittest import main as unitTestMain

from pytrek.GameState import GameState
from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.MessageConsoleSection import MessageConsoleSection
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.GamePieceTypes import Enemy
from pytrek.gui.gamepieces.commander.Commander import Commander
from pytrek.gui.gamepieces.klingon.Klingon import Klingon
from pytrek.gui.gamepieces.supercommander.SuperCommander import SuperCommander

from pytrek.mediators.EnterprisePhaserMediator import EnterprisePhaserMediator
from pytrek.mediators.EnterpriseTorpedoMediator import EnterpriseTorpedoMediator

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Sector import Sector
from pytrek.model.SectorType import SectorType
from pytrek.model.Quadrant import Quadrant

from tests.ProjectTestBase import ProjectTestBase


class TestQuadrant(ProjectTestBase):
    """
    """
    def testInitialization(self):

        coordinates: Coordinates = Coordinates(1, 1)
        quadrant:    Quadrant    = Quadrant(coordinates=coordinates)

        self.assertIsNotNone(quadrant, 'Should initialize')

    def testGetRandomEmptySector(self):
        """
        """
        coordinates: Coordinates = Coordinates(1, 1)
        quadrant:    Quadrant = Quadrant(coordinates=coordinates)
        sector:      Sector   = quadrant.getRandomEmptySector()

        self.assertIsNotNone(sector, "Gotta get a sector back")
        self.assertEqual(sector.type, SectorType.EMPTY, "sector should be empty")

        self.logger.info(f'retrieved sector: {sector}')

    def testRemoveDeadEnemiesDecrementsCorrectCounters(self):
        """
        Verify removeDeadEnemies removes enemies with power <= 0, decrements
        the counter matching each enemy type, clears the sector, and never
        drives counts negative on repeated calls.
        """
        coordinates:    Coordinates    = Coordinates(5, 6)
        quadrant:       Quadrant       = Quadrant(coordinates=coordinates)
        klingon:        Klingon        = quadrant.addKlingon()
        commander:      Commander      = quadrant.addCommander()
        superCommander: SuperCommander = quadrant.addSuperCommander()

        klingon.power = -25.0
        commander.power = 0.0

        quadrant.removeDeadEnemies()

        self.assertEqual(0, quadrant.klingonCount, 'Dead Klingon should decrement klingonCount to 0')
        self.assertEqual(0, quadrant.commanderCount, 'Dead Commander should decrement commanderCount to 0')
        self.assertEqual(1, quadrant.superCommanderCount, 'Live SuperCommander should remain counted')
        self.assertEqual(0, len(quadrant.klingons), 'Dead Klingon should be removed from klingons list')
        self.assertEqual(0, len(quadrant.commanders), 'Dead Commander should be removed from commanders list')
        self.assertEqual(1, len(quadrant.superCommanders), 'Live SuperCommander should remain in list')

        klingonSector: Sector = quadrant.getSector(klingon.gameCoordinates)
        commanderSector: Sector = quadrant.getSector(commander.gameCoordinates)
        self.assertEqual(SectorType.EMPTY, klingonSector.type, 'Dead Klingon sector should be empty')
        self.assertIsNone(klingonSector.sprite, 'Dead Klingon sector sprite should be cleared')
        self.assertEqual(SectorType.EMPTY, commanderSector.type, 'Dead Commander sector should be empty')
        self.assertIsNone(commanderSector.sprite, 'Dead Commander sector sprite should be cleared')

        # Repeated cleanup must be idempotent and never drive counts negative
        quadrant.removeDeadEnemies()
        self.assertEqual(0, quadrant.klingonCount, 'Repeated cleanup must not drive klingonCount negative')
        self.assertEqual(0, quadrant.commanderCount, 'Repeated cleanup must not drive commanderCount negative')
        self.assertEqual(1, quadrant.superCommanderCount, 'Live SuperCommander must remain intact')
        self.assertGreater(superCommander.power, 0.0, 'Live SuperCommander should still have positive power')

    def testPhaserClearFinalizesPendingKillsInSync(self):
        """
        Verify EnterprisePhaserMediator.clear() finalizes pending kills so
        GameState.remainingKlingons and quadrant.klingonCount stay in sync.
        """
        self.resetSingletons()
        gameState: GameState = GameState()
        consoleProxy: MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        quadrant: Quadrant = Quadrant(coordinates=Coordinates(3, 3))
        klingon:  Klingon  = quadrant.addKlingon()
        beforeRemaining: int = gameState.remainingKlingons

        phaserMediator: EnterprisePhaserMediator = EnterprisePhaserMediator()
        klingon.power = 0.0
        phaserMediator._pendingKills.append(cast(Enemy, klingon))
        phaserMediator._pendingQuadrant = quadrant

        phaserMediator.clear()

        self.assertEqual(beforeRemaining - 1, gameState.remainingKlingons)
        self.assertEqual(0, quadrant.klingonCount)
        self.assertEqual(0, len(quadrant.klingons))

    def testTorpedoMediatorSkipsCleanupWithNoActiveTorpedoes(self):
        """
        Verify EnterpriseTorpedoMediator._handleTorpedoHits() does not
        prematurely remove pending Phaser kills when no torpedoes are active.
        """
        self.resetSingletons()
        consoleProxy: MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        quadrant:   Quadrant   = Quadrant(coordinates=Coordinates(4, 4))
        enterprise: Enterprise = Enterprise()
        quadrant.placeEnterprise(enterprise=enterprise, coordinates=Coordinates(1, 1))
        klingon: Klingon = quadrant.addKlingon()
        klingon.power = 0.0

        torpedoMediator: EnterpriseTorpedoMediator = EnterpriseTorpedoMediator()
        torpedoMediator._handleTorpedoHits(quadrant=quadrant)

        self.assertEqual(1, quadrant.klingonCount)
        self.assertEqual(1, len(quadrant.klingons))

    def testFindEmptyAdjacentSectorReturnsNeighbor(self):
        """
        Verifies findEmptyAdjacentSector returns an empty 8-way neighbor within
        1 sector of the center coordinates.
        """
        quadrant: Quadrant    = Quadrant(coordinates=Coordinates(2, 2))
        center:   Coordinates = Coordinates(x=4, y=4)

        neighbor: Sector | None = quadrant.findEmptyAdjacentSector(centerCoordinates=center)
        assert neighbor is not None, 'Should find an empty adjacent sector'
        self.assertEqual(SectorType.EMPTY, neighbor.type)
        self.assertLessEqual(abs(neighbor.coordinates.x - center.x), 1)
        self.assertLessEqual(abs(neighbor.coordinates.y - center.y), 1)
        self.assertNotEqual(center, neighbor.coordinates)

    def testFindEmptyAdjacentSectorReturnsNoneWhenBlocked(self):
        """
        Verifies findEmptyAdjacentSector returns None when all adjacent sectors
        are occupied.
        """
        quadrant: Quadrant    = Quadrant(coordinates=Coordinates(2, 2))
        center:   Coordinates = Coordinates(x=1, y=1)

        for neighborCoords in (Coordinates(x=2, y=1), Coordinates(x=1, y=2), Coordinates(x=2, y=2)):
            quadrant.getSector(neighborCoords).type = SectorType.STAR

        self.assertIsNone(quadrant.findEmptyAdjacentSector(centerCoordinates=center))


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestQuadrant))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
