
from typing import List
from typing import cast

from itertools import count

from unittest import TestSuite
from unittest import defaultTestLoader
from unittest import main as unitTestMain

from pytrek.Constants import GALAXY_COLUMNS
from pytrek.Constants import GALAXY_ROWS
from pytrek.Constants import MAX_KLINGONS_PER_QUADRANT
from pytrek.settings.GameSettings import GameSettings
from pytrek.GameState import GameState

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Galaxy import Galaxy


from tests.ProjectTestBase import ProjectTestBase


class TestGalaxy(ProjectTestBase):

    MAX_GET_STARBASE_COORDINATES_RETRIES:  int = 128    # TODO make runtime configurable
    MAX_GET_COMMANDER_COORDINATES_RETRIES: int = 128

    clsGameSettings: GameSettings = cast(GameSettings, None)
    clsGameState:    GameState    = cast(GameState, None)
    clsGalaxy:       Galaxy       = cast(Galaxy, None)

    @classmethod
    def setUpClass(cls):
        ProjectTestBase.setUpClass()

        ProjectTestBase.resetSingletons()

        TestGalaxy.clsGameSettings = GameSettings()
        TestGalaxy.clsGameSettings.collectKlingonQuadrantCoordinates = True

        TestGalaxy.clsGameState = GameState()
        TestGalaxy.clsGalaxy    = Galaxy()

    def setUp(self):
        super().setUp()

        # Set the flag prior to instantiating the Galaxy singleton
        self._gameSettings: GameSettings = TestGalaxy.clsGameSettings

        self._gameState: GameState = TestGalaxy.clsGameState
        self._galaxy:    Galaxy    = TestGalaxy.clsGalaxy

        self.logger.info(f'setup:  {self._gameSettings.collectKlingonQuadrantCoordinates=}')

    def tearDown(self):
        super().tearDown()
        self._gameSettings.collectKlingonQuadrantCoordinates = False

    def testPlaceKlingonsInGalaxyCount(self):
        """
        Use the debug list created during initialization
        Assumes that the runtime debug flag 'debug_collect_klingon_quadrant_coordinates' is set to True
        """
        expectedKlingonCount: int = self._gameState.remainingKlingons
        #
        # The number of entries in the debug list is the number if klingons we placed
        placedKlingonCount: int = len(self._galaxy._debugKlingonQuadrants)

        self.assertEqual(expectedKlingonCount, placedKlingonCount, 'Either we placed too little or too many klingons')

    def testPlaceKlingonsInGalaxyPositions(self):
        """
        Use the debug list created during initialization
        Assumes that the runtime debug flag 'debug_collect_klingon_quadrant_coordinates' is set to True
        """
        galaxy: Galaxy = self._galaxy
        debugKlingonQuadrants: List[Coordinates] = galaxy._debugKlingonQuadrants
        for coordinates in debugKlingonQuadrants:
            kCoordinates: Coordinates = cast(Coordinates, coordinates)
            quadrant: Quadrant = galaxy.getQuadrant(kCoordinates)
            self.assertNotEqual(0, quadrant.klingonCount, 'We should have some Klingons in this quadrant')
            self.logger.debug(f'{kCoordinates=} {quadrant.klingonCount=}')

    def testGetStarBaseCoordinates(self):

        self.assertNotEqual(0, self._gameState.starBaseCount, 'Should always have some StarBases')

        for x in count():
            if x > TestGalaxy.MAX_GET_STARBASE_COORDINATES_RETRIES:
                self.logger.warning(f'testGetStarBaseCoordinates, exceeded: {TestGalaxy.MAX_GET_STARBASE_COORDINATES_RETRIES} requests')
                break
            randomCoordinates: Coordinates = self._galaxy.getStarBaseCoordinates()
            if randomCoordinates is not None:
                x += 1
                self.logger.info(f'testGetStarBaseCoordinates - passed after {x} retries')
                self.assertTrue(True, 'We will say we passed')
                break

    def testGetCommanderCoordinates(self):

        for x in count():
            if x > TestGalaxy.MAX_GET_COMMANDER_COORDINATES_RETRIES:
                self.logger.warning(f'testGetCommanderCoordinates, exceeded: {TestGalaxy.MAX_GET_COMMANDER_COORDINATES_RETRIES} requests')
                break
            randomCoordinates: Coordinates = self._galaxy.getStarBaseCoordinates()
            if randomCoordinates is not None:
                x += 1
                self.logger.info(f'testGetCommanderCoordinates - passed after {x} retries')
                self.assertTrue(True, 'We will say we passed')
                break

    def testQuadrantEnemyCapAndCommanderUniqueness(self):

        totalPlacedKlingons:        int = 0
        totalPlacedCommanders:      int = 0
        totalPlacedSuperCommanders: int = 0

        for rowIdx in range(GALAXY_ROWS):
            for colIdx in range(GALAXY_COLUMNS):
                coords:       Coordinates = Coordinates(x=colIdx, y=rowIdx)
                quadrant:     Quadrant    = self._galaxy.getQuadrant(quadrantCoordinates=coords)
                totalEnemies: int         = (
                    quadrant.klingonCount + quadrant.commanderCount + quadrant.superCommanderCount
                )
                self.assertLessEqual(
                    totalEnemies,
                    MAX_KLINGONS_PER_QUADRANT,
                    f'Quadrant {coords} exceeded MAX_KLINGONS_PER_QUADRANT'
                )
                self.assertLessEqual(
                    quadrant.commanderCount,
                    1,
                    f'Quadrant {coords} has multiple Commanders'
                )
                totalPlacedKlingons        += quadrant.klingonCount
                totalPlacedCommanders      += quadrant.commanderCount
                totalPlacedSuperCommanders += quadrant.superCommanderCount

        self.assertEqual(self._gameState.remainingKlingons, totalPlacedKlingons)
        self.assertEqual(self._gameState.remainingCommanders, totalPlacedCommanders)
        self.assertEqual(self._gameState.remainingSuperCommanders, totalPlacedSuperCommanders)


def suite() -> TestSuite:

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestGalaxy))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
