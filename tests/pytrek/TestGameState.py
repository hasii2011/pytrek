
from typing import cast

from json import dumps as jsonDumps
from json import loads as jsonLoads
from pathlib import Path
from unittest import TestSuite
from unittest import defaultTestLoader
from unittest import main as unitTestMain

from pytrek.Constants import DEPLETED_ENEMIES_REMAINING_TIME
from pytrek.Constants import FREEZE_FILE_SUFFIX
from pytrek.engine.ShipCondition import ShipCondition
from pytrek.engine.GameType import GameType
from pytrek.engine.PlayerType import PlayerType

from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import MissionState

from tests.ProjectTestBase import ProjectTestBase

from pytrek.GameState import GAME_STATE_FILE_NAME
from pytrek.GameState import GameState


TEST_GAME_STATE: str = """
{
    "energy": 7777,
    "shieldEnergy": 6666,
    "inTime": 512.0,
    "opTime": 0.0,
    "starDate": 20797,
    "initialGameTime": 512.0,
    "remainingGameTime": 512.0,
    "remainingResources": 82432.0,
    "remainingKlingons": 78,
    "remainingCommanders": 15,
    "remainingSuperCommanders": 8,
    "torpedoCount": 8888,
    "warpFactor": 5,
    "baseAttackUnderway": false,
    "shipCondition": "Docked",
    "playerType": "Emeritus",
    "gameType": "Short",
    "currentQuadrantCoordinates": {
        "x": 6,
        "y": 6
    },
    "currentSectorCoordinates": {
        "x": 7,
        "y": 7
    },
    "starBaseCount": 4,
    "planetCount": 10,
    "helpCalls": 0
}
"""


class TestGameState(ProjectTestBase):

    # TEST_PICKLE_FILENAME: str = 'GameStats.json'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        gState: GameState = GameState()

        fqFileName: Path = gState.gameStateFileName

        if Path.exists(fqFileName) is True:
            fqFileName.rename(f'{fqFileName}.SAVE')

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        gState: GameState = GameState()

        fqFileName: Path = gState.gameStateFileName

        fqFileName.unlink(missing_ok=True)

        saveFile: Path = Path(f'{fqFileName}.SAVE')

        if Path.exists(saveFile) is True:
            saveFile.rename(fqFileName)

    def setUp(self):
        super().setUp()
        self.resetSingletons()

    def tearDown(self):
        super().tearDown()

    def testSerialization(self):

        gState: GameState = GameState()
        gState.playerType = PlayerType.Emeritus
        gState.gameType   = GameType.Medium
        gState.starDate   = 40501.0

        gState.remainingGameTime = 42.42424242

        gState.currentQuadrantCoordinates = Coordinates(4, 4)
        gState.currentSectorCoordinates   = Coordinates(9, 9)

        gameStateJson: str = jsonDumps(gState.freezeState(), indent=4)

        self.logger.info(f'{gameStateJson}')

        self.logger.info('Decode JSON formatted Data')
        gStateDict: MissionState = cast(MissionState, jsonLoads(gameStateJson))
        self.logger.info(f'{gStateDict}')

        self.logger.info(f'{ShipCondition("Green")=}')
        self.logger.info(f'{PlayerType.toEnum("Emeritus")=}')
        self.logger.info(f'{GameType.toEnum("Medium")=}')

    def testRestoreState(self):

        # get startup state
        gState: GameState = GameState()
        gState.currentQuadrantCoordinates = Coordinates(4, 4)
        gState.currentSectorCoordinates   = Coordinates(9, 9)

        saveKlingonCount: int = gState.remainingKlingons

        gState.saveState()

        self.resetSingletons()
        # Get a new one
        newGState: GameState = GameState()
        newGState.restoreState()

        self.assertEqual(saveKlingonCount, newGState.remainingKlingons, 'Not restored correctly')

    def testDeSerialize(self):

        gState: GameState = GameState()

        gStateDict: MissionState = cast(MissionState, jsonLoads(TEST_GAME_STATE))

        self.logger.info(f'{gStateDict}')

        gState.thawState(gStateDict)

        self.assertEqual(7777, gState.energy,       'Energy not restored')
        self.assertEqual(8888, gState.torpedoCount, 'Torpedo count not accurate')
        self.assertEqual(ShipCondition.Docked, gState.shipCondition, 'Ship condition enumeration not correct')
        self.assertEqual(GameType.Short,       gState.gameType,      'Game type enumeration not correct')

        self.assertEqual(Coordinates(x=6, y=6), gState.currentQuadrantCoordinates, 'Quadrant coordinates not correct')
        self.assertEqual(Coordinates(x=7, y=7), gState.currentSectorCoordinates,   'Sector coordinates not correct')

    def testSaveState(self):

        gState: GameState = GameState()
        gState.currentQuadrantCoordinates = Coordinates(7, 7)
        gState.currentSectorCoordinates   = Coordinates(7, 7)

        gState.saveState()

    def testRecomputeRemainingGameTimeIncreasesAfterKill(self):

        gState: GameState = GameState()
        gState.remainingKlingons        = 10
        gState.remainingCommanders      = 2
        gState.remainingSuperCommanders = 0
        gState.remainingGameTime        = 70.0

        # Drain 10 stardates of travel before battle -> 60.0 stardates left
        gState.consumeGameTime(elapsedTime=10.0)
        self.assertAlmostEqual(60.0, gState.remainingGameTime, places=5)

        # Initial drain rate = (10 + 2) + (4 * 2) = 20 -> remainingResources = 1200.0
        # Destroying 1 Commander drops drain rate to (10 + 1) + (4 * 1) = 15 -> 1200 / 15 = 80.0
        gState.remainingCommanders -= 1
        gState.recomputeRemainingGameTime()
        self.assertAlmostEqual(80.0, gState.remainingGameTime, places=5)

    def testRecomputeRemainingGameTimeAllEnemiesDestroyed(self):

        gState: GameState = GameState()
        gState.remainingKlingons        = 1
        gState.remainingCommanders      = 0
        gState.remainingSuperCommanders = 0
        gState.remainingGameTime        = 25.0

        gState.remainingKlingons = 0
        gState.recomputeRemainingGameTime()
        self.assertEqual(DEPLETED_ENEMIES_REMAINING_TIME, gState.remainingGameTime)

    def testGetSaveFileNameDefaultAndNamed(self):

        gState: GameState = GameState()

        defaultPath: Path = gState.getSaveFileName()
        self.assertEqual(GAME_STATE_FILE_NAME, defaultPath.name)

        namedPath: Path = gState.getSaveFileName(saveName='MyCampaign')
        self.assertEqual(f'MyCampaign{FREEZE_FILE_SUFFIX}', namedPath.name)

        suffixedPath: Path = gState.getSaveFileName(saveName=f'MyCampaign{FREEZE_FILE_SUFFIX}')
        self.assertEqual(f'MyCampaign{FREEZE_FILE_SUFFIX}', suffixedPath.name)

    def testWarpFactorAndBaseAttackUnderwayRoundTrip(self):

        gState: GameState = GameState()
        gState.currentQuadrantCoordinates = Coordinates(2, 3)
        gState.currentSectorCoordinates   = Coordinates(4, 5)
        gState.warpFactor                 = 8
        gState.baseAttackUnderway         = True

        gStateDict: MissionState = gState.freezeState()

        self.resetSingletons()
        restoredState: GameState = GameState()
        restoredState.thawState(gStateDict=gStateDict)

        self.assertEqual(8, restoredState.warpFactor)
        self.assertTrue(restoredState.baseAttackUnderway)


def suite() -> TestSuite:

    testSuite: TestSuite = TestSuite()

    testSuite.addTest(defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestGameState))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
