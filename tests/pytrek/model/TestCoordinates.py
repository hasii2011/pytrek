
from unittest import TestSuite
from unittest import main as unitTestMain

from pytrek.Constants import MAX_SECTOR_X_COORDINATE
from pytrek.Constants import MAX_SECTOR_Y_COORDINATE
from pytrek.Constants import MIN_SECTOR_X_COORDINATE
from pytrek.Constants import MIN_SECTOR_Y_COORDINATE
from pytrek.engine.Direction import Direction
from pytrek.model.Coordinates import Coordinates

from tests.ProjectTestBase import ProjectTestBase

STANDARD_X_COORDINATE: int = 4
STANDARD_Y_COORDINATE: int = 4

EXPECTED_Y_COORDINATE_MOVEMENT_NORTH: int = 3
EXPECTED_Y_COORDINATE_MOVEMENT_SOUTH: int = 5
EXPECTED_X_COORDINATE_MOVEMENT_EAST: int  = 5
EXPECTED_X_COORDINATE_MOVEMENT_WEST: int  = 3

EXPECTED_X_COORDINATE_NE_MOVEMENT: int = 5
EXPECTED_Y_COORDINATE_NE_MOVEMENT: int = 3
EXPECTED_X_COORDINATE_NW_MOVEMENT: int = 3
EXPECTED_Y_COORDINATE_NW_MOVEMENT: int = 3
EXPECTED_X_COORDINATE_SW_MOVEMENT: int = 3
EXPECTED_Y_COORDINATE_SW_MOVEMENT: int = 5

EXPECTED_X_COORDINATE_SE_MOVEMENT: int = 5
EXPECTED_Y_COORDINATE_SE_MOVEMENT: int = 5


class TestCoordinates(ProjectTestBase):
    """
    """
    def testNewCoordinatesNorth(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.North)

        self.assertEqual(newCoordinate.y, EXPECTED_Y_COORDINATE_MOVEMENT_NORTH, "Should have decremented 'y'")

    def testNewCoordinatesSouth(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.South)

        self.assertEqual(newCoordinate.y, EXPECTED_Y_COORDINATE_MOVEMENT_SOUTH, "Should have incremented 'y'")

    def testNewCoordinatesEast(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.East)

        self.assertEqual(newCoordinate.x, EXPECTED_X_COORDINATE_MOVEMENT_EAST, "Should have incremented 'x'")

    def testNewCoordinatesWest(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.West)

        self.assertEqual(newCoordinate.x, EXPECTED_X_COORDINATE_MOVEMENT_WEST, "Should have decremented 'x'")

    def testNewCoordinatesNorthEast(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.NorthEast)

        self.assertEqual(newCoordinate.x, EXPECTED_X_COORDINATE_NE_MOVEMENT, "Should have incremented 'x'")
        self.assertEqual(newCoordinate.y, EXPECTED_Y_COORDINATE_NE_MOVEMENT, "Should have decremented 'y'")

    def testNewCoordinatesNorthWest(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.NorthWest)

        self.assertEqual(newCoordinate.x, EXPECTED_X_COORDINATE_NW_MOVEMENT, "Should have decremented 'x'")
        self.assertEqual(newCoordinate.y, EXPECTED_Y_COORDINATE_NW_MOVEMENT, "Should have decremented 'y'")

    def testNewCoordinatesSouthWest(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.SouthWest)

        self.assertEqual(newCoordinate.x, EXPECTED_X_COORDINATE_SW_MOVEMENT, "Should have decremented 'x'")
        self.assertEqual(newCoordinate.y, EXPECTED_Y_COORDINATE_SW_MOVEMENT, "Should have incremented 'y'")

    def testNewCoordinatesSouthEast(self):
        coordinates   = Coordinates(STANDARD_X_COORDINATE, STANDARD_Y_COORDINATE)
        newCoordinate = coordinates.newCoordinates(Direction.SouthEast)

        self.assertEqual(newCoordinate.x, EXPECTED_X_COORDINATE_SE_MOVEMENT, "Should have incremented 'x'")
        self.assertEqual(newCoordinate.y, EXPECTED_Y_COORDINATE_SE_MOVEMENT, "Should have incremented 'y'")

    def testXTooSmall(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE - 1, MIN_SECTOR_Y_COORDINATE)
        self.assertFalse(coordinate.valid())

    def testXTooBig(self):
        coordinate = Coordinates(MAX_SECTOR_X_COORDINATE + 1, MIN_SECTOR_Y_COORDINATE)
        self.assertFalse(coordinate.valid())

    def testXLowBoundaryOk(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE, MIN_SECTOR_Y_COORDINATE)
        self.assertTrue(coordinate.valid())

    def testXMidValueOk(self):
        coordinate = Coordinates(5, MIN_SECTOR_Y_COORDINATE)
        self.assertTrue(coordinate.valid())

    def testXHighBoundaryOk(self):
        coordinate = Coordinates(MAX_SECTOR_X_COORDINATE, MIN_SECTOR_Y_COORDINATE)
        self.assertTrue(coordinate.valid())

    def testYTooSmall(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE, MIN_SECTOR_Y_COORDINATE - 1)
        self.assertFalse(coordinate.valid())

    def testYTooBig(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE, MAX_SECTOR_Y_COORDINATE + 1)
        self.assertFalse(coordinate.valid())

    def testYLowBoundaryOk(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE, MIN_SECTOR_Y_COORDINATE)
        self.assertTrue(coordinate.valid())

    def testYMidValueOk(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE, 5)
        self.assertTrue(coordinate.valid())

    def testYHighBoundaryOk(self):
        coordinate = Coordinates(MIN_SECTOR_X_COORDINATE, MAX_SECTOR_Y_COORDINATE)
        self.assertTrue(coordinate.valid())

    def testToCoordinatesNotNone(self):
        values: str = '5,5'
        coordinates: Coordinates = Coordinates.toCoordinates(values=values)

        self.assertIsNotNone(coordinates, 'Should get something!!')

    def testToCoordinatesSimple(self):
        values: str = '5,5'
        actualCoordinates:   Coordinates = Coordinates.toCoordinates(values=values)
        expectedCoordinates: Coordinates = Coordinates(5, 5)

        self.assertEqual(expectedCoordinates, actualCoordinates, 'Did not get appropriate coordinates')

    def testToCoordinatesInvalidX(self):

        invalidX: int = MAX_SECTOR_X_COORDINATE + 1
        values: str = f'{invalidX},5'
        actualCoordinates:   Coordinates = Coordinates.toCoordinates(values=values)
        expectedCoordinates: Coordinates = Coordinates(1, 1)

        self.assertEqual(expectedCoordinates, actualCoordinates, 'Did not detect invalid X')

    def testToCoordinatesInvalidY(self):

        invalidY: int = MAX_SECTOR_Y_COORDINATE + 1
        values: str = f'5,{invalidY}'
        actualCoordinates:   Coordinates = Coordinates.toCoordinates(values=values)
        expectedCoordinates: Coordinates = Coordinates(1, 1)

        self.assertEqual(expectedCoordinates, actualCoordinates, 'Did not detect invalid Y')


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestCoordinates))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
