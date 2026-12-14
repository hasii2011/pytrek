
from typing import List
from typing import cast
from typing import Callable

from itertools import count

from statistics import median
from statistics import mean
from statistics import mode

from unittest import TestSuite
from unittest import defaultTestLoader
from unittest import main as unitTestMain

from pytrek.Constants import MAX_QUADRANT_X_COORDINATE
from pytrek.Constants import MAX_QUADRANT_Y_COORDINATE
from pytrek.Constants import MIN_QUADRANT_X_COORDINATE
from pytrek.Constants import MIN_QUADRANT_Y_COORDINATE
from pytrek.GameState import GameState
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.GameType import GameType
from pytrek.engine.Intelligence import CriticalHitDamage
from pytrek.engine.Intelligence import DEVICE_DAMAGE_WEIGHTS
from pytrek.engine.Intelligence import DEVICE_DAMAGE_WEIGHT_TOTAL
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.Intelligence import TractorBeamComputation
from pytrek.engine.PlayerType import PlayerType
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.gui.gamepieces.PlanetType import PlanetType

from pytrek.model.Coordinates import Coordinates
from pytrek.model.DataTypes import LRScanCoordinatesList
from pytrek.settings.Defaults import DEFAULT_GAME_LENGTH_FACTOR
from pytrek.settings.GameSettings import GameSettings
from pytrek.settings.TorpedoSpeeds import TorpedoSpeeds

from tests.ProjectTestBase import ProjectTestBase

ComputeCallBack = Callable[[PlayerType], float]


EXPECTED_SHORT_GAME_LENGTH:  float = 7.0
EXPECTED_MEDIUM_GAME_LENGTH: float = 14.0
EXPECTED_LONG_GAME_LENGTH:   float = 28.0


class TestIntelligence(ProjectTestBase):

    DEFAULT_GAME_LENGTH: float  = 210.00
    DEFAULT_AVERAGE:     float  = 7.0

    MAX_STAR_DATE_CALLS:          int = 7
    MAX_COORDINATES_COUNT:        int = 8
    NORTH_EDGE_COORDINATES_COUNT: int = 5

    SOUTH_EDGE_COORDINATES_COUNT: int = NORTH_EDGE_COORDINATES_COUNT
    EAST_EDGE_COORDINATES_COUNT:  int = SOUTH_EDGE_COORDINATES_COUNT
    WEST_EDGE_COORDINATES_COUNT:  int = EAST_EDGE_COORDINATES_COUNT

    NORTH_WEST_EDGE_COORDINATES_COUNT: int = 3
    NORTH_EAST_EDGE_COORDINATES_COUNT: int = NORTH_WEST_EDGE_COORDINATES_COUNT
    SOUTH_EAST_EDGE_COORDINATES_COUNT: int = NORTH_EAST_EDGE_COORDINATES_COUNT
    SOUTH_WEST_EDGE_COORDINATES_COUNT: int = SOUTH_EAST_EDGE_COORDINATES_COUNT

    GENERATE_KLINGON_COUNT_LOOP_COUNT: int = 250
    POWER_LOOP_COUNT:                  int = 250
    RANGE_TESTS_LOOP_COUNT:            int = 50
    MAX_STAR_BASE_CALLS:               int = 100
    EXPONENTIAL_RANDOM_MAX_CALLS:      int = 150
    BASE_ATTACK_INTERVAL_MAX_CALLS:    int = 150
    BASE_DESTROYED_INTERVAL_MAX_CALLS: int = 150

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

    def setUp(self):
        super().setUp()

        self._gameEngine:   GameEngine   = GameEngine()
        self._gameSettings: GameSettings = GameSettings()
        self._gameState:    GameState    = GameState()
        self.smarty:        Intelligence = Intelligence()

        self._savePlayerType:       PlayerType = self._gameSettings.playerType
        self._saveGameType:         GameType   = self._gameSettings.gameType
        self._saveGameLengthFactor: float      = self._gameSettings.gameLengthFactor

        self._gameSettings.gameLengthFactor = DEFAULT_GAME_LENGTH_FACTOR

        self._powerTestPlayerType: PlayerType = cast(PlayerType, None)  # noqa

    def tearDown(self):
        super().tearDown()
        self._gameSettings.playerType       = self._savePlayerType
        self._gameSettings.gameType         = self._saveGameType
        self._gameSettings.gameLengthFactor = self._saveGameLengthFactor

    def testDetermineIfWarpEngineAreDamaged(self):
        """
        At warp 8 moving 8 quadrants, 48% probability that your engines will be damaged

        """
        fudgeFactor:         int   = 100
        probability:         float = 0.47
        loopCount:           int = 10000
        minExpectedFailures: int = round(loopCount * probability) - fudgeFactor

        damagedCounter: int = 0
        for x in range(10000):
            damaged: bool = self.smarty.areWarpEngineAreDamaged(warpFactor=8, distance=8)
            if damaged is True:
                damagedCounter += 1

        self.assertGreaterEqual(damagedCounter, minExpectedFailures, '47% chance')

    def testGetRandomSectorCoordinates(self):
        """"""
        coordinates: Coordinates = self.smarty.generateSectorCoordinates()
        self.assertIsNotNone(coordinates, "Should not be null")
        self.logger.info("random coordinates: '%s'", coordinates)

        bogusCoordinate = Coordinates(-1, -1)

        self.assertNotEqual(coordinates, bogusCoordinate, "Not truly initializing random coordinates")

    def testInitialKlingonCountPlayerTypeNoviceGameTypeShort(self):

        medianCount: float = self._runKlingonCountTest(gameType=GameType.Short, playerType=PlayerType.Novice)

        ans: bool = (medianCount >= 2.0) and (medianCount <= 4.0)

        self.assertTrue(ans, f'We are not in range: {medianCount=}')

    def testInitialKlingonCountPlayerTypeEmeritusGameTypeLong(self):

        medianCount: float = self._runKlingonCountTest(gameType=GameType.Long, playerType=PlayerType.Emeritus)

        ans: bool = (medianCount >= 135.0) and (medianCount <= 165.0)

        self.assertTrue(ans, f'We are not in range: {medianCount=}')

    def testInitialKlingonCountPlayerTypeGoodGameTypeMedium(self):

        medianCount: float = self._runKlingonCountTest(gameType=GameType.Medium, playerType=PlayerType.Good)

        ans: bool = (medianCount >= 24.0) and (medianCount <= 34.0)

        self.assertTrue(ans, f'We are not in range: {medianCount=}')

    def testGenerateInitialKlingonCountNeverZeroOrNegative(self):

        for gameType in GameType:
            for playerType in PlayerType:
                for loopIdx in range(100):
                    klingonCount: int = self.smarty.generateInitialKlingonCount(gameType=gameType, playerType=playerType)
                    self.assertGreaterEqual(klingonCount, 2, f'Too few Klingons for {gameType} {playerType}')

    def testGenerateInitialCommanderCountBounds(self):

        maximumCommanders: int = self._gameSettings.maximumCommanders
        for gameType in GameType:
            for playerType in PlayerType:
                for loopIdx in range(100):
                    klingonCount:   int = self.smarty.generateInitialKlingonCount(gameType=gameType, playerType=playerType)
                    commanderCount: int = self.smarty.generateInitialCommanderCount(
                        playerType=playerType,
                        generatedKlingons=klingonCount
                    )
                    self.assertGreaterEqual(commanderCount, playerType.value, f'Below skill floor for {playerType}')
                    self.assertLessEqual(commanderCount, maximumCommanders, f'Exceeded maximumCommanders for {playerType}')

    def testGetGameInitialTimeShort(self):
        """"""
        settings: GameSettings = self._gameSettings

        settings.gameType = GameType.Short

        gameTime: float = self.smarty.generateInitialGameTime()

        self.assertIsNotNone(gameTime, 'I need some time value back')
        self.assertEqual(EXPECTED_SHORT_GAME_LENGTH, gameTime, 'Looks like game length factor changed')

    def testGetInitialGameTimeLong(self):
        """"""
        settings: GameSettings = self._gameSettings

        settings.gameType = GameType.Long

        gameTime: float = self.smarty.generateInitialGameTime()

        self.assertIsNotNone(gameTime, 'I need some time value back')
        self.assertEqual(EXPECTED_LONG_GAME_LENGTH, gameTime, 'Looks like game length factor changed')

    def testGetInitialGameTimeMedium(self):
        """"""
        settings: GameSettings = self._gameSettings

        settings.gameType = GameType.Medium

        gameTime: float = self.smarty.generateInitialGameTime()

        self.assertIsNotNone(gameTime, 'I need some time value back')
        self.assertEqual(EXPECTED_MEDIUM_GAME_LENGTH, gameTime, 'Looks like game length factor changed')

    def testGetInitialStarDate(self):

        for x in range(0, TestIntelligence.MAX_STAR_DATE_CALLS):
            starDate: int = self.smarty.generateInitialStarDate()
            self.assertIsNotNone(starDate)
            self.assertGreater(starDate, 0, "No such thing as a 0 star date")
            self.logger.debug(f"Initial StarDate '{starDate}'")

    def testGenerateAdjacentCoordinatesBase(self):
        """
        No need to test value of coordinates that is done by another unit test
        """
        baseCoordinates: Coordinates = Coordinates(x=4, y=4)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.MAX_COORDINATES_COUNT, len(coordinateList), "We should get all directional coordinates")

    def testGenerateAdjacentCoordinatesNorth(self):
        """
        Place center quadrant on northern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=4, y=MIN_QUADRANT_Y_COORDINATE)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.NORTH_EDGE_COORDINATES_COUNT, len(coordinateList), "We should get all directional coordinates")

    def testGenerateAdjacentCoordinatesSouth(self):
        """
        Place center quadrant on southern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=4, y=MAX_QUADRANT_Y_COORDINATE)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.SOUTH_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testGenerateAdjacentCoordinatesEast(self):
        """
        Place center quadrant on eastern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=MAX_QUADRANT_X_COORDINATE, y=4)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.EAST_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testGenerateAdjacentCoordinatesWest(self):
        """
        Place center quadrant on western edge
        """
        baseCoordinates: Coordinates = Coordinates(x=MIN_QUADRANT_X_COORDINATE, y=4)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.WEST_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testGenerateAdjacentCoordinatesNorthWest(self):
        """
        Place center quadrant on northwestern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=MIN_QUADRANT_X_COORDINATE, y=MIN_QUADRANT_Y_COORDINATE)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.NORTH_WEST_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testGenerateAdjacentCoordinatesNorthEast(self):
        """
        Place center quadrant on northeastern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=MAX_QUADRANT_X_COORDINATE, y=MIN_QUADRANT_Y_COORDINATE)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.NORTH_EAST_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testGenerateAdjacentCoordinatesSouthEast(self):
        """
        Place center quadrant on southeastern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=MAX_QUADRANT_X_COORDINATE, y=MAX_QUADRANT_Y_COORDINATE)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.SOUTH_EAST_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testGenerateAdjacentCoordinatesSouthWest(self):
        """
        Place center quadrant on southwestern edge
        """
        baseCoordinates: Coordinates = Coordinates(x=MIN_QUADRANT_X_COORDINATE, y=MAX_QUADRANT_Y_COORDINATE)

        coordinateList: LRScanCoordinatesList = self.smarty.generateAdjacentCoordinates(centerCoordinates=baseCoordinates)

        self.assertIsNotNone(coordinateList)
        self.assertEqual(TestIntelligence.SOUTH_WEST_EDGE_COORDINATES_COUNT, len(coordinateList), "We should not get all directional coordinates")

    def testRand(self):

        for x in range(0, 100):
            ans = self.smarty.rand()

            self.logger.debug(f"testRand - Iteration {x}, answer is {ans}")
            self.assertTrue(0 < ans < 0.999999)

    def testRandomFloat(self):

        for x in range(0, 99):
            answer: float = self.smarty.randomFloat()
            self.logger.debug(f'testRandomFloat - Iteration {x}, {answer=}')

            self.assertGreater(answer, 0.0, 'Follow the specification please')
            self.assertLess(answer, 1.0, 'Follow the specification please')

    def testComputePlanetsInGalaxy(self):
        maxPlanets: int = self._gameSettings.maximumPlanets
        for x in range(0, 10):
            answer: int = self.smarty.generateInitialPlanetCount()
            self.logger.debug(f'testComputePlanetsInGalaxy1 - Iteration {x}, {answer=}')
            self.assertLessEqual(answer, maxPlanets, 'We cannot have too many')

    def testComputeKlingonFiringInterval(self):

        minFiringInterval: int = self._gameSettings.minKlingonFiringInterval
        maxFiringInterval: int = self._gameSettings.maxKlingonFiringInterval

        playerType: PlayerType = self._gameSettings.playerType
        skillScale:      int   = 6 - playerType.value

        for x in range(0, 100):
            ans: int = self.smarty.computeKlingonFiringInterval()
            self.assertGreaterEqual(ans, minFiringInterval * skillScale, 'Cannot be below the min')
            self.assertLessEqual(ans, maxFiringInterval * skillScale, 'Cannot be above the  max')
            self.logger.debug(f'Random klingon firing interval: {ans}')

    def testComputeCommanderFiringInterval(self):

        minFiringInterval: int = self._gameSettings.minCommanderFiringInterval
        maxFiringInterval: int = self._gameSettings.maxCommanderFiringInterval

        generatedFiringIntervals: List[int] = []

        playerType: PlayerType = self._gameSettings.playerType
        skillScale: int = 6 - playerType.value

        for x in range(0, 100):
            ans: int = self.smarty.computeCommanderFiringInterval()
            generatedFiringIntervals.append(ans)
            self.assertGreaterEqual(ans, minFiringInterval * skillScale, 'Cannot be below the min')
            self.assertLessEqual(ans, maxFiringInterval * skillScale, 'Cannot be above the  max')

        medianCount: int = self._toInt(median(generatedFiringIntervals))
        meanCount:   int = self._toInt(mean(generatedFiringIntervals))
        modeCount:   int = mode(generatedFiringIntervals)

        minValue: int = min(generatedFiringIntervals)
        maxValue: int = max(generatedFiringIntervals)
        statsStr: str = (
            f'median={medianCount} average={meanCount} mode={modeCount} {minValue=} {maxValue=}'
        )
        self.logger.info(statsStr)

        expectedMinValue: int = self._gameSettings.minCommanderFiringInterval * skillScale
        expectedMaxValue: int = self._gameSettings.maxCommanderFiringInterval * skillScale

        self.assertEqual(expectedMinValue, minValue, 'We are below the expected value')
        self.assertEqual(expectedMaxValue, maxValue, 'We are above the expected value')

    def testEnemyFiringIntervalSkillScaling(self):
        """
        Issue #149 - enemies seem to fire too fast.

        Firing intervals must be scaled by the player's skill level:
        lower skill levels must produce (much) longer enemy firing intervals
        than higher skill levels.
        """

        savePlayerType: PlayerType = self._gameSettings.playerType

        try:
            emeritusMaxKlingonInterval:   int = self._gameSettings.maxKlingonFiringInterval
            emeritusMaxCommanderInterval: int = self._gameSettings.maxCommanderFiringInterval
            emeritusMaxScInterval:        int = self._gameSettings.maxSuperCommanderFiringInterval

            self._gameSettings.playerType = PlayerType.Novice

            for x in range(0, 100):
                klingonInterval   = self.smarty.computeKlingonFiringInterval()
                commanderInterval = self.smarty.computeCommanderFiringInterval()
                scInterval        = self.smarty.computeSuperCommanderFiringInterval()

                # Novice => scale of 5; every interval is 5x the configured bounds
                self.assertGreaterEqual(klingonInterval, self._gameSettings.minKlingonFiringInterval * 5)
                self.assertLessEqual(klingonInterval, emeritusMaxKlingonInterval * 5)
                self.assertGreaterEqual(commanderInterval, self._gameSettings.minCommanderFiringInterval * 5)
                self.assertLessEqual(commanderInterval, emeritusMaxCommanderInterval * 5)
                self.assertGreaterEqual(scInterval, self._gameSettings.minSuperCommanderFiringInterval * 5)
                self.assertLessEqual(scInterval, emeritusMaxScInterval * 5)

        finally:
            self._gameSettings.playerType = savePlayerType

    def testEmeritusFiringIntervalSkillScaling(self):

        savePlayerType: PlayerType = self._gameSettings.playerType

        try:
            self._gameSettings.playerType = PlayerType.Emeritus
            emeritusMaxKlingonInterval:   int = self._gameSettings.maxKlingonFiringInterval
            emeritusMaxCommanderInterval: int = self._gameSettings.maxCommanderFiringInterval
            emeritusMaxScInterval:        int = self._gameSettings.maxSuperCommanderFiringInterval

            for x in range(0, 100):
                klingonInterval:   int = self.smarty.computeKlingonFiringInterval()
                commanderInterval: int = self.smarty.computeCommanderFiringInterval()
                scInterval:        int = self.smarty.computeSuperCommanderFiringInterval()

                # Emeritus => scale of 1; raw configured bounds, unscaled
                self.assertGreaterEqual(klingonInterval, self._gameSettings.minKlingonFiringInterval)
                self.assertLessEqual(klingonInterval, emeritusMaxKlingonInterval)
                self.assertGreaterEqual(commanderInterval, self._gameSettings.minCommanderFiringInterval)
                self.assertLessEqual(commanderInterval, emeritusMaxCommanderInterval)
                self.assertGreaterEqual(scInterval, self._gameSettings.minSuperCommanderFiringInterval)
                self.assertLessEqual(scInterval, emeritusMaxScInterval)

        finally:
            self._gameSettings.playerType = savePlayerType

    def testNoviceMinimumFiringIntervalSkillScaling(self):

        savePlayerType: PlayerType = self._gameSettings.playerType

        try:
            # A Novice's minimum firing interval must be at least as long as an
            # Emeritus' maximum; enemies must fire strictly less often at lower
            # skill levels.
            self._gameSettings.playerType = PlayerType.Novice

            emeritusMaxKlingonInterval:   int = self._gameSettings.maxKlingonFiringInterval
            emeritusMaxCommanderInterval: int = self._gameSettings.maxCommanderFiringInterval
            emeritusMaxScInterval:        int = self._gameSettings.maxSuperCommanderFiringInterval

            self.assertGreaterEqual(
                self.smarty.computeKlingonFiringInterval(), emeritusMaxKlingonInterval
            )
            self.assertGreaterEqual(
                self.smarty.computeCommanderFiringInterval(), emeritusMaxCommanderInterval
            )
            self.assertGreaterEqual(
                self.smarty.computeSuperCommanderFiringInterval(), emeritusMaxScInterval
            )

        finally:
            self._gameSettings.playerType = savePlayerType

    def testComputeSuperCommanderMoveInterval(self):

        minMoveInterval: int = self._gameSettings.minSuperCommanderMoveInterval
        maxMoveInterval: int = self._gameSettings.maxSuperCommanderMoveInterval

        generatedMoveIntervals: List[int] = []

        for x in range(0, 150):
            ans: int = self.smarty.computeSuperCommanderMoveInterval()
            generatedMoveIntervals.append(ans)
            self.assertGreaterEqual(ans, minMoveInterval, 'Cannot be below the min')
            self.assertLessEqual(ans, maxMoveInterval, 'Cannot be above the  max')

        medianCount: int = self._toInt(median(generatedMoveIntervals))
        meanCount:   int = self._toInt(mean(generatedMoveIntervals))
        modeCount:   int = mode(generatedMoveIntervals)

        minValue: int = min(generatedMoveIntervals)
        maxValue: int = max(generatedMoveIntervals)
        statsStr: str = (
            f'median={medianCount} average={meanCount} mode={modeCount} {minValue=} {maxValue=}'
        )
        self.logger.info(statsStr)

        expectedMinValue: int = self._gameSettings.minSuperCommanderMoveInterval
        expectedMaxValue: int = self._gameSettings.maxSuperCommanderMoveInterval

        self.assertEqual(expectedMinValue, minValue, 'We are below the expected value')
        self.assertEqual(expectedMaxValue, maxValue, 'We are above the expected value')

    def testComputeRandomPlanetType(self):
        for x in range(0, 10):
            planetType: PlanetType = self.smarty.computeRandomPlanetType()
            self.logger.debug(f'Random Choice: {planetType}')

    def testComputeCommanderPowerNovicePlayer(self):

        self._powerTestPlayerType = PlayerType.Novice
        for x in range(TestIntelligence.RANGE_TESTS_LOOP_COUNT):
            medianStatistic: float = self._runPowerTest(computeCallback=self.smarty.computeCommanderPower)
            ans:              bool = (medianStatistic > 1149.0) and (medianStatistic < 1252.0)

            self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeCommanderPowerEmeritusPlayer(self):

        self._powerTestPlayerType = PlayerType.Emeritus

        for x in range(TestIntelligence.RANGE_TESTS_LOOP_COUNT):
            medianStatistic: float = self._runPowerTest(computeCallback=self.smarty.computeCommanderPower)
            ans:             bool  = (medianStatistic >= 1348.0) and (medianStatistic <= 1452.0)

            self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeCommanderPowerGoodPlayer(self):

        self._powerTestPlayerType = PlayerType.Good

        for x in range(TestIntelligence.RANGE_TESTS_LOOP_COUNT):
            medianStatistic: float = self._runPowerTest(computeCallback=self.smarty.computeCommanderPower)
            ans:             bool = (medianStatistic >= 1248.0) and (medianStatistic <= 1349.0)

            self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeSuperCommanderPowerEmeritusPlayer(self):

        self._powerTestPlayerType = PlayerType.Emeritus

        for x in range(TestIntelligence.RANGE_TESTS_LOOP_COUNT):
            medianStatistic: float = self._runPowerTest(computeCallback=self.smarty.computeCommanderPower)
            ans:             bool = (medianStatistic > 1289.0) and (medianStatistic < 1452.0)
            self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeSuperCommanderPowerExpertPlayer(self):

        self._powerTestPlayerType = PlayerType.Expert

        for x in range(TestIntelligence.RANGE_TESTS_LOOP_COUNT):
            medianStatistic: float = self._runPowerTest(computeCallback=self.smarty.computeCommanderPower)
            ans:              bool = (medianStatistic >= 1300.0) and (medianStatistic <= 1402.0)
            self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeCommanderMoveInterval(self):

        generatedMoveIntervals: List[int] = []
        for x in range(250):
            moveInterval: int = self.smarty.computeCommanderMoveInterval()
            generatedMoveIntervals.append(moveInterval)

        medianCount: int = self._toInt(median(generatedMoveIntervals))
        meanCount:   int = self._toInt(mean(generatedMoveIntervals))
        modeCount:   int = mode(generatedMoveIntervals)

        minValue: int = min(generatedMoveIntervals)
        maxValue: int = max(generatedMoveIntervals)
        statsStr: str = (
            f'median={medianCount} average={meanCount} mode={modeCount} {minValue=} {maxValue=}'
        )
        self.logger.info(statsStr)

        expectedMinValue: int = self._gameSettings.minCommanderMoveInterval
        expectedMaxValue: int = self._gameSettings.maxCommanderMoveInterval

        self.assertEqual(expectedMinValue, minValue, 'We are below the expected value')
        self.assertEqual(expectedMaxValue, maxValue, 'We are above the expected value')

    def testComputeKlingonMoveInterval(self):

        generatedMoveIntervals: List[int] = []

        for x in range(250):
            moveInterval: int = self.smarty.computeKlingonMoveInterval()
            generatedMoveIntervals.append(moveInterval)

        medianCount: int = self._toInt(median(generatedMoveIntervals))
        meanCount:   int = self._toInt(mean(generatedMoveIntervals))
        modeCount:   int = mode(generatedMoveIntervals)

        minValue: int = min(generatedMoveIntervals)
        maxValue: int = max(generatedMoveIntervals)
        statsStr: str = (
            f'median={medianCount} average={meanCount} mode={modeCount} {minValue=} {maxValue=}'
        )
        self.logger.info(statsStr)

        expectedMinValue: int = self._gameSettings.minKlingonMoveInterval
        expectedMaxValue: int = self._gameSettings.maxKlingonMoveInterval

        self.assertEqual(expectedMinValue, minValue, 'We are below the expected value')
        self.assertEqual(expectedMaxValue, maxValue, 'We are above the expected value')

    def testGetEmeritusTorpedoSpeeds(self):

        tp: TorpedoSpeeds = self.smarty.getTorpedoSpeeds(playerType=PlayerType.Emeritus)

        self.assertEqual(PlayerType.Emeritus, tp.playerType, 'Looks like we got the wrong settings')

    def testGenerateInitialStarBaseCount(self):

        minimumStarBases: int = self._gameSettings.minimumStarBases
        maximumStarBases: int = self._gameSettings.maximumStarBases

        generatedCount: List[int] = []
        for x in range(0, TestIntelligence.MAX_STAR_BASE_CALLS):
            starBaseCount: int = self.smarty.generateInitialStarBaseCount()

            self.assertLessEqual(starBaseCount, maximumStarBases,    'Too many StarBases generated')
            self.assertGreaterEqual(starBaseCount, minimumStarBases, 'Too few StarBases generated')
            generatedCount.append(starBaseCount)

        medianStatistic: float = median(generatedCount)
        meanStatistic:   float = mean(generatedCount)
        modeStatistic:   float = mode(generatedCount)

        statsStr: str = (
            f'Initial StarBase count statistics: '
            f'median={medianStatistic:.2f} average={meanStatistic:.2f} mode={modeStatistic:.2f}'
        )
        self.logger.info(statsStr)

    def testExponentialRandom(self):

        self.logger.info(f"DEFAULT: {TestIntelligence.DEFAULT_AVERAGE}")

        for x in range(0, TestIntelligence.EXPONENTIAL_RANDOM_MAX_CALLS):
            ans: float = self.smarty.exponentialRandom(TestIntelligence.DEFAULT_AVERAGE)
            self.assertGreater(11924.00, ans, 'Average failed upper bound')

    def testExponentialRandomFiftySix(self):
        for x in range(0, TestIntelligence.EXPONENTIAL_RANDOM_MAX_CALLS):
            ans2: float = self.smarty.exponentialRandom(56.0)
            self.assertGreater(903.00, ans2, 'Random 56 failed upper bound')

    def testExponentialRandomLongerGameTime(self):

        self._gameSettings.gameType = GameType.Long
        initGameTime: float = self.smarty.generateInitialGameTime()

        for x in range(0, TestIntelligence.EXPONENTIAL_RANDOM_MAX_CALLS):
            ans: float = self.smarty.exponentialRandom(initGameTime)
            self.assertGreater(21286.00, ans, 'Longer Game Time failed upper bound')

    def testComputeBaseAttackInterval(self):

        intervals: List[float] = []
        for x in count():
            if x > TestIntelligence.BASE_ATTACK_INTERVAL_MAX_CALLS:
                break
            initialGameTime: float = self.smarty.generateInitialGameTime()
            interval:        float = self.smarty.computeBaseAttackInterval(remainingGameTime=initialGameTime)
            intervals.append(interval)

        medianStatistic: float = median(intervals)
        meanStatistic:   float = mean(intervals)
        modeStatistic:   float = mode(intervals)

        statsStr: str = (
            f'Base Attack Interval: '
            f'median={medianStatistic:.2f} average={meanStatistic:.2f} mode={modeStatistic:.2f}'
        )
        self.logger.info(statsStr)

        ans: bool = (medianStatistic > 0.7) and (medianStatistic < 4.5)
        self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeBaseDestroyedInterval(self):
        intervals: List[float] = []
        for x in count():
            if x > TestIntelligence.BASE_DESTROYED_INTERVAL_MAX_CALLS:
                break
            interval:        float = self.smarty.computeBaseDestroyedInterval()
            intervals.append(interval)

        medianStatistic: float = median(intervals)
        meanStatistic:   float = mean(intervals)
        modeStatistic:   float = mode(intervals)

        statsStr: str = (
            f'BaseDestroyedInterval: '
            f'median={medianStatistic:.2f} average={meanStatistic:.2f} mode={modeStatistic:.2f}'
        )
        self.logger.info(statsStr)

        ans: bool = (medianStatistic > 2.0) and (medianStatistic < 4.0)
        self.assertTrue(ans, f'We are not in range: {medianStatistic=}')

    def testComputeTractorBeamFactors(self):

        expendedEnergy: float = 200.00

        factors: TractorBeamComputation = self.smarty.computeTractorBeamFactors(energy=expendedEnergy)

        self.assertTrue(6.0 <= factors.warpFactor <= 8.0, msg='The answer is not close enough')

    def testCanKlingonMoveInQuadrantNovice(self):
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Novice, commanderPresent=False),
            'Klingon should not move on Novice without Commander'
        )
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Novice, commanderPresent=True),
            'Klingon should not move on Novice even with Commander'
        )

    def testCanKlingonMoveInQuadrantFair(self):
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Fair, commanderPresent=False),
            'Klingon should not move on Fair without Commander'
        )
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Fair, commanderPresent=True),
            'Klingon should not move on Fair even with Commander'
        )

    def testCanKlingonMoveInQuadrantGood(self):
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Good, commanderPresent=False),
            'Klingon should not move on Good without Commander'
        )
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Good, commanderPresent=True),
            'Klingon should not move on Good even with Commander'
        )

    def testCanKlingonMoveInQuadrantExpert(self):
        self.assertFalse(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Expert, commanderPresent=False),
            'Klingon should not move on Expert without a Commander in the quadrant'
        )
        self.assertTrue(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Expert, commanderPresent=True),
            'Klingon should move on Expert when a Commander is in the quadrant'
        )

    def testCanKlingonMoveInQuadrantEmeritus(self):
        self.assertTrue(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Emeritus, commanderPresent=False),
            'Klingon should move on Emeritus without a Commander'
        )
        self.assertTrue(
            self.smarty.canKlingonMoveInQuadrant(playerType=PlayerType.Emeritus, commanderPresent=True),
            'Klingon should move on Emeritus with a Commander'
        )

    def testDeviceDamageWeightsSumToTotal(self):

        weightTotal: int = 0
        for _, weight in DEVICE_DAMAGE_WEIGHTS:
            weightTotal += weight
        self.assertEqual(DEVICE_DAMAGE_WEIGHT_TOTAL, weightTotal, 'SST2K device weight table must sum to 1000')

    def testSelectRandomDeviceToDamageReturnsValidDeviceType(self):

        validTypes: List[DeviceType] = []
        for deviceType, _ in DEVICE_DAMAGE_WEIGHTS:
            validTypes.append(deviceType)

        for _ in range(200):
            chosen: DeviceType = self.smarty.selectRandomDeviceToDamage()
            self.assertIn(chosen, validTypes)

    def testComputeCriticalHitDamageBelowThresholdReturnsEmpty(self):

        self.assertEqual([], self.smarty.computeCriticalHitDamage(hitValue=0.0, playerType=PlayerType.Emeritus))
        self.assertEqual([], self.smarty.computeCriticalHitDamage(hitValue=-50.0, playerType=PlayerType.Emeritus))
        self.assertEqual([], self.smarty.computeCriticalHitDamage(hitValue=10.0, playerType=PlayerType.Emeritus))

    def testComputeCriticalHitDamageHighHitDamagesDevices(self):

        # For Good (skill=3), max threshold is (275 - 75) * 1.5 = 300; hitValue=1200 always triggers >= 2 devices
        hits: List[CriticalHitDamage] = self.smarty.computeCriticalHitDamage(hitValue=1200.0, playerType=PlayerType.Good)
        self.assertGreaterEqual(len(hits), 2, 'Large hit should damage multiple devices')
        for entry in hits:
            self.assertIsInstance(entry.deviceType, DeviceType)
            self.assertGreater(entry.extraDamage, 0.0)

    def _runKlingonCountTest(self, gameType: GameType, playerType: PlayerType) -> float:

        gameState:    GameState    = self._gameState
        intelligence: Intelligence = self.smarty

        generatedCount: List[int] = []
        for x in range(TestIntelligence.GENERATE_KLINGON_COUNT_LOOP_COUNT):

            klingonCount = intelligence.generateInitialKlingonCount(gameType=gameType, playerType=playerType)
            generatedCount.append(klingonCount)

        medianCount: float = median(generatedCount)
        meanCount:   float = mean(generatedCount)
        modeCount:   float = mode(generatedCount)

        statsStr: str = (
            f' {gameState.playerType} {gameState.gameType} '
            f'median={medianCount} average={meanCount} mode={modeCount}'
        )
        self.logger.info(statsStr)

        return medianCount

    def _runPowerTest(self, computeCallback: ComputeCallBack):

        generatedPower: List[float] = []

        for x in range(TestIntelligence.POWER_LOOP_COUNT):

            commanderPower: float = computeCallback(self._powerTestPlayerType)

            generatedPower.append(commanderPower)

        medianStatistic: float = median(generatedPower)
        meanStatistic:   float = mean(generatedPower)
        modeStatistic:   float = mode(generatedPower)

        statsStr: str = (
            f' {self._gameState.playerType} '
            f'median={medianStatistic:.2f} average={meanStatistic:.2f} mode={modeStatistic:.2f}'
        )
        self.logger.info(statsStr)

        return medianStatistic

    # def _runSuperCommanderCountTest(self, playerType: PlayerType, klingonCount: int, expectedSuperCommanderCount: int, assertionMsg: str):
    #
    #     actualSuperCommanderCount: int = self.smarty.generateInitialSuperCommanderCount(playerType=playerType, numberOfKlingons=klingonCount)
    #
    #     self.assertEqual(expectedSuperCommanderCount, actualSuperCommanderCount, assertionMsg)

    def _toInt(self, floatValue: float) -> int:
        return round(floatValue)



def suite() -> TestSuite:

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestIntelligence))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
