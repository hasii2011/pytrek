
from typing import Dict
from typing import List
from typing import NewType

from math import degrees

from pytrek.SoundMachine import SoundMachine
from pytrek.engine.Computer import Computer
from pytrek.engine.Direction import Direction
from pytrek.engine.DirectionData import DirectionData
from pytrek.engine.PlayerType import PlayerType
from pytrek.engine.ShieldHitData import ShieldHitData
from pytrek.engine.ShipCondition import ShipCondition
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.GameOutcome import GameOutcome
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceManager import DeviceManager

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.MessageConsoleSection import MessageConsoleSection
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.klingon.Klingon import Klingon

from pytrek.mediators.KlingonTorpedoMediator import KlingonTorpedoMediator
from pytrek.mediators.base.BaseTorpedoMediator import BaseTorpedoMediator

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Quadrant import Quadrant

from pytrek.settings.GameSettings import GameSettings

from pytrek.GameState import GameState

from unittest import TestSuite
from unittest import main as unitTestMain
from unittest.mock import patch

from tests.ProjectTestBase import ProjectTestBase

TestedDirections = NewType('TestedDirections', Dict[Direction, bool])


class TestGameEngine(ProjectTestBase):
    """
    """
    def setUp(self):
        super().setUp()
        self._gameSettings: GameSettings = GameSettings()
        self._gameEngine:   GameEngine   = GameEngine()
        self._gameState:    GameState    = GameState()
        self._computer:     Computer     = Computer()

        self._devices:      DeviceManager    = DeviceManager()

    def testComputeHitValueOnKlingon(self):

        testKlingonPower: float = 480.0

        enterprisePosition: Coordinates = Coordinates(x=0, y=0)
        klingonPosition:   Coordinates = Coordinates(x=0, y=9)

        for x in range(10):
            kHit: float = self._gameEngine.computeHitValueOnKlingon(enterprisePosition=enterprisePosition,
                                                                    klingonPosition=klingonPosition,
                                                                    klingonPower=testKlingonPower)

            self.logger.info(f'Iteration: {x} - kHit={kHit:.2f}')

            if kHit <= testKlingonPower:
                self.assertTrue(kHit < testKlingonPower, 'Single torpedo can almost never kill a Klingon')
            else:
                self.logger.info(f'Iteration: {x} killed a Klingon')

    def testComputeCourseStraightWest(self):

        end:   Coordinates = Coordinates(x=0, y=5)
        start: Coordinates = Coordinates(x=9, y=5)

        course: float = self._gameEngine._computeCourse(start=start, end=end)
        angle:  float = degrees(course)
        self.assertEqual(180, angle, 'Did calculation chang')
        self.logger.info(f'{course=} {angle=}')

    def testComputeCourseDown(self):

        start: Coordinates = Coordinates(x=0, y=0)
        end:   Coordinates = Coordinates(x=0, y=9)

        course:    float = self._gameEngine._computeCourse(start=start, end=end)
        downAngle: float = degrees(course)

        self.assertEqual(90, downAngle, 'Hmm, messed up code')
        self.logger.info(f'{course=} {downAngle=}')

    def testComputeCourseUp(self):

        start: Coordinates = Coordinates(x=0, y=0)
        end:   Coordinates = Coordinates(x=0, y=9)

        backwardCourse: float = self._gameEngine._computeCourse(start=end, end=start)
        backAngle:      float = degrees(backwardCourse)
        self.assertEqual(-90, backAngle, 'Who changed my code')
        self.logger.info(f'{backwardCourse=} {backAngle=}')

    def testComputeCourseDiagonal(self):

        start: Coordinates = Coordinates(x=0, y=0)
        end:   Coordinates = Coordinates(x=9, y=9)

        course: float = self._gameEngine._computeCourse(start=start, end=end)
        angle:  float = degrees(course)
        self.assertEqual(45, angle, 'Busted code')
        self.logger.info(f'{course=} {angle=}')

    def testComputeCourseBackDiagonal(self):

        start: Coordinates = Coordinates(x=0, y=0)
        end:   Coordinates = Coordinates(x=9, y=9)

        backwardCourse: float = self._gameEngine._computeCourse(start=end, end=start)
        backAngle:      float = degrees(backwardCourse)
        self.assertEqual(-135, backAngle, 'Who changed my code')

        self.logger.info(f'{backwardCourse=}, {backAngle=}')

    def testComputeCourseStraightEast(self):

        start: Coordinates = Coordinates(x=0, y=5)
        end:   Coordinates = Coordinates(x=9, y=5)

        course: float = self._gameEngine._computeCourse(start=start, end=end)
        angle:  float = degrees(course)
        self.assertEqual(0, angle, 'Did calculation chang')
        self.logger.info(f'{course=} {angle=}')

    def testUpdateTimeAfterWarpTravelShortWarpSpeedLow(self):

        previousStarDate:       float = self._gameState.starDate
        previousRemainGameTime: float = self._gameState.remainingGameTime

        travelDistance: float = 1.0
        warpFactor:     float = 1.0

        self._gameEngine.updateTimeAfterWarpTravel(travelDistance=travelDistance, warpFactor=warpFactor)

        updatedOpTime:  float = self._gameState.opTime
        expectedOpTime: float = 10.0

        self.assertEqual(expectedOpTime, updatedOpTime, 'Operation Time incorrectly calculated')

        expectedStarDate: float = previousStarDate + updatedOpTime
        actualStarDate:   float = self._gameState.starDate

        self.assertEqual(expectedStarDate, actualStarDate, 'StarDate was inappropriately updated')

        expectedRemainingGameTime: float = previousRemainGameTime - updatedOpTime
        actualRemainingGameTime:   float = self._gameState.remainingGameTime

        self.assertEqual(expectedRemainingGameTime, actualRemainingGameTime, 'Remaining Game Time was inappropriately updated')

    def testUpdateTimeAfterWarpTravelLong(self):

        previousStarDate: float = self._gameState.starDate
        previousRemainGameTime: float = self._gameState.remainingGameTime

        travelDistance: float = 9.0
        warpFactor:     float = 9.0

        self._gameEngine.updateTimeAfterWarpTravel(travelDistance=travelDistance, warpFactor=warpFactor)

        updatedOpTime:  float = self._gameState.opTime
        expectedOpTime: float = 1.11

        self.assertAlmostEqual(expectedOpTime, updatedOpTime, delta=0.01, msg='Operation Time incorrectly calculated')

        expectedStarDate: float = previousStarDate + updatedOpTime
        actualStarDate:   float = self._gameState.starDate

        self.assertEqual(expectedStarDate, actualStarDate, 'StarDate was inappropriately updated')

        expectedRemainingGameTime: float = previousRemainGameTime - updatedOpTime
        actualRemainingGameTime:   float = self._gameState.remainingGameTime

        self.assertEqual(expectedRemainingGameTime, actualRemainingGameTime, 'Remaining Game Time was inappropriately updated')

    def testShipAdjacentToBaseNorth(self):
        """
        In these tests the base is always at sector coordinates 5,5
        """

        shipPosition: Coordinates = Coordinates(x=4, y=5)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly north')

    def testShipAdjacentToBaseSouth(self):

        shipPosition: Coordinates = Coordinates(x=5, y=5)
        basePosition: Coordinates = Coordinates(x=6, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly south')

    def testShipAdjacentToBaseEast(self):

        shipPosition: Coordinates = Coordinates(x=6, y=5)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly east')

    def testShipAdjacentToBaseWest(self):

        shipPosition: Coordinates = Coordinates(x=4, y=5)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly west')

    def testShipAdjacentToBaseNorthEast(self):

        shipPosition: Coordinates = Coordinates(x=4, y=6)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly NorthEast')

    def testShipAdjacentToBaseNorthWest(self):

        shipPosition: Coordinates = Coordinates(x=4, y=4)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly NorthWest')

    def testShipAdjacentToBaseSouthEast(self):

        shipPosition: Coordinates = Coordinates(x=6, y=6)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly SouthEast')

    def testShipAdjacentToBaseSouthWest(self):

        shipPosition: Coordinates = Coordinates(x=6, y=4)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertTrue(adjacent, 'We are directly SouthWest')

    def testShipAdjacentToBaseNotAdjacentClose(self):

        shipPosition: Coordinates = Coordinates(x=7, y=7)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertFalse(adjacent, 'We are pretty close but not adjacent')

    def testShipAdjacentToBaseNotAdjacentVeryFar(self):

        shipPosition: Coordinates = Coordinates(x=9, y=9)
        basePosition: Coordinates = Coordinates(x=5, y=5)

        adjacent: bool = self._gameEngine.isEnterpriseAdjacentToBase(shipPosition=shipPosition, basePosition=basePosition)

        self.assertFalse(adjacent, 'We are very far and not adjacent')

    def testDoPhasersMaxDistance(self):

        shooterCoordinates: Coordinates = Coordinates(0, 0)
        targetCoordinates:  Coordinates = Coordinates(9, 9)

        expectedPhaserHit: float = 285.88
        self._runPhaserTest(shooterCoordinates=shooterCoordinates, targetCoordinates=targetCoordinates, expectedPhaserHit=expectedPhaserHit)

    def testDoPhasersShortDistance(self):
        shooterCoordinates: Coordinates = Coordinates(0, 4)
        targetCoordinates:  Coordinates = Coordinates(4, 4)

        expectedPhaserHit: float = 260.76
        self._runPhaserTest(shooterCoordinates=shooterCoordinates, targetCoordinates=targetCoordinates, expectedPhaserHit=expectedPhaserHit)

    def testDoPhasersClampsToAvailablePower(self):
        shooterCoordinates: Coordinates = Coordinates(0, 0)
        targetCoordinates:  Coordinates = Coordinates(9, 9)
        distance:           float       = self._computer.computeQuadrantDistance(startSector=shooterCoordinates, endSector=targetCoordinates)
        enemyPower:         float       = 500.0
        powerAmount:        float       = 100.0

        phaserHit: float = self._gameEngine.doPhasers(distance=distance, enemyPower=enemyPower, powerAmount=powerAmount)

        self.assertAlmostEqual(powerAmount, phaserHit, delta=0.0001, msg='Phaser burst should clamp to available powerAmount')

    def testHitThem(self):
        shooterCoordinates: Coordinates = Coordinates(0, 0)
        targetCoordinates:  Coordinates = Coordinates(9, 9)
        distance:           float       = self._computer.computeQuadrantDistance(startSector=shooterCoordinates, endSector=targetCoordinates)
        enemyPower:         float       = 500.0

        powerDrain: float = self._gameEngine.hitThem(distance=distance, hit=285.88, enemyPower=enemyPower)

        self.assertAlmostEqual(enemyPower, powerDrain, delta=0.01, msg='Full kill burst should drain full enemy power')

        self.logger.info(f'{powerDrain=}')

    def testComputeShieldHitShieldsFull(self):

        shieldHitData:  ShieldHitData = self._gameEngine.computeShieldHit(torpedoHit=1000,
                                                                          currentShieldPower=self._gameSettings.defaultFullShields)

        self.assertAlmostEqual(shieldHitData.shieldAbsorptionValue,   800.8, delta=0.0001, msg='Shields should drain 80% of deflected hit')
        self.assertAlmostEqual(shieldHitData.degradedTorpedoHitValue, 0.0,   delta=0.0001, msg='Nothing should pass through')

    def testComputeShieldHitShieldsHalf(self):

        shieldHitData:  ShieldHitData = self._gameEngine.computeShieldHit(torpedoHit=1000,
                                                                          currentShieldPower=self._gameSettings.defaultFullShields // 2)

        self.assertAlmostEqual(shieldHitData.shieldAbsorptionValue,   400.8, delta=0.0001, msg='Shields should drain 80% of deflected hit')
        self.assertAlmostEqual(shieldHitData.degradedTorpedoHitValue, 499.0, delta=0.0001, msg='Residual damage after half shields + offset')

    def testComputeShieldHitShieldsQuarter(self):

        shieldHitData:  ShieldHitData = self._gameEngine.computeShieldHit(torpedoHit=1000,
                                                                          currentShieldPower=self._gameSettings.defaultFullShields // 4)

        self.assertAlmostEqual(shieldHitData.shieldAbsorptionValue,   200.8, delta=0.0001, msg='Shields should drain 80% of deflected hit')
        self.assertAlmostEqual(shieldHitData.degradedTorpedoHitValue, 749.0, delta=0.0001, msg='Residual damage after quarter shields + offset')

    def testComputeShieldHitMinProportionFloor(self):

        shieldHitData: ShieldHitData = self._gameEngine.computeShieldHit(torpedoHit=1000,
                                                                         currentShieldPower=50)

        self.assertAlmostEqual(shieldHitData.shieldAbsorptionValue,   50.0,  delta=0.0001, msg='Shield drain cannot exceed remaining shield energy')
        self.assertAlmostEqual(shieldHitData.degradedTorpedoHitValue, 899.0, delta=0.0001, msg='Active shields enforce 10% minimum deflection floor')

    def testComputeShieldHitNegligibleBleedThrough(self):

        self._gameState.energy = 5000.0
        shieldHitData: ShieldHitData = self._gameEngine.computeShieldHit(torpedoHit=200,
                                                                         currentShieldPower=2400)

        self.assertAlmostEqual(shieldHitData.shieldAbsorptionValue,   154.4, delta=0.0001, msg='Shields should drain 80% of deflected hit')
        self.assertAlmostEqual(shieldHitData.degradedTorpedoHitValue, 0.0,   delta=0.0001, msg='Bleed-through < 0.5% of ship energy should be absorbed')

    def testComputeEnemyAttackHitDecaysPowerAndAttenuatesByDistance(self):

        klingon: Klingon = Klingon(coordinates=Coordinates(x=4, y=0))
        klingon.power = 400.0
        targetPosition: Coordinates = Coordinates(x=4, y=4)

        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.5):
            hitValue: float = self._gameEngine.computeEnemyAttackHit(shooter=klingon, targetPosition=targetPosition)

        expectedHit: float = 400.0 * (0.825 ** 4)
        self.assertAlmostEqual(hitValue, expectedHit, delta=0.0001, msg='Standard enemy attack should attenuate by dustFac ** distance')
        self.assertAlmostEqual(klingon.power, 300.0, delta=0.0001, msg='Enemy power should decay by 0.75x after firing')

    def testComputeEnemyAttackHitTorpedoRoll(self):

        klingon: Klingon = Klingon(coordinates=Coordinates(x=4, y=0))
        klingon.power = 400.0
        targetPosition: Coordinates = Coordinates(x=4, y=4)

        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.0001):
            hitValue: float = self._gameEngine.computeEnemyAttackHit(shooter=klingon, targetPosition=targetPosition)

        self.assertTrue(hitValue > 0.0, 'Torpedo roll should deal positive hit value')
        self.assertAlmostEqual(klingon.power, 400.0, delta=0.0001, msg='Torpedo roll should not decay enemy disruptor power')

    def testComputeShieldHitShieldsDown(self):

        saveShieldStatus: DeviceStatus = self._devices.getDeviceStatus(DeviceType.Shields)

        self._devices.setDeviceStatus(DeviceType.Shields, DeviceStatus.Down)

        shieldHitData:  ShieldHitData = self._gameEngine.computeShieldHit(torpedoHit=1000,
                                                                          currentShieldPower=self._gameSettings.defaultFullShields)

        self.assertEqual(shieldHitData.shieldAbsorptionValue,   0,   'Shields are down everything passes through')
        self.assertEqual(shieldHitData.degradedTorpedoHitValue, 1000, 'We should get whacked')

        self._devices.setDeviceStatus(DeviceType.Shields, saveShieldStatus)

    def testComputeShieldHitDamagedShieldsBypass(self):

        self._devices.setDeviceDamage(DeviceType.Shields, 2.0)
        self._devices.setDeviceStatus(DeviceType.Shields, DeviceStatus.Up)

        shieldHitData: ShieldHitData = self._gameEngine.computeShieldHit(
            torpedoHit=1000.0,
            currentShieldPower=self._gameSettings.defaultFullShields
        )

        self.assertEqual(0.0, shieldHitData.shieldAbsorptionValue, 'Damaged shields should not absorb hit')
        self.assertEqual(1000.0, shieldHitData.degradedTorpedoHitValue, 'Damaged shields should pass full hit through')

        self._devices.setDeviceDamage(DeviceType.Shields, 0.0)

    def testComputeShieldHitDockedBoost(self):

        saveCondition: ShipCondition = self._gameState.shipCondition
        self._gameState.shipCondition = ShipCondition.Docked

        shieldHitData: ShieldHitData = self._gameEngine.computeShieldHit(
            torpedoHit=1000.0,
            currentShieldPower=self._gameSettings.defaultFullShields / 2.0
        )

        self.assertAlmostEqual(0.0, shieldHitData.degradedTorpedoHitValue, delta=0.0001, msg='Docked 2.1x starbase boost should absorb hit')
        self.assertAlmostEqual(840.8, shieldHitData.shieldAbsorptionValue, delta=0.0001, msg='Shields should drain 80% of boosted deflected hit')

        self._gameState.shipCondition = saveCondition

    def testComputeShieldHitMidShieldChangeFactor(self):

        self._gameEngine.shieldsChanged = True
        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.5):
            shieldHitData: ShieldHitData = self._gameEngine.computeShieldHit(
                torpedoHit=1000.0,
                currentShieldPower=self._gameSettings.defaultFullShields
            )

        self.assertAlmostEqual(400.4, shieldHitData.shieldAbsorptionValue, delta=0.0001, msg='Mid-shield-change should scale absorption by 0.5')
        self.assertAlmostEqual(499.5, shieldHitData.degradedTorpedoHitValue, delta=0.0001, msg='Mid-shield-change should let residual hit bleed through')

        self._gameEngine.resetOperationTime()
        self.assertFalse(self._gameEngine.shieldsChanged, 'resetOperationTime should clear shieldsChanged flag')

    def testComputeEnemyAttackHitDockedSkipsDisruptorAllowsTorpedo(self):

        saveCondition: ShipCondition = self._gameState.shipCondition
        self._gameState.shipCondition = ShipCondition.Docked

        klingon: Klingon = Klingon(coordinates=Coordinates(x=4, y=0))
        klingon.power = 400.0
        targetPosition: Coordinates = Coordinates(x=4, y=4)

        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.5):
            disruptorHit: float = self._gameEngine.computeEnemyAttackHit(shooter=klingon, targetPosition=targetPosition)

        self.assertEqual(0.0, disruptorHit, 'Standard disruptor attack should be skipped while docked')
        self.assertAlmostEqual(400.0, klingon.power, delta=0.0001, msg='Skipped disruptor should not decay enemy power')

        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.0001):
            torpedoHit: float = self._gameEngine.computeEnemyAttackHit(shooter=klingon, targetPosition=targetPosition)

        self.assertGreater(torpedoHit, 0.0, 'Rare photon torpedo should still fire while docked')
        self._gameState.shipCondition = saveCondition

    def testDockedTorpedoBlastsEnterpriseOutOfDockAndOrdersCriticalHitBeforeEnergy(self):
        """
        Verifies a docked torpedo hit blasts the Enterprise out of dock and runs
        critical-hit damage before energy drain.

        Patches suppress audio playback, force a deterministic 500.0 hit, and use
        side_effect recorders to append _applyCriticalHitDamage and
        degradeEnergyLevel calls to callOrder so the assertion proves
        _applyCriticalHitDamage ran before degradeEnergyLevel.
        """

        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        quadrant:   Quadrant   = Quadrant(coordinates=Coordinates(3, 3))
        enterprise: Enterprise = Enterprise()
        quadrant.placeEnterprise(enterprise=enterprise, coordinates=Coordinates(2, 2))
        klingon: Klingon = quadrant.addKlingon()

        gameState.shipCondition = ShipCondition.Docked
        deviceManager.setDeviceStatus(DeviceType.Shields, DeviceStatus.Down)

        callOrder: List[str] = []

        def recordCriticalHit(hitValue: float):
            callOrder.append(f'criticalHit:{hitValue:.0f}')

        def recordEnergyDrain(energyToDrain: float):
            callOrder.append(f'energyDrain:{energyToDrain:.0f}')

        mediator: KlingonTorpedoMediator = KlingonTorpedoMediator()
        with patch.object(SoundMachine, 'playSound'):
            with patch.object(GameEngine, 'computeEnemyAttackHit', return_value=500.0):
                with patch.object(BaseTorpedoMediator, '_applyCriticalHitDamage', side_effect=recordCriticalHit):
                    with patch.object(GameEngine, 'degradeEnergyLevel', side_effect=recordEnergyDrain):
                        mediator._computeDamage(quadrant=quadrant, shooter=klingon)

        self.assertEqual(ShipCondition.Red, gameState.shipCondition, 'Docked torpedo hit should blast Enterprise out of dock')
        self.assertEqual(['criticalHit:500', 'energyDrain:500'], callOrder, 'Critical-hit damage should run before energy drain')

    def testComputeEnemyTorpedoHit(self):

        for pType in PlayerType:

            computedHit = self._commonComputeEnemyTorpedoHit(playerType=pType)
            self.assertFalse(computedHit == 0.0, "Can't have non-hit")
            self.logger.info(f'computedHit for {pType.__repr__()}: {computedHit}')

    def testComputeEnergyWhenBlockedNominal(self):

        startSector: Coordinates = Coordinates(x=1, y=1)
        endSector:   Coordinates = Coordinates(x=5, y=5)

        expectedStopEnergy: float = 76.57
        tolerance:          float = 0.01

        stopEnergy: float = self._gameEngine.computeEnergyWhenBlocked(startSector=startSector, endSector=endSector)

        self.logger.info(f'{stopEnergy}')

        self.assertAlmostEqual(expectedStopEnergy, stopEnergy, delta=tolerance, msg='Nominal test does not compute')

    def testComputeEnergyWhenBlockedMaximum(self):

        startSector: Coordinates = Coordinates(x=1, y=1)
        endSector:   Coordinates = Coordinates(x=8, y=8)

        expectedStopEnergy: float = 118.99
        tolerance:          float = 0.01

        stopEnergy: float = self._gameEngine.computeEnergyWhenBlocked(startSector=startSector, endSector=endSector)

        self.logger.info(f'{stopEnergy}')

        self.assertAlmostEqual(expectedStopEnergy, stopEnergy, delta=tolerance, msg='Maximum case does not compute')

    def testComputeEnergyWhenBlockedMinimum(self):

        startSector: Coordinates = Coordinates(x=1, y=1)
        endSector:   Coordinates = Coordinates(x=1, y=2)

        expectedStopEnergy: float = 30.0
        tolerance:          float = 0.01

        stopEnergy: float = self._gameEngine.computeEnergyWhenBlocked(startSector=startSector, endSector=endSector)

        self.logger.info(f'{stopEnergy}')

        self.assertAlmostEqual(expectedStopEnergy, stopEnergy, delta=tolerance, msg='Minimum test does not compute')

    def testComputeCloseCoordinates(self):
        """
        Loop until all directions tested
        """
        testedDirections:  TestedDirections = self._initDirectionTest()
        targetCoordinates: Coordinates      = Coordinates(x=5, y=5)

        while self._areAllDirectionsValidated(testedDirections=testedDirections) is False:

            directionData:     DirectionData = self._gameEngine.computeCloseCoordinates(targetCoordinates=targetCoordinates)

            testedDirections[directionData.direction] = True
            self._validateReturn(targetCoordinates=targetCoordinates, directionData=directionData)

        self.logger.debug(f'All directions tested: {testedDirections=}')

    def testComputeEnergyForWarpTravelMediumDistanceMediumSpeed(self):

        energy: float = self._gameEngine.computeEnergyForWarpTravel(travelDistance=5, warpFactor=5.0)

        self.logger.info(f'{energy=}')

        expectedEnergy: float = 255.05
        tolerance:      float = 0.01
        self.assertAlmostEqual(expectedEnergy, energy, delta=tolerance, msg='Nominal test does not compute')

    def testComputeEnergyForWarpTravelMediumDistanceMaximumSpeed(self):

        energy: float = self._gameEngine.computeEnergyForWarpTravel(travelDistance=5, warpFactor=9.9)

        self.logger.info(f'{energy=}')

        expectedEnergy: float = 1945.65
        tolerance:      float = 0.01
        self.assertAlmostEqual(expectedEnergy, energy, delta=tolerance, msg='Nominal test does not compute')

    def testComputeEnergyForWarpTravelMediumDistanceMinimumSpeed(self):

        energy: float = self._gameEngine.computeEnergyForWarpTravel(travelDistance=5, warpFactor=1.0)

        self.logger.info(f'{energy=}')

        expectedEnergy: float = 7.05
        tolerance:      float = 0.01
        self.assertAlmostEqual(expectedEnergy, energy, delta=tolerance, msg='Nominal test does not compute')

    def testComputeEnergyForWarpTravelMaximumDistanceMediumSpeed(self):

        energy: float = self._gameEngine.computeEnergyForWarpTravel(travelDistance=12, warpFactor=5.0)

        self.logger.info(f'{energy=}')

        expectedEnergy: float = 262.05
        tolerance:      float = 0.01
        self.assertAlmostEqual(expectedEnergy, energy, delta=tolerance, msg='Nominal test does not compute')

    def testComputeEnergyForWarpTravelMaximumDistanceMaximumSpeed(self):

        energy: float = self._gameEngine.computeEnergyForWarpTravel(travelDistance=12, warpFactor=9.9)

        self.logger.info(f'{energy=}')

        expectedEnergy: float = 1952.65
        tolerance:      float = 0.01
        self.assertAlmostEqual(expectedEnergy, energy, delta=tolerance, msg='Nominal test does not compute')

    def testComputeEnergyForWarpTravelMaximumDistanceMinimumSpeed(self):

        energy: float = self._gameEngine.computeEnergyForWarpTravel(travelDistance=12, warpFactor=1.0)

        self.logger.info(f'{energy=}')

        expectedEnergy: float = 14.05
        tolerance:      float = 0.01
        self.assertAlmostEqual(expectedEnergy, energy, delta=tolerance, msg='Nominal test does not compute')

    def testEvaluateGameOutcomeActive(self):
        savedEnergy: float = self._gameState.energy
        savedTime:   float = self._gameState.remainingGameTime
        savedKl:     int   = self._gameState.remainingKlingons
        try:
            self._gameState.energy            = 1000.0
            self._gameState.remainingGameTime = 15.0
            self._gameState.remainingKlingons = 1
            self.assertEqual(GameOutcome.Active, self._gameEngine.evaluateGameOutcome())
        finally:
            self._gameState.energy            = savedEnergy
            self._gameState.remainingGameTime = savedTime
            self._gameState.remainingKlingons = savedKl

    def testEvaluateGameOutcomeOutOfEnergy(self):
        savedEnergy: float = self._gameState.energy
        savedTime:   float = self._gameState.remainingGameTime
        savedKl:     int   = self._gameState.remainingKlingons
        try:
            self._gameState.energy            = 0.0
            self._gameState.remainingGameTime = 15.0
            self._gameState.remainingKlingons = 1
            self.assertEqual(GameOutcome.OutOfEnergy, self._gameEngine.evaluateGameOutcome())
        finally:
            self._gameState.energy            = savedEnergy
            self._gameState.remainingGameTime = savedTime
            self._gameState.remainingKlingons = savedKl

    def testEvaluateGameOutcomeTimeExpired(self):
        savedEnergy: float = self._gameState.energy
        savedTime:   float = self._gameState.remainingGameTime
        savedKl:     int   = self._gameState.remainingKlingons
        try:
            self._gameState.energy            = 1000.0
            self._gameState.remainingGameTime = 0.0
            self._gameState.remainingKlingons = 1
            self.assertEqual(GameOutcome.TimeExpired, self._gameEngine.evaluateGameOutcome())
        finally:
            self._gameState.energy            = savedEnergy
            self._gameState.remainingGameTime = savedTime
            self._gameState.remainingKlingons = savedKl

    def testEvaluateGameOutcomeVictory(self):
        savedEnergy: float = self._gameState.energy
        savedTime:   float = self._gameState.remainingGameTime
        savedKl:     int   = self._gameState.remainingKlingons
        savedCmdr:   int   = self._gameState.remainingCommanders
        savedSC:     int   = self._gameState.remainingSuperCommanders
        try:
            self._gameState.energy                   = 1000.0
            self._gameState.remainingGameTime        = 15.0
            self._gameState.remainingKlingons        = 0
            self._gameState.remainingCommanders      = 0
            self._gameState.remainingSuperCommanders = 0
            self.assertEqual(GameOutcome.Victory, self._gameEngine.evaluateGameOutcome())
        finally:
            self._gameState.energy                   = savedEnergy
            self._gameState.remainingGameTime        = savedTime
            self._gameState.remainingKlingons        = savedKl
            self._gameState.remainingCommanders      = savedCmdr
            self._gameState.remainingSuperCommanders = savedSC

    def _commonComputeEnemyTorpedoHit(self, playerType: PlayerType) -> float:

        self._gameState.playerType = playerType

        shooterPosition: Coordinates = Coordinates(x=7, y=7)
        targetPosition:  Coordinates = Coordinates(x=3, y=7)
        klingonPower:    float       = 348.0

        computedHit = self._gameEngine.computeEnemyTorpedoHit(shooterPosition=shooterPosition,
                                                              targetPosition=targetPosition,
                                                              klingonPower=klingonPower)

        return computedHit

    def _initDirectionTest(self) -> TestedDirections:

        testedDirections: TestedDirections = TestedDirections({})

        for direction in Direction:
            testedDirections[direction] = False

        return testedDirections

    def _validateReturn(self, targetCoordinates: Coordinates, directionData: DirectionData):

        direction:   Direction = directionData.direction
        coordinates: Coordinates = directionData.coordinates
        targetX: int = targetCoordinates.x
        targetY: int = targetCoordinates.y
        newX:    int = coordinates.x
        newY:    int = coordinates.y

        if direction == Direction.North:
            self.assertEqual(newX, targetX, 'X should be unchanged for North')
            self.assertEqual(newY, targetY - 1, 'Y should be less one for North')
        elif direction == Direction.South:
            self.assertEqual(newX, targetX, 'X should be unchanged for South')
            self.assertEqual(newY, targetY + 1, 'Y should be one more for South')
        elif direction == Direction.East:
            self.assertEqual(newX, targetX + 1, 'X should be one more for East')
            self.assertEqual(newY, targetY, 'Y should be unchanged for East')
        elif direction == Direction.West:
            self.assertEqual(newX, targetX - 1, 'X should be one less for West')
            self.assertEqual(newY, targetY, 'Y should be unchanged for West')
        elif direction == Direction.NorthEast:
            self.assertEqual(newX, targetX + 1, 'X should be one 1 more for NorthEast')
            self.assertEqual(newY, targetY - 1, 'Y should be 1 less for NorthEast')
        elif direction == Direction.SouthEast:
            self.assertEqual(newX, targetX + 1, 'X should be one 1 more for SouthEast')
            self.assertEqual(newY, targetY + 1, 'Y should be 1 more for SouthEast')
        elif direction == Direction.NorthWest:
            self.assertEqual(newX, targetX - 1, 'X should be one 1 less for NorthWest')
            self.assertEqual(newY, targetY - 1, 'Y should be 1 less for NorthWest')
        elif direction == Direction.SouthWest:
            self.assertEqual(newX, targetX - 1, 'X should be one 1 less for SouthWest')
            self.assertEqual(newY, targetY + 1, 'Y should be 1 more for SouthWest')

        self.logger.info(f'{direction.name} passed')

    def testComputeTransporterSuccessProbability(self):
        """
        Verifies long-range transporter probability curve: 90% in the same
        quadrant (distance 0), ~51.5% at 3 quadrants, ~50% just over 3 quadrants.
        """
        sameQuadrantProb: float = self._gameEngine.computeTransporterSuccessProbability(distance=0.0)
        threeQuadProb:    float = self._gameEngine.computeTransporterSuccessProbability(distance=3.0)
        fiveQuadProb:     float = self._gameEngine.computeTransporterSuccessProbability(distance=5.0)

        self.assertAlmostEqual(0.9, sameQuadrantProb, places=4)
        self.assertAlmostEqual(0.9 * (0.83 ** 3.0), threeQuadProb, places=4)
        self.assertGreater(threeQuadProb, 0.5)
        self.assertTrue(fiveQuadProb < threeQuadProb, 'The transporter probabilities are not being correctly computed')

    def testAttemptLongRangeTransport(self):
        """
        Verifies attemptLongRangeTransport returns True below the success
        probability threshold and False at or above it.
        """
        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.5):
            self.assertTrue(self._gameEngine.attemptLongRangeTransport(distance=0.0))

        with patch.object(self._gameEngine._intelligence, 'rand', return_value=0.95):
            self.assertFalse(self._gameEngine.attemptLongRangeTransport(distance=0.0))

    def testEvaluateGameOutcomeLostInTransporter(self):
        """
        Verifies evaluateGameOutcome returns LostInTransporter when flagged.
        """
        self._gameState.lostInTransporter = True
        try:
            self.assertEqual(GameOutcome.LostInTransporter, self._gameEngine.evaluateGameOutcome())
        finally:
            self._gameState.lostInTransporter = False

    def _areAllDirectionsValidated(self, testedDirections:  TestedDirections) -> bool:
        """

        Args:
            testedDirections: The tested directions dictionary

        Returns: False if at least one entry is True
        """
        for value in testedDirections.values():
            if value is False:
                return False
        return True

    def _runPhaserTest(self, shooterCoordinates: Coordinates, targetCoordinates: Coordinates, expectedPhaserHit: float):

        distance:           float        = self._computer.computeQuadrantDistance(startSector=shooterCoordinates, endSector=targetCoordinates)
        enemyPower:         float       = 500.0
        powerAmount:        float       = 500.0

        phaserHit: float = self._gameEngine.doPhasers(distance=distance, enemyPower=enemyPower, powerAmount=powerAmount)

        self.assertAlmostEqual(expectedPhaserHit, phaserHit, delta=0.1)
        self.logger.info(f'{phaserHit=}')


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestGameEngine))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
