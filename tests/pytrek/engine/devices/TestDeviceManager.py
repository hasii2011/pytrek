
from typing import List

from unittest import TestSuite
from unittest import main as unitTestMain
from unittest.mock import MagicMock
from unittest.mock import patch

from pytrek.CommandHandler import CommandHandler
from pytrek.GameState import GameState
from pytrek.SoundMachine import SoundMachine
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.Intelligence import CriticalHitDamage
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.PlayerType import PlayerType
from pytrek.engine.ShipCondition import ShipCondition

from pytrek.engine.devices.Device import Device
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceManager import DeviceManager

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.MessageConsoleSection import MessageConsoleSection
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.klingon.Klingon import Klingon

from pytrek.mediators.EnterpriseMediator import EnterpriseMediator
from pytrek.mediators.EnterprisePhaserMediator import EnterprisePhaserMediator
from pytrek.mediators.EnterprisePhaserMediator import HIGH_SPEED_SHIELD_CONTROL_ENERGY
from pytrek.mediators.EnterpriseTorpedoMediator import EnterpriseTorpedoMediator
from pytrek.mediators.GalaxyMediator import GalaxyMediator
from pytrek.mediators.KlingonTorpedoMediator import KlingonTorpedoMediator

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Quadrant import Quadrant

from tests.ProjectTestBase import ProjectTestBase


BASIC_DAMAGE = 4.0


class TestDeviceManager(ProjectTestBase):
    """
    """
    @classmethod
    def setUpClass(cls):
        """"""
        super().setUpClass()
        ProjectTestBase.resetSingletons()

    def setUp(self):
        super().setUp()

        self._deviceManager: DeviceManager = DeviceManager()
        self._intelligence:  Intelligence  = Intelligence()

    def testGetDevice(self):

        devices: DeviceManager = DeviceManager()

        testDevice: Device = devices.getDevice(DeviceType.DeathRay)

        self.assertEqual(first=testDevice.deviceType, second=DeviceType.DeathRay, msg='Got wrong device')

    def testSetDeviceStatus(self):

        devices: DeviceManager = DeviceManager()
        devices.setDeviceStatus(deviceType=DeviceType.LifeSupport, deviceStatus=DeviceStatus.Damaged)

        lifeSupport: Device = devices.getDevice(DeviceType.LifeSupport)

        self.assertEqual(first=lifeSupport.deviceStatus, second=DeviceStatus.Damaged, msg='Device did not change status')

        devices.setDeviceStatus(deviceType=DeviceType.LifeSupport, deviceStatus=DeviceStatus.Down)

        lf2: Device = devices.getDevice(DeviceType.LifeSupport)

        self.assertEqual(first=lf2.deviceStatus, second=DeviceStatus.Down, msg='Status did not change')

    def testDevicesRepr(self):
        self.logger.info(f"Device Manager: {self._deviceManager}")

    def testFixDevices(self):

        self._deviceManager.getDevice(DeviceType.Phasers).damage       = BASIC_DAMAGE
        self._deviceManager.getDevice(DeviceType.Phasers).deviceStatus = DeviceStatus.Damaged

        travelDistance: float = 3.162222
        warpFactor:     float = 5.0
        warpSquared:    float = warpFactor ** 2
        elapsedTime:    float = 10.0 * travelDistance / warpSquared
        opTime:         float = elapsedTime
        starDate:       float = self._intelligence.generateInitialStarDate()

        self._deviceManager.fixDevices(opTime=opTime, starDate=starDate, shipCondition=ShipCondition.Green)

        repairedValue: float = BASIC_DAMAGE - elapsedTime

        repairedDevice: Device = self._deviceManager.getDevice(DeviceType.Phasers)
        updatedFix:     float  = repairedDevice.damage

        self.assertAlmostEqual(first=repairedValue, second=updatedFix, delta=1e-7, msg="Not enough repair")

        self.logger.info(f"{repairedValue=} {updatedFix=}")

    def testFixDevicesNoOpTime(self):

        opTime:   float = 0.0
        starDate: float = self._intelligence.generateInitialStarDate()

        self._deviceManager.getDevice(DeviceType.PhotonTubes).damage       = BASIC_DAMAGE
        self._deviceManager.getDevice(DeviceType.PhotonTubes).deviceStatus = DeviceStatus.Damaged

        self._deviceManager.fixDevices(opTime=opTime, starDate=starDate, shipCondition=ShipCondition.Green)

        repairedDevice: Device = self._deviceManager.getDevice(DeviceType.PhotonTubes)
        updatedFix:     float  = repairedDevice.damage

        self.assertEqual(first=BASIC_DAMAGE, second=updatedFix, msg="Should not have been repaired")
        self.logger.info(f"updatedFix: {updatedFix} {BASIC_DAMAGE=}")

    def testFixDeathRayNotDockedNotFixed(self):

        self._deviceManager.getDevice(DeviceType.DeathRay).damage       = BASIC_DAMAGE
        self._deviceManager.getDevice(DeviceType.DeathRay).deviceStatus = DeviceStatus.Damaged

        opTime:   float = 2
        starDate: float = self._intelligence.generateInitialStarDate()

        self._deviceManager.fixDevices(opTime=opTime, starDate=starDate, shipCondition=ShipCondition.Green)

        self.assertEqual(BASIC_DAMAGE, self._deviceManager.getDevice(DeviceType.DeathRay).damage, 'Should not be fixable')

    def testFixDeathRayDockedAndFixed(self):

        self._deviceManager.getDevice(DeviceType.DeathRay).damage       = BASIC_DAMAGE
        self._deviceManager.getDevice(DeviceType.DeathRay).deviceStatus = DeviceStatus.Damaged

        opTime:   float = 2
        starDate: float = self._intelligence.generateInitialStarDate()

        self._deviceManager.fixDevices(opTime=opTime, starDate=starDate, shipCondition=ShipCondition.Docked)

        self.assertEqual(BASIC_DAMAGE - opTime, self._deviceManager.getDevice(DeviceType.DeathRay).damage, 'Should be fixable')

    def testSetDeviceDamageUpdatesStatusAndIsDamaged(self):

        self._deviceManager.setDeviceDamage(deviceType=DeviceType.WarpEngines, damageValue=3.5)
        self.assertEqual(3.5, self._deviceManager.getDeviceDamage(DeviceType.WarpEngines))
        self.assertEqual(DeviceStatus.Damaged, self._deviceManager.getDeviceStatus(DeviceType.WarpEngines))
        self.assertTrue(self._deviceManager.isDamaged(DeviceType.WarpEngines))

        self._deviceManager.setDeviceDamage(deviceType=DeviceType.WarpEngines, damageValue=-1.0)
        self.assertEqual(0.0, self._deviceManager.getDeviceDamage(DeviceType.WarpEngines))
        self.assertEqual(DeviceStatus.Up, self._deviceManager.getDeviceStatus(DeviceType.WarpEngines))
        self.assertFalse(self._deviceManager.isDamaged(DeviceType.WarpEngines))

    def testIncrementDeviceDamageIsAdditive(self):

        self._deviceManager.setDeviceDamage(deviceType=DeviceType.Phasers, damageValue=0.0)
        self._deviceManager.incrementDeviceDamage(deviceType=DeviceType.Phasers, extraDamage=2.5)
        self._deviceManager.incrementDeviceDamage(deviceType=DeviceType.Phasers, extraDamage=1.5)
        self._deviceManager.incrementDeviceDamage(deviceType=DeviceType.Phasers, extraDamage=-5.0)

        self.assertAlmostEqual(4.0, self._deviceManager.getDeviceDamage(DeviceType.Phasers))
        self.assertEqual(DeviceStatus.Damaged, self._deviceManager.getDeviceStatus(DeviceType.Phasers))
        self.assertTrue(self._deviceManager.isDamaged(DeviceType.Phasers))

    def testDegradeShieldsToZeroSetsShieldsDown(self):

        self.resetSingletons()
        gameState:     GameState     = GameState()
        gameEngine:    GameEngine    = GameEngine()
        deviceManager: DeviceManager = DeviceManager()

        gameState.shieldEnergy = 100.0
        gameEngine.degradeShields(shieldAbsorptionValue=150.0)

        self.assertEqual(0.0, gameState.shieldEnergy)
        self.assertEqual(DeviceStatus.Down, deviceManager.getDeviceStatus(DeviceType.Shields))

    def testApplyCriticalHitDamageAndShieldKnockdown(self):

        self.resetSingletons()
        GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        mediator: KlingonTorpedoMediator = KlingonTorpedoMediator()
        fakeHits = [
            CriticalHitDamage(deviceType=DeviceType.Phasers, extraDamage=2.5),
            CriticalHitDamage(deviceType=DeviceType.Shields, extraDamage=3.0),
        ]

        with patch.object(Intelligence, 'computeCriticalHitDamage', return_value=fakeHits):
            mediator._applyCriticalHitDamage(hitValue=600.0)

        self.assertAlmostEqual(2.5, deviceManager.getDeviceDamage(DeviceType.Phasers))
        self.assertEqual(DeviceStatus.Damaged, deviceManager.getDeviceStatus(DeviceType.Phasers))
        self.assertAlmostEqual(3.0, deviceManager.getDeviceDamage(DeviceType.Shields))
        self.assertEqual(DeviceStatus.Down, deviceManager.getDeviceStatus(DeviceType.Shields))

    def testCommandHandlerGatesDamagedDevices(self):

        self.resetSingletons()
        GameState()
        deviceManager: DeviceManager = DeviceManager()
        mockView:      MagicMock     = MagicMock()
        handler:       CommandHandler = CommandHandler(view=mockView)

        self.assertTrue(handler._isDeviceOperational(DeviceType.Phasers, 'Phasers are damaged.'))

        deviceManager.setDeviceDamage(DeviceType.Phasers, 2.0)
        self.assertFalse(handler._isDeviceOperational(DeviceType.Phasers, 'Phasers are damaged.'))
        mockView.messageConsoleSection.displayMessage.assert_called_once()

    def testImpulseMoveBlockedWhenImpulseEnginesDamaged(self):

        self.resetSingletons()
        GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        quadrant:   Quadrant   = Quadrant(coordinates=Coordinates(2, 2))
        enterprise: Enterprise = Enterprise()
        startPos:   Coordinates = Coordinates(2, 2)
        targetPos:  Coordinates = Coordinates(3, 2)
        quadrant.placeEnterprise(enterprise=enterprise, coordinates=startPos)

        deviceManager.setDeviceDamage(DeviceType.ImpulseEngines, 3.0)
        enterpriseMediator: EnterpriseMediator = EnterpriseMediator()
        with patch.object(SoundMachine, 'playSound'):
            enterpriseMediator.doImpulseMove(quadrant=quadrant, enterpriseCoordinates=startPos, targetCoordinates=targetPos)

        self.assertEqual(startPos, quadrant.enterpriseCoordinates, 'Enterprise must not move when impulse engines are damaged')

    def testDamagedShieldsDoNotAbsorbEnemyAttack(self):

        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        quadrant:   Quadrant   = Quadrant(coordinates=Coordinates(3, 3))
        enterprise: Enterprise = Enterprise()
        quadrant.placeEnterprise(enterprise=enterprise, coordinates=Coordinates(2, 2))
        klingon: Klingon = quadrant.addKlingon()

        gameState.shieldEnergy = 2000.0
        beforeEnergy: float    = gameState.energy
        deviceManager.setDeviceDamage(DeviceType.Shields, 4.0)

        mediator: KlingonTorpedoMediator = KlingonTorpedoMediator()
        with patch.object(SoundMachine, 'playSound'):
            with patch.object(GameEngine, 'computeEnemyAttackHit', return_value=200.0):
                with patch.object(Intelligence, 'computeCriticalHitDamage', return_value=[]):
                    mediator._computeDamage(quadrant=quadrant, shooter=klingon)

        self.assertAlmostEqual(2000.0, gameState.shieldEnergy, msg='Damaged shields should not absorb hit')
        self.assertAlmostEqual(float(beforeEnergy) - 200.0, float(gameState.energy), msg='Full hit should bypass damaged shields')

    def testWarpOverspeedSetsWarpEnginesDamaged(self):

        self.resetSingletons()
        GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        galaxyMediator: GalaxyMediator = GalaxyMediator()
        galaxyMediator._damageTheEngines()

        self.assertGreater(deviceManager.getDeviceDamage(DeviceType.WarpEngines), 0.0)
        self.assertEqual(DeviceStatus.Damaged, deviceManager.getDeviceStatus(DeviceType.WarpEngines))
        self.assertTrue(deviceManager.isDamaged(DeviceType.WarpEngines))

    def testPhaserOverheatDamagesPhasersAndInvokesCallback(self):

        self.resetSingletons()
        GameState()
        deviceManager: DeviceManager       = DeviceManager()
        intelligence:  Intelligence        = Intelligence()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        self.assertEqual(0.0, intelligence.computePhaserOverheatDamage(phaserPower=1500.0, playerType=PlayerType.Good))
        with patch.object(Intelligence, 'rand', side_effect=[0.01, 0.5]):
            overheatDamage: float = intelligence.computePhaserOverheatDamage(phaserPower=2000.0, playerType=PlayerType.Good)
        self.assertGreater(overheatDamage, 0.0)

        callbackMock: MagicMock                = MagicMock()
        quadrant:     Quadrant                 = Quadrant(coordinates=Coordinates(3, 3))
        mediator:     EnterprisePhaserMediator = EnterprisePhaserMediator(volleyCompleteCallback=callbackMock)

        with patch.object(SoundMachine, 'playSound'):
            with patch.object(Intelligence, 'computePhaserOverheatDamage', return_value=2.5):
                overheated: bool = mediator._didPhasersOverheat(quadrant=quadrant, phaserPower=2000.0)

        self.assertTrue(overheated)
        self.assertAlmostEqual(2.5, deviceManager.getDeviceDamage(DeviceType.Phasers))
        self.assertEqual(DeviceStatus.Damaged, deviceManager.getDeviceStatus(DeviceType.Phasers))
        callbackMock.assert_called_once_with(quadrant)

    def testTorpedoMisfireDamagesPhotonTubes(self):

        self.resetSingletons()
        GameState()
        deviceManager: DeviceManager       = DeviceManager()
        intelligence:  Intelligence        = Intelligence()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        with patch.object(Intelligence, 'rand', return_value=0.50):
            self.assertEqual(0.0, intelligence.computeTorpedoMisfireDamage(playerType=PlayerType.Good))

        with patch.object(Intelligence, 'rand', side_effect=[0.10, 0.50]):
            misfireDamage: float = intelligence.computeTorpedoMisfireDamage(playerType=PlayerType.Good)
        self.assertGreater(misfireDamage, 0.0)

        mediator: EnterpriseTorpedoMediator = EnterpriseTorpedoMediator()
        with patch.object(Intelligence, 'computeTorpedoMisfireDamage', return_value=3.0):
            tubesDamaged: bool = mediator._didMisfireDamagePhotonTubes()

        self.assertTrue(tubesDamaged)
        self.assertAlmostEqual(3.0, deviceManager.getDeviceDamage(DeviceType.PhotonTubes))
        self.assertEqual(DeviceStatus.Damaged, deviceManager.getDeviceStatus(DeviceType.PhotonTubes))

    def testCollisionDamageDamagesDevicesAndKnocksShieldsDown(self):

        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        intelligence:  Intelligence        = Intelligence()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        computedHits: List[CriticalHitDamage] = intelligence.computeCollisionDamage(opTime=0.5, playerType=PlayerType.Good)
        self.assertGreaterEqual(len(computedHits), 1)
        self.assertLessEqual(len(computedHits), 3)
        for hit in computedHits:
            self.assertGreater(hit.extraDamage, 0.5)

        gameState.opTime = 0.25
        deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Up)
        fakeHits: List[CriticalHitDamage] = [
            CriticalHitDamage(deviceType=DeviceType.ShortRangeSensors, extraDamage=2.0),
            CriticalHitDamage(deviceType=DeviceType.Shields, extraDamage=1.5),
        ]

        mediator: EnterpriseMediator = EnterpriseMediator()
        with patch.object(Intelligence, 'computeCollisionDamage', return_value=fakeHits):
            mediator._applyCollisionDamage()

        self.assertAlmostEqual(2.0, deviceManager.getDeviceDamage(DeviceType.ShortRangeSensors))
        self.assertEqual(DeviceStatus.Damaged, deviceManager.getDeviceStatus(DeviceType.ShortRangeSensors))
        self.assertAlmostEqual(1.5, deviceManager.getDeviceDamage(DeviceType.Shields))
        self.assertEqual(DeviceStatus.Down, deviceManager.getDeviceStatus(DeviceType.Shields))

    def testPhaserShieldInterlockDownFree(self):
        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Down)
        gameState.energy = 1000.0
        mediator: EnterprisePhaserMediator = EnterprisePhaserMediator()

        with patch.object(SoundMachine, 'playSound'):
            allowed: bool = mediator._handleShieldInterlock(phaserPower=250.0, raiseShieldsAfterPhasers=True)
        self.assertTrue(allowed)
        self.assertAlmostEqual(1000.0, gameState.energy)

    def testPhaserShieldInterlockDeductsHighSpeedCost(self):
        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Up)
        gameState.energy = 1000.0
        mediator: EnterprisePhaserMediator = EnterprisePhaserMediator()

        with patch.object(SoundMachine, 'playSound'):
            allowed: bool = mediator._handleShieldInterlock(phaserPower=250.0, raiseShieldsAfterPhasers=True)
        self.assertTrue(allowed)
        self.assertEqual(1000.0 - HIGH_SPEED_SHIELD_CONTROL_ENERGY, gameState.energy)
        self.assertEqual(DeviceStatus.Up, deviceManager.getDeviceStatus(DeviceType.Shields))

    def testPhaserShieldInterlockBlocksWhenEnergyInsufficient(self):
        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Up)
        gameState.energy = 300.0
        mediator: EnterprisePhaserMediator = EnterprisePhaserMediator()

        with patch.object(SoundMachine, 'playSound'):
            allowed: bool = mediator._handleShieldInterlock(phaserPower=250.0, raiseShieldsAfterPhasers=True)
        self.assertFalse(allowed)
        self.assertAlmostEqual(300.0, gameState.energy)
        self.assertEqual(DeviceStatus.Up, deviceManager.getDeviceStatus(DeviceType.Shields))

    def testPhaserShieldInterlockNoOptionLowersShields(self):
        self.resetSingletons()
        gameState:     GameState           = GameState()
        deviceManager: DeviceManager       = DeviceManager()
        consoleProxy:  MessageConsoleProxy = MessageConsoleProxy()
        consoleProxy.console = MessageConsoleSection(left=0, bottom=0, width=100, height=100)

        deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Up)
        gameState.energy = 1000.0
        mediator: EnterprisePhaserMediator = EnterprisePhaserMediator()

        allowed: bool = mediator._handleShieldInterlock(phaserPower=250.0, raiseShieldsAfterPhasers=False)
        self.assertTrue(allowed)
        self.assertAlmostEqual(1000.0, gameState.energy)
        self.assertEqual(DeviceStatus.Down, deviceManager.getDeviceStatus(DeviceType.Shields))


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestDeviceManager))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
