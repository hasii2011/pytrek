
from typing import List

from unittest import TestSuite
from unittest import defaultTestLoader
from unittest import main as unitTestMain

from pytrek.Constants import GALAXY_COLUMNS
from pytrek.Constants import GALAXY_ROWS
from pytrek.Constants import MAX_KLINGONS_PER_QUADRANT
from pytrek.settings.GameSettings import GameSettings
from pytrek.GameState import GameState

from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import GalaxyState
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Galaxy import Galaxy


from tests.ProjectTestBase import ProjectTestBase


class TestGalaxy(ProjectTestBase):

    @classmethod
    def setUpClass(cls):
        ProjectTestBase.setUpClass()

    def setUp(self):
        super().setUp()

        ProjectTestBase.resetSingletons()

        # Set the flag prior to instantiating the Galaxy singleton
        self._gameSettings: GameSettings = GameSettings()
        self._gameSettings.collectKlingonQuadrantCoordinates = True

        self._gameState:    GameState    = GameState()
        self._galaxy:       Galaxy       = Galaxy()

        self.logger.info(f'setup:  {self._gameSettings.collectKlingonQuadrantCoordinates=}')

    def tearDown(self):
        super().tearDown()
        self._gameSettings.collectKlingonQuadrantCoordinates = False

    def testPlaceKlingonsInGalaxyCount(self):
        """
        Use the debug list created during initialization
        Assumes that the runtime debug flag 'collectKlingonQuadrantCoordinates' is set to True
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
            kCoordinates: Coordinates = coordinates
            quadrant: Quadrant = galaxy.getQuadrant(kCoordinates)
            self.assertNotEqual(0, quadrant.klingonCount, 'We should have some Klingons in this quadrant')
            self.logger.debug(f'{kCoordinates=} {quadrant.klingonCount=}')

    def testGetStarBaseCoordinates(self):

        self.assertNotEqual(0, self._gameState.starBaseCount, 'Should always have some StarBases')

        coordinates: Coordinates | None = self._galaxy.getStarBaseCoordinates()
        assert coordinates is not None, 'Should find a StarBase'
        self.assertTrue(self._galaxy.getQuadrant(coordinates).hasStarBase, 'Returned quadrant should have a StarBase')

    def testGetCommanderCoordinates(self):

        coordinates: Coordinates | None = self._galaxy.getCommanderCoordinates()
        if self._gameState.remainingCommanders == 0:
            self.assertIsNone(coordinates, 'No Commanders should yield None')
        else:
            assert coordinates is not None, 'Should find a Commander'
            self.assertGreater(self._galaxy.getQuadrant(coordinates).commanderCount, 0, 'Returned quadrant should have a Commander')

    def testQuadrantEnemyCapAndCommanderUniqueness(self):

        totalPlacedKlingons:        int = 0
        totalPlacedCommanders:      int = 0
        totalPlacedSuperCommanders: int = 0

        for rowIdx in range(1, GALAXY_ROWS + 1):
            for colIdx in range(1, GALAXY_COLUMNS + 1):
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

    def testFreezeAndThawStateRoundTrip(self):

        savedCurrentCoords: Coordinates = self._galaxy.currentQuadrant.coordinates
        savedKlingons:      int         = self._galaxy.currentQuadrant.klingonCount
        savedData:          GalaxyState = self._galaxy.freezeState()

        self.resetSingletons()
        GameSettings()
        GameState()
        reloadedGalaxy: Galaxy = Galaxy()
        reloadedGalaxy.thawState(galaxyData=savedData)

        self.assertEqual(savedCurrentCoords, reloadedGalaxy.currentQuadrant.coordinates)
        self.assertEqual(savedKlingons, reloadedGalaxy.currentQuadrant.klingonCount)

    def testFindNearestStarBaseReturnsNoneWhenEmpty(self):
        """
        Verifies findNearestStarBase returns None when no starbases remain in
        the galaxy.
        """
        for quadrantRow in self._galaxy.quadrants:
            for quadrant in quadrantRow:
                quadrant.removeStarBase()

        self.assertIsNone(self._galaxy.findNearestStarBase(origin=Coordinates(x=1, y=1)))

    def testFindNearestStarBaseSelectsClosest(self):
        """
        Verifies findNearestStarBase returns the closest starbase quadrant.
        """
        for quadrantRow in self._galaxy.quadrants:
            for quadrant in quadrantRow:
                quadrant.removeStarBase()

        farBaseCoords:  Coordinates = Coordinates(x=8, y=8)
        nearBaseCoords: Coordinates = Coordinates(x=2, y=3)
        self._galaxy.getQuadrant(farBaseCoords).addStarBase()
        self._galaxy.getQuadrant(nearBaseCoords).addStarBase()

        nearestQuadrant: Quadrant | None = self._galaxy.findNearestStarBase(origin=Coordinates(x=1, y=1))
        assert nearestQuadrant is not None, 'Should find nearest starbase'
        self.assertEqual(nearBaseCoords, nearestQuadrant.coordinates)


def suite() -> TestSuite:

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestGalaxy))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
