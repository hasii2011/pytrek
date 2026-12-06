
from unittest import TestSuite
from unittest import main as unitTestMain

from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.gui.gamepieces.GamePiece import GamePiece
from pytrek.model.Coordinates import Coordinates

from tests.ProjectTestBase import ProjectTestBase


class TestGamePiece(ProjectTestBase):
    """
    """

    def testGamePositionToScreenPositionZeroZero(self):

        sectorCoordinates: Coordinates = Coordinates(x=0, y=0)
        arcadePoint:       ArcadePoint = GamePiece.gamePositionToScreenPosition(gameCoordinates=sectorCoordinates)

        self.logger.info(f'{arcadePoint=}')

        expectedPoint: ArcadePoint = ArcadePoint(x=40.0, y=830.0)
        self.assertEqual(expectedPoint, arcadePoint, 'Calculation must have changed')

    def testGamePositionToScreenPositionOneZero(self):

        sectorCoordinates: Coordinates = Coordinates(x=1, y=0)
        arcadePoint:       ArcadePoint = GamePiece.gamePositionToScreenPosition(gameCoordinates=sectorCoordinates)

        self.logger.info(f'{arcadePoint=}')

        expectedPoint: ArcadePoint = ArcadePoint(x=120.0, y=830.0)
        self.assertEqual(expectedPoint, arcadePoint, 'Calculation must have changed')

    def testGamePositionToScreenPositionZeroSeven(self):

        sectorCoordinates: Coordinates = Coordinates(x=0, y=7)
        arcadePoint:       ArcadePoint = GamePiece.gamePositionToScreenPosition(gameCoordinates=sectorCoordinates)

        self.logger.info(f'{arcadePoint=}')

        expectedPoint: ArcadePoint = ArcadePoint(x=40.0, y=270.0)
        self.assertEqual(expectedPoint, arcadePoint, 'Calculation must have changed')


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestGamePiece))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
