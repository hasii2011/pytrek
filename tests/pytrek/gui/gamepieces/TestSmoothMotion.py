
from math import radians
from math import degrees

from unittest import TestSuite
from unittest import main as unitTestMain

from pytrek.engine.ArcadePoint import ArcadePoint

from tests.ProjectTestBase import ProjectTestBase

from pytrek.gui.gamepieces.SmoothMotion import RadianInfo
from pytrek.gui.gamepieces.SmoothMotion import SmoothMotion


class TestSmoothMotion(ProjectTestBase):
    """
    """
    TEST_ROTATIONAL_SPEED: int = 5

    def setUp(self):
        super().setUp()
        self.smoothMotion: SmoothMotion = SmoothMotion()

    def tearDown(self):
        super().tearDown()

    def testDoMotion(self):

        currentPoint:     ArcadePoint = ArcadePoint(x=0, y=0)
        destinationPoint: ArcadePoint = ArcadePoint(x=0, y=500)

        self.smoothMotion.computeArcadeMotion(currentPoint=currentPoint, destinationPoint=destinationPoint,
                                              spriteRotationAngle=0,
                                              rotationalSpeed=TestSmoothMotion.TEST_ROTATIONAL_SPEED)

        # mockSprite = MagicMock(spec=GamePiece)

    def testComputeTargetAngle(self):

        self._checkAngle(xDiff=0,   yDiff=500, expectedAngle=90.0, failMessage='Bad 90 degree computation')
        self._checkAngle(xDiff=500, yDiff=0,   expectedAngle=0.0,  failMessage='Bad 0 degree computation')
        self._checkAngle(xDiff=500, yDiff=500, expectedAngle=45.0, failMessage='Bad 45 degree computation')

        self._checkAngle(xDiff=0, yDiff=-500,    expectedAngle=270.0, failMessage='Bad 270 degree computation')
        self._checkAngle(xDiff=-500, yDiff=0,    expectedAngle=180.0, failMessage='Bad 180 degree computation')
        self._checkAngle(xDiff=-500, yDiff=-500, expectedAngle=225.0, failMessage='Bad 225 degree computation')

        rotationSpeedRadians: float = radians(5)                  # How fast can we rotate?
        self.logger.info(f'{rotationSpeedRadians=}')

    def testRotateClockwise(self):

        spriteRotationAngle: float = radians(0)
        self._checkRotateClockWise(spriteRotationAngle=spriteRotationAngle, xDiff=500, yDiff=500, expectedAnswer=False)

        spriteRotationAngle = radians(180)
        self._checkRotateClockWise(spriteRotationAngle=spriteRotationAngle, xDiff=-500, yDiff=-500, expectedAnswer=True)

    def testComputeSpriteAngleRight(self):
        self._assertSpriteAngle(targetX=200.0, targetY=100.0, expectedDegrees=0.0)

    def testComputeSpriteAngleDownRight(self):
        self._assertSpriteAngle(targetX=200.0, targetY=0.0, expectedDegrees=45.0)

    def testComputeSpriteAngleDown(self):
        self._assertSpriteAngle(targetX=100.0, targetY=0.0, expectedDegrees=90.0)

    def testComputeSpriteAngleDownLeft(self):
        self._assertSpriteAngle(targetX=0.0, targetY=0.0, expectedDegrees=135.0)

    def testComputeSpriteAngleLeft(self):
        self._assertSpriteAngle(targetX=0.0, targetY=100.0, expectedDegrees=180.0)

    def testComputeSpriteAngleUpLeft(self):
        self._assertSpriteAngle(targetX=0.0, targetY=200.0, expectedDegrees=225.0)

    def testComputeSpriteAngleUp(self):
        self._assertSpriteAngle(targetX=100.0, targetY=200.0, expectedDegrees=270.0)

    def testComputeSpriteAngleUpRight(self):
        self._assertSpriteAngle(targetX=200.0, targetY=200.0, expectedDegrees=315.0)

    def testComputeArcadeMotionRoundTripDownAndRight(self):
        """
        Verify a sprite pre-oriented at +45 deg CW (down-and-right) has zero
        angleDiffRadians when computeArcadeMotion reads spriteRotationAngle back.
        """
        rightFacingMotion: SmoothMotion = SmoothMotion(imageRotation=0)
        origin:      ArcadePoint = ArcadePoint(x=100.0, y=100.0)
        destination: ArcadePoint = ArcadePoint(x=200.0, y=0.0)

        initialAngle: float = rightFacingMotion.computeSpriteAngle(origin, destination)
        radianInfo: RadianInfo = rightFacingMotion.computeArcadeMotion(
            currentPoint=origin,
            destinationPoint=destination,
            spriteRotationAngle=initialAngle,
            rotationalSpeed=TestSmoothMotion.TEST_ROTATIONAL_SPEED
        )

        # Use delta= instead of places= to satisfy PyCharm's type checker (float widens to float | int)
        self.assertAlmostEqual(0.0, radianInfo.angleDiffRadians, delta=0.000001)

    def _assertSpriteAngle(self, targetX: float, targetY: float, expectedDegrees: float):

        rightFacingMotion: SmoothMotion = SmoothMotion(imageRotation=0)
        origin:      ArcadePoint = ArcadePoint(x=100.0, y=100.0)
        destination: ArcadePoint = ArcadePoint(x=targetX, y=targetY)
        actualAngle: float       = rightFacingMotion.computeSpriteAngle(currentPoint=origin, destinationPoint=destination)

        # Use delta= instead of places= to satisfy PyCharm's type checker (float widens to float | int)
        self.assertAlmostEqual(expectedDegrees, actualAngle, delta=0.0001)

    def _checkAngle(self, xDiff: float, yDiff: float, expectedAngle: float, failMessage: str):

        targetAngle:  float = self.smoothMotion.computeTargetAngle(yDiff=yDiff, xDiff=xDiff)
        angleDegrees: float = degrees(targetAngle)

        self.logger.info(f'Radians: {targetAngle=} {angleDegrees=}')
        self.assertEqual(expectedAngle, angleDegrees, failMessage)

    def _checkRotateClockWise(self, spriteRotationAngle: float, xDiff: float, yDiff: float, expectedAnswer: bool):

        # rotationSpeedRadians: float = radians(TestSmoothMotion.TEST_ROTATIONAL_SPEED)
        targetAngleRadians:   float = self.smoothMotion.computeTargetAngle(xDiff=xDiff, yDiff=yDiff)

        actualAngleRadians:   float = radians(spriteRotationAngle - SmoothMotion.IMAGE_ROTATION)  # What angle are we at now in radians?

        angleDiffRadians:     float = targetAngleRadians - actualAngleRadians        # What is the difference between what we want, and here we are?

        self.logger.info(f'{angleDiffRadians=}')

        rotateClockwise: bool = self.smoothMotion._rotateClockwise(angleDiffRadians=angleDiffRadians)

        self.logger.info(f'{rotateClockwise=}')

        self.assertEqual(expectedAnswer, rotateClockwise, 'Fail')


def suite() -> TestSuite:

    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestSmoothMotion))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
