
from typing import Optional

from logging import Logger
from logging import getLogger

from math import atan2
from math import sin
from math import fabs
from math import sqrt

from random import choice

from codeallybasic.SingletonV3 import SingletonV3

from pytrek.engine.Computer import Computer
from pytrek.engine.Direction import Direction
from pytrek.engine.DirectionData import DirectionData
from pytrek.engine.GameOutcome import GameOutcome
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.ShieldHitData import ShieldHitData
from pytrek.engine.ShipCondition import ShipCondition

from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.GamePieceTypes import Enemy
from pytrek.gui.gamepieces.commander.Commander import Commander
from pytrek.gui.gamepieces.klingon.Klingon import Klingon
from pytrek.gui.gamepieces.supercommander.SuperCommander import SuperCommander

from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import GameEngineState
from pytrek.model.Quadrant import Quadrant

from pytrek.settings.GameSettings import GameSettings

from pytrek.GameState import GameState

#
# dustfac is the interstellar dust attenuation factor—how much of an enemy beam's
# energy survives per sector of distance traveled through space
#
# (SST2K battle.c: dustfac = 0.8 + 0.05 * Rand()).
# Per-sector retention factor (0.80..0.85) raised to sector distance (dustFac ** distance),
# losing ~15-20% per sector.
#
# Example (dustFac = 0.825, Klingon power = 400):
#   1 sector away:  400 * (0.825 ** 1) ≈ 330 units (~82.5% survives)
#   4 sectors away: 400 * (0.825 ** 4) ≈ 185 units (~46.3% survives)
#   7 sectors away: 400 * (0.825 ** 7) ≈ 104 units (~26.0% survives)
#
SST_DUST_FACTOR_BASE:                    float = 0.8
SST_DUST_FACTOR_RANGE:                   float = 0.05
SST_ENEMY_POWER_DECAY_FACTOR:            float = 0.75
SST_LOW_POWER_TORPEDO_THRESHOLD:         float = 500.0
SST_LOW_POWER_TORPEDO_MULTIPLIER:        float = 0.25
SST_KLINGON_TORPEDO_PROBABILITY:         float = 0.0005
SST_COMMANDER_TORPEDO_PROBABILITY:       float = 0.015
SST_SUPER_COMMANDER_TORPEDO_PROBABILITY: float = 0.07

SST_MIN_SHIELD_PROPORTION:               float = 0.1
SST_SHIELD_HIT_OFFSET:                   float = 1.0
SST_SHIELD_ABSORPTION_EFFICIENCY:        float = 0.8
SST_NEGLIGIBLE_HIT_ENERGY_RATIO:         float = 0.005
SST_DOCKED_SHIELD_MULTIPLIER:            float = 2.1
SST_SHIELD_CHANGE_BASE:                  float = 0.25
SST_SHIELD_CHANGE_RANGE:                 float = 0.5


class GameEngine(metaclass=SingletonV3):

    REAL_TIME_CLOCK_TICK: float = 1.0

    """
    Initializes the game singletons in correct order to allow testability.  In
    general the PyTrekView class will initialize them in this order.
    """
    def __init__(self):

        self.logger: Logger = getLogger(__name__)

        self._gameSettings:  GameSettings  = GameSettings()
        self._gameState:     GameState     = GameState()
        self._intelligence:  Intelligence  = Intelligence()
        self._computer:      Computer      = Computer()
        self._deviceManager: DeviceManager = DeviceManager()

        self._accumulatedDelta: float = 0.0
        self._gameClock:        float = 0.0
        self._shieldsChanged:   bool  = False

        self.logger.info(f'GameEngine initialized')

    @property
    def gameClock(self) -> float:
        """
        Read only property

        Returns:    The current real time since the game started (milliseconds)
        """
        return self._gameClock

    @property
    def shieldsChanged(self) -> bool:
        return self._shieldsChanged

    @shieldsChanged.setter
    def shieldsChanged(self, newValue: bool):
        self._shieldsChanged = newValue

    def resetOperationTime(self):
        self._gameState.opTime = 0.0
        self._shieldsChanged   = False

    def freezeState(self) -> GameEngineState:
        """
        Serializes GameEngine real-time clock state to a JSON-compatible dictionary.

        Returns:
            Dictionary containing gameClock and accumulatedDelta
        """
        return {
            'gameClock':        self._gameClock,
            'accumulatedDelta': self._accumulatedDelta,
        }

    def thawState(self, engineData: GameEngineState):
        """
        Restores GameEngine real-time clock state in-place from frozen state data.

        Args:
            engineData: Frozen engine dictionary produced by freezeState()
        """
        self._gameClock        = float(engineData['gameClock'])
        self._accumulatedDelta = float(engineData['accumulatedDelta'])

    def impulse(self, newCoordinates: Coordinates, quadrant: Quadrant, enterprise: Enterprise):
        """

        Args:
            newCoordinates: The new sector coordinates
            quadrant:       The current quadrant travel was in
            enterprise:     The enterprise sprite
        """

        travelDistance: float = self._computer.computeQuadrantDistance(self._gameState.currentSectorCoordinates, newCoordinates)
        quadrant.placeEnterprise(enterprise, newCoordinates)

        self._gameState.currentSectorCoordinates = newCoordinates

        self.updateTimeAfterImpulseTravel(travelDistance=travelDistance)

        if self._gameState.energy < self._gameSettings.minimumImpulseEnergy:
            neededEnergyForImpulseMove = self._gameState.energy
        else:
            neededEnergyForImpulseMove = self.computeEnergyForQuadrantTravel(travelDistance=travelDistance)

        self._gameState.energy = self._gameState.energy - neededEnergyForImpulseMove
        self._gameState.opTime = travelDistance / 0.095

    def inQuadrantWarp(self, newCoordinates: Coordinates, quadrant: Quadrant, enterprise: Enterprise):
        """
        Moves the Enterprise within the current quadrant using warp drive time and energy.

        Args:
            newCoordinates: The destination sector coordinates
            quadrant:       The current quadrant
            enterprise:     The enterprise sprite
        """
        travelDistance: float = self._computer.computeQuadrantDistance(self._gameState.currentSectorCoordinates, newCoordinates)
        quadrant.placeEnterprise(enterprise, newCoordinates)

        self._gameState.currentSectorCoordinates = newCoordinates
        self.consumeWarpResources(travelDistance=travelDistance, warpFactor=self._gameState.warpFactor)

    def consumeWarpResources(self, travelDistance: float, warpFactor: float):
        """
        Deducts warp travel energy and advances stardates/resources for a given distance and warp factor.

        Args:
            travelDistance: Distance traveled in quadrants
            warpFactor:     Warp speed used
        """
        energyConsumed: float = self.computeEnergyForWarpTravel(travelDistance=travelDistance, warpFactor=warpFactor)
        self._gameState.energy -= energyConsumed
        self.updateTimeAfterWarpTravel(travelDistance=travelDistance, warpFactor=warpFactor)

        self.logger.info(f'After warp travel consumed energy: {energyConsumed:.2f}')

    def updateTimeAfterImpulseTravel(self, travelDistance: float):
        """
        Time = dist/0.095;

        Args:
            travelDistance:

        """
        elapsedTime = travelDistance / 0.095
        self._gameState.opTime = elapsedTime
        self._deviceManager.fixDevices(starDate=self._gameState.starDate, opTime=self._gameState.opTime, shipCondition=self._gameState.shipCondition)
        self.updateTime(elapsedTime=elapsedTime)

    def updateTimeAfterWarpTravel(self, travelDistance: float, warpFactor: float):
        """
        Updates both the operation time but the game clock
        Time = 10.0*dist/wfacsq;

        Args:
            travelDistance:  The travel distance
            warpFactor:      The warp factor we are using to get there
        """
        warpSquared: float = warpFactor ** 2
        elapsedTime: float = 10.0 * travelDistance / warpSquared
        if warpSquared <= 0:
            self._gameState.opTime = 0
        else:
            self._gameState.opTime = elapsedTime
        self._deviceManager.fixDevices(opTime=self._gameState.opTime, starDate=self._gameState.starDate, shipCondition=self._gameState.shipCondition)
        self.updateTime(elapsedTime=elapsedTime)

    def updateTime(self, elapsedTime: float):
        """
        Advances the stardate and depletes Federation resources over elapsedTime.

        Args:
            elapsedTime: Stardates elapsed during the operation.
        """
        self._gameState.starDate = self._gameState.starDate + elapsedTime
        self._gameState.consumeGameTime(elapsedTime=elapsedTime)

    def computeEnergyForQuadrantTravel(self, travelDistance: float) -> float:
        """
        power = 20.0 + 100.0*dist;

        Args:
            travelDistance:  How far we traveled in the quadrant

        Returns: The energy necessary to do inter-quadrant travel

        """
        quadrantEnergy: float = 20 + (100.0 * travelDistance)

        self.logger.debug(f"theTravelDistance: '{travelDistance}' quadrantEnergy : '{quadrantEnergy}'")

        return quadrantEnergy

    def computeEnergyForWarpTravel(self, travelDistance: float, warpFactor: float) -> float:
        """

        Args:
            travelDistance: How far
            warpFactor:     How fast

        Returns:    The energy need to travel this far.
        """
        wCube:          float = warpFactor ** 3
        shieldValue:    int   = self._deviceManager.getDevice(DeviceType.Shields).deviceStatus.value
        requiredEnergy: float = (travelDistance + 0.05) + wCube * (shieldValue + 1)

        return requiredEnergy

    def computeEnergyWhenBlocked(self, startSector: Coordinates, endSector: Coordinates) -> float:
        # noinspection SpellCheckingInspection
        """
        C code:
        Time = dist/0.095;
        stopegy = 50.0*dist/Time

        Java:
            power = 20.0 + 100.0*game.dist;
            game.energy -= power;

        Returns:   The Java calculated version

        """
        travelDistance: float = self._computer.computeQuadrantDistance(startSector=startSector, endSector=endSector)
        elapsedTime:    float = travelDistance / 0.095

        self.logger.debug(f'{travelDistance=}  {elapsedTime=}')
        self._gameState.opTime = elapsedTime

        # stopEnergy: float = 50.0 * travelDistance / elapsedTime
        stopEnergy: float = 20.0 + 100.0 * travelDistance

        return stopEnergy

    def computeShieldHit(
        self,
        torpedoHit:         float,
        currentShieldPower: float,
        shieldsChanged:     Optional[bool] = None
    ) -> ShieldHitData:
        """
        Computes shield absorption and residual hull/energy damage using canonical
        SST2K ratios (battle.c attack()):
          - Damaged or down shields absorb nothing and pass the full hit through
          - Minimum active shield deflection proportion: 0.1
          - Docked Enterprise receives starbase shield boost (propor *= 2.1)
          - Mid-shield-change attacks: if you raise or lower your shields on your turn, an enemy
            attacking during that same turn catches the shields in transition (only partially
            raised or lowered), scaling the deflected hit by 0.25 + randreal(0.5) (25%–75%)
          - Shield energy drain is 80% of deflected hit (absorb = 0.8 * hitsh)
          - Negligible bleed-through (< 0.5% of ship energy when propor > 0.1) is fully absorbed

        Args:
            torpedoHit:         The full incoming hit value
            currentShieldPower: Current shield energy remaining
            shieldsChanged:     Optional override for mid-shield-change state (defaults to self._shieldsChanged)

        Returns: Computed shield hit data
        """
        shieldsActive: bool = (
            self._deviceManager.getDeviceStatus(DeviceType.Shields) == DeviceStatus.Up
            and self._deviceManager.isDamaged(DeviceType.Shields) is False
        )
        if shieldsActive is True:
            shieldProportion: float = currentShieldPower / self._gameSettings.defaultFullShields
            if shieldProportion < SST_MIN_SHIELD_PROPORTION:
                shieldProportion = SST_MIN_SHIELD_PROPORTION

            if self._gameState.shipCondition == ShipCondition.Docked:
                shieldProportion *= SST_DOCKED_SHIELD_MULTIPLIER

            shieldDeflectedHit: float = (shieldProportion * torpedoHit) + SST_SHIELD_HIT_OFFSET
            if shieldsChanged is None:
                isShieldsChanging: bool = self._shieldsChanged
            else:
                isShieldsChanging = shieldsChanged

            if isShieldsChanging is True:
                changeFactor: float = SST_SHIELD_CHANGE_BASE + (SST_SHIELD_CHANGE_RANGE * self._intelligence.rand())
                shieldDeflectedHit *= changeFactor

            shieldAbsorptionValue: float = SST_SHIELD_ABSORPTION_EFFICIENCY * shieldDeflectedHit
            if shieldAbsorptionValue > currentShieldPower:
                shieldAbsorptionValue = currentShieldPower

            degradedTorpedoHitValue: float = torpedoHit - shieldDeflectedHit
            if degradedTorpedoHitValue < 0.0:
                degradedTorpedoHitValue = 0.0

            if shieldProportion > SST_MIN_SHIELD_PROPORTION and degradedTorpedoHitValue < SST_NEGLIGIBLE_HIT_ENERGY_RATIO * self._gameState.energy:
                degradedTorpedoHitValue = 0.0
        else:
            shieldAbsorptionValue   = 0.0
            degradedTorpedoHitValue = torpedoHit

        shieldHitData: ShieldHitData = ShieldHitData(shieldAbsorptionValue=shieldAbsorptionValue, degradedTorpedoHitValue=degradedTorpedoHitValue)

        return shieldHitData

    def computeEnemyAttackHit(self, shooter: Enemy, targetPosition: Coordinates) -> float:
        """
        Computes an incoming enemy attack hit value using canonical SST2K
        ratios (battle.c attack()):
          - Standard attacks (99.95% Klingon, 98.5% Commander, 93% SuperCommander)
            are skipped when the Enterprise is docked; otherwise they use
            distance-attenuated disruptor/phaser power and decay shooter.power by 0.75x.
          - Rare torpedo random draws (probability quadrupled when shooter.power < 500)
            fire even when docked and use the full photon torpedo formula via
            computeEnemyTorpedoHit().

        Args:
            shooter:        The attacking enemy game piece
            targetPosition: Enterprise sector coordinates

        Returns: Raw incoming hit value before shield deflection (0.0 if skipped)
        """
        hitValue: float = 0.0
        if shooter.power > 0.0:
            torpedoDraw: float = self._intelligence.rand()
            if shooter.power < SST_LOW_POWER_TORPEDO_THRESHOLD:
                torpedoDraw *= SST_LOW_POWER_TORPEDO_MULTIPLIER

            torpedoThreshold: float = SST_KLINGON_TORPEDO_PROBABILITY
            if isinstance(shooter, SuperCommander):
                torpedoThreshold = SST_SUPER_COMMANDER_TORPEDO_PROBABILITY
            elif isinstance(shooter, Commander):
                torpedoThreshold = SST_COMMANDER_TORPEDO_PROBABILITY

            if torpedoDraw <= torpedoThreshold:
                hitValue = fabs(self.computeEnemyTorpedoHit(shooterPosition=shooter.gameCoordinates,
                                                            targetPosition=targetPosition,
                                                            klingonPower=shooter.power))
            elif self._gameState.shipCondition != ShipCondition.Docked:
                deltaX:   float = float(shooter.gameCoordinates.x - targetPosition.x)
                deltaY:   float = float(shooter.gameCoordinates.y - targetPosition.y)
                distance: float = sqrt((deltaX * deltaX) + (deltaY * deltaY))
                dustFac:  float = SST_DUST_FACTOR_BASE + (SST_DUST_FACTOR_RANGE * self._intelligence.rand())
                hitValue = shooter.power * (dustFac ** distance)
                shooter.power *= SST_ENEMY_POWER_DECAY_FACTOR

        return hitValue

    def computeEnemyTorpedoHit(self, shooterPosition: Coordinates, targetPosition: Coordinates, klingonPower: float) -> float:
        """
        Called by computeEnemyAttackHit() whenever an enemy's random draw triggers a rare full photon torpedo
        (0.05% Klingon, 1.5% Commander, 7% Super-Commander, quadrupled when power < 500),
        matching SST2K's torpedo() hit formula.

         StarTrekScreen: Yowzah!  A dirty rotten Klingon at (7,7) took a shot at me (3,7)

        jx,jy is section position of shooter
        sectx,secty is section position of what we hit

        r = (Rand()+Rand())*0.5 -0.5;
        r += 0.002*kpower[l]*r;

        double course = 1.90985 * atan2((double)secty-jy, (double)jx-sectx);
        double ac = course + 0.25*r;
        double angle = (15.0-ac)*0.5235988;
        double bullseye = (15.0 - course)*0.5235988;

        inx,iny is sector position of thing we hit

        *hit = 700.0 + 100.0*Rand() - 1000.0*sqrt(square(ix-inx)+square(iy-iny)) * fabs(sin(bullseye-angle));
        *hit = fabs(*hit);

        Returns:

        """
        r: float = (self._intelligence.rand() + self._intelligence.rand()) * 0.5 - 0.5

        r += 0.002 * klingonPower * r
        self.logger.debug(f"{r=}")

        jx = shooterPosition.x
        jy = shooterPosition.y

        sectx = targetPosition.x
        secty = targetPosition.y

        rads = atan2(secty-jy, jx-sectx)
        self.logger.debug(f" (jx,jy): ({jx}, {jy}), (sectx,secty): ({sectx},{secty}) - rads: {rads}")

        course: float = (1.90985 * rads) + (0.25 * r)
        self.logger.debug(f"{course=}")

        ac: float = course + 0.25 * r

        angle:    float = (15.0-ac) * 0.5235988
        bullseye: float = (15.0 - course)*0.5235988

        self.logger.debug(f"{angle=} {bullseye=}")

        inx = targetPosition.x
        iny = targetPosition.y
        ix  = shooterPosition.x
        iy  = shooterPosition.y

        def square(num) -> float:
            return num * num

        hit = 700.0 + (100.0 * self._intelligence.rand()) - \
            (1000.0 * sqrt(square(ix-inx) + square(iy-iny))) * fabs(sin(bullseye-angle))

        return hit

    def computeHitValueOnKlingon(self, enterprisePosition: Coordinates, klingonPosition: Coordinates, klingonPower: float) -> float:
        """
            bullseye = (15.0 - course)*0.5235988;
            r = (rand() + rand()) * 0.5 - 0.5;
            r += 0.002*game.kpower[loop]*r;

            ac=course + 0.25*r;
            angle = (15.0-ac)*0.5235988;
            inx, iny are game coordinates of the Enterprise

            h1 = 700.0 + 100.0*Rand() - 1000.0 * sqrt(square(ix-inx)+square(iy-iny)) * fabs(sin(bullseye-angle));
            h1 = fabs(h1);

        Args:
            enterprisePosition:
            klingonPosition:
            klingonPower:

        Returns  A computed answer based on the old SST `C` code
        """
        inx: int = enterprisePosition.x
        iny: int = enterprisePosition.y
        ix: int  = klingonPosition.x
        iy: int  = klingonPosition.y

        squaredX: float = self._intelligence.square(ix-inx)
        squaredY: float = self._intelligence.square(iy-iny)
        distance: float = sqrt(squaredX + squaredY)

        course:   float = self._computeCourse(start=enterprisePosition, end=klingonPosition)
        bullsEye: float = (15.0 - course) * 0.5235988
        r:        float = self._intelligence.rand() * self._intelligence.rand() * 0.5 - 0.5
        r = r + 0.002 * klingonPower * r

        ac:    float = course + 0.25 * r
        angle: float = (15.0 - ac) * 0.5235988

        h1: float = 700.0 + 100.0 * self._intelligence.rand() - 1000.0 * distance * fabs(sin(bullsEye - angle))

        return fabs(h1)

    def degradeEnergyLevel(self, degradedTorpedoValue: float):
        """

        Args:
            degradedTorpedoValue: Value of torpedo hit after accounting for
            the hit on the shield
        """
        self._gameState.energy -= degradedTorpedoValue
        self.logger.debug(f"Degraded energy level: {self._gameState.energy:.4f}")
        if self._gameState.energy < 0:
            self._gameState.energy = 0

    def degradeShields(self, shieldAbsorptionValue: float):

        if shieldAbsorptionValue > self._gameState.shieldEnergy:
            shieldAbsorptionValue = self._gameState.shieldEnergy
        self._gameState.shieldEnergy -= shieldAbsorptionValue
        if self._gameState.shieldEnergy <= 0:
            self._gameState.shieldEnergy = 0
            self._deviceManager.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Down)

    def updateRealTimeClock(self, deltaTime: float):
        """
        Essentially our real time clock ticks every REAL_TIME_CLOCK_TICK second(s).  The
        Args:
            deltaTime:  Diff in time since last time this method was called
        """
        self._accumulatedDelta += deltaTime

        if self._accumulatedDelta > GameEngine.REAL_TIME_CLOCK_TICK:
            self._gameClock += self._accumulatedDelta
            self._accumulatedDelta = 0.0
            self.logger.debug(f'Game Clock: {self._gameClock:.3f}')

    def computeCloseCoordinates(self, targetCoordinates: Coordinates) -> DirectionData:
        """

        Args:
            targetCoordinates:  The location occupied by an object that we bumped up against

        Returns:  Coordinates somewhere around the target we bumped

        """
        x: int = targetCoordinates.x
        y: int = targetCoordinates.y
        newX: int = 0
        newY: int = 0
        direction: Direction = self.randomDirection()
        if direction == Direction.North:
            newX = x
            newY = y - 1
        elif direction == Direction.South:
            newX = x
            newY = y + 1
        elif direction == Direction.East:
            newX = x + 1
            newY = y
        elif direction == Direction.West:
            newX = x - 1
            newY = y
        elif direction == Direction.NorthEast:
            newX = x + 1
            newY = y - 1
        elif direction == Direction.SouthEast:
            newX = x + 1
            newY = y + 1
        elif direction == Direction.NorthWest:
            newX = x - 1
            newY = y - 1
        elif direction == Direction.SouthWest:
            newX = x - 1
            newY = y + 1

        closeCoordinates: Coordinates = Coordinates(x=newX, y=newY)

        directionData: DirectionData = DirectionData(coordinates=closeCoordinates, direction=direction)

        return directionData

    def randomDirection(self) -> Direction:
        """"""
        return choice(list(Direction))

    def doPhasers(self, distance: float, enemyPower: float, powerAmount: float):
        """
        This codes does a single hit at a time

        Caller should check to make sure there is an enemy at the target coordinates
        Caller should indicate via console message that we are locked on target

        ```java
            hits[i] = fabs(game.kpower[i])/(PHASEFAC*pow(0.90,game.kdist[i]));

           over = (0.01 + 0.05*tk.rand())*hits[i];
           temp = powrem;
           powrem -= hits[i] + over;
           if (powrem <= 0 && temp < hits[i]) hits[i] = temp;
           if (powrem <= 0) over = 0.0;
           extra += over;
           bursts [i] = hits [i] + over;
        ```
        Args:
            distance:       sector distance between enterprise and enemy we are shooting at
            enemyPower:     The enemy's power reserve
            powerAmount:    The amount of power to expend
        Returns:
        """
        phaserBurstToTerminate: float = self._gameSettings.phaserBurstToTerminate

        rPow:   float = powerAmount
        powRem: float = rPow

        if enemyPower <= phaserBurstToTerminate:
            hit: float = phaserBurstToTerminate
        else:
            phaserFactor: float = self._gameSettings.phaserFactor

            hit = fabs(enemyPower / (phaserFactor * pow(0.90, distance)))
            over: float = (0.01 + 0.05 * self._intelligence.rand()) * hit

            temp: float = powRem

            powRem -= hit + over
            if powRem <= 0 and temp < hit:
                hit = temp

        return hit

    def hitThem(self, distance: float, hit: float, enemyPower: float) -> float:
        # noinspection SpellCheckingInspection
        """
        Register Phaser hit on enemy

        ```c
            dustfac = 0.9 + 0.01*Rand();
            hit = wham*pow(dustfac,kdist[kk]);
            kpini = kpower[kk];
            kp = fabs(kpini);
            if (phasefac*hit < kp) kp = phasefac*hit;
            kpower[kk] -= (kpower[kk] < 0 ? -kp: kp);
            kpow = kpower[kk];
        ```
        Args:
            distance:   sector distance between enterprise and enemy we are shooting at
            hit:        Hit to apply to enemy
            enemyPower: The power the enemy we want to hurt currently has

        Returns:  The power drain to apply to the enemy
        """

        phaserFactor: float = self._gameSettings.phaserFactor

        wham:       float = hit
        dustFactor: float = 0.9 + 0.01 * self._intelligence.rand()

        damage: float = wham * pow(dustFactor, distance)

        kpInit: float = enemyPower
        kp:     float = fabs(kpInit)
        if phaserFactor * damage < kp:
            kp = phaserFactor * damage

        return kp

    def decrementEnemyCount(self, enemy: Enemy):
        """
        Decrements the appropriate enemy counter and recomputes remaining game
        time from the Federation resource pool (SST2K recompute()).

        Args:
            enemy: The enemy we just whacked.
        """

        if isinstance(enemy, Klingon) is True:
            self._gameState.remainingKlingons -= 1
            assert self._gameState.remainingKlingons >= 0, 'Klingon count went negative; Logic error; Fix it!'
        elif isinstance(enemy, Commander) is True:
            self._gameState.remainingCommanders -= 1
            assert self._gameState.remainingCommanders >= 0, 'Commander count went negative; Logic error; Fix it!'
        elif isinstance(enemy, SuperCommander):
            self._gameState.remainingSuperCommanders -= 1
            assert self._gameState.remainingSuperCommanders >= 0, 'SuperCommander count went negative; Logic error; Fix it!'

        self._gameState.recomputeRemainingGameTime()

    def isEnterpriseAdjacentToBase(self, shipPosition: Coordinates, basePosition: Coordinates) -> bool:
        """
        ```Java
            adjacent = ((int) Math.abs(sc.x-game.base.x) <= 1) &&  ( (int) Math.abs(sc.y-game.base.y) <= 1);
        ```
        Args:
            shipPosition:
            basePosition:

        Returns: 'True' if were are adjacent to the Star Base, else 'False'
        """
        adjacent: bool = False

        if abs(shipPosition.x - basePosition.x) <= 1 and abs(shipPosition.y - basePosition.y) <= 1:
            adjacent = True

        return adjacent

    def resetEnergyLevels(self):

        self._gameState.energy          = self._gameSettings.initialEnergyLevel
        self._gameState.shieldEnergy    = self._gameSettings.initialShieldEnergy
        self._gameState.torpedoCount    = self._gameSettings.initialTorpedoCount

        # TODO
        # self._gameState.lifeSupportReserves = self._gameSettings.initialLifeSupportReserves

    def computeTransporterSuccessProbability(self, distance: float) -> float:
        """
        Computes the long-range transporter rematerialization success probability
        for a given galactic quadrant distance using:
            probability = 0.9 * (0.83 ** distance)

        At distance 0.0 (same quadrant as the nearest starbase), the best-case
        chance of rematerializing is 90%.  Approximate success rates:
            - 0 quadrants (same quadrant): 90.0%
            - 1 quadrant:                  74.7%
            - 2 quadrants:                 62.0%
            - 3 quadrants:                 51.5%
            - ~3.15 quadrants:             50.0%

        Args:
            distance: Galactic distance in quadrants to the nearest starbase

        Returns: A probability strictly above 0.0 and up to (including)
        gameSettings.transporterBaseProbability (0.9 by default).
        """
        baseProbability:  float = self._gameSettings.transporterBaseProbability
        decayPerQuadrant: float = self._gameSettings.transporterDecayPerQuadrant
        probability:      float = baseProbability * (decayPerQuadrant ** distance)
        return probability

    def attemptLongRangeTransport(self, distance: float) -> bool:
        """
        Determines whether a starbase long-range transporter beam succeeds in
        rematerializing the Enterprise based on distance.

        Args:
            distance: Galactic distance in quadrants to the nearest starbase

        Returns: True if rematerialization succeeds, False otherwise
        """
        successProbability: float = self.computeTransporterSuccessProbability(distance=distance)
        reMaterialized:     bool  = self._intelligence.rand() < successProbability
        return reMaterialized

    def evaluateGameOutcome(self) -> GameOutcome:
        """
        Evaluates current game state to determine if the game is active or has reached
        a terminal victory or defeat condition.
        """
        outcome:      GameOutcome = GameOutcome.Active
        totalEnemies: int         = (
            self._gameState.remainingKlingons
            + self._gameState.remainingCommanders
            + self._gameState.remainingSuperCommanders
        )
        if self._gameState.lostInTransporter is True:
            outcome = GameOutcome.LostInTransporter
        elif self._gameState.energy <= 0.0:
            outcome = GameOutcome.OutOfEnergy
        elif self._gameState.remainingGameTime <= 0.0:
            outcome = GameOutcome.TimeExpired
        elif totalEnemies == 0:
            outcome = GameOutcome.Victory

        return outcome

    def _computeCourse(self, start: Coordinates, end: Coordinates) -> float:
        """
        These were original calculations;   Mine seem more correct.

        course = 1.90985932*atan2(deltaX, deltaY);

        double course = 1.90985 * atan2((double)secty-jy, (double)jx-sectx);

        Args:
            start: Start coordinates
            end:   Target coordinates

        Returns:  A game course in radians
        """

        deltaX: int = end.x - start.x
        deltaY: int = end.y - start.y
        course: float = atan2(deltaY, deltaX)

        return course
