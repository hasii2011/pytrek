
from typing import List
from typing import Tuple

from logging import DEBUG
from logging import Logger
from logging import getLogger

from collections import namedtuple
from dataclasses import dataclass

from random import randint
from random import random
from random import choice

from math import fabs
from math import log

from codeallybasic.SingletonV3 import SingletonV3

from pytrek.Constants import MAX_QUADRANT_X_COORDINATE
from pytrek.Constants import MAX_QUADRANT_Y_COORDINATE
from pytrek.Constants import MAX_SECTOR_X_COORDINATE
from pytrek.Constants import MAX_SECTOR_Y_COORDINATE
from pytrek.Constants import MINIMUM_SAFE_WARP_FACTOR
from pytrek.Constants import MIN_QUADRANT_X_COORDINATE
from pytrek.Constants import MIN_QUADRANT_Y_COORDINATE
from pytrek.Constants import MIN_SECTOR_X_COORDINATE
from pytrek.Constants import MIN_SECTOR_Y_COORDINATE

from pytrek.engine.Direction import Direction
from pytrek.engine.GameType import GameType
from pytrek.engine.LRScanCoordinates import LRScanCoordinates
from pytrek.engine.PlayerType import PlayerType
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceManager import DeviceManager

from pytrek.gui.gamepieces.PlanetType import PlanetType

from pytrek.model.Coordinates import Coordinates
from pytrek.model.DataTypes import LRScanCoordinatesList

from pytrek.settings.GameSettings import GameSettings
from pytrek.settings.TorpedoSpeeds import TorpedoSpeeds

TractorBeamComputation = namedtuple('TractorBeamComputation', 'warpFactor, distance, wSquared')

# SST2K Klingon generation polynomial factors:
#   inkling = int(2.0 * intime * ((skill + 1 - 2.0 * rand()) * skill * 0.1 + 0.15))
KLINGON_TIME_MULTIPLIER: float = 2.0
KLINGON_RANDOM_FACTOR:   float = 2.0
KLINGON_SKILL_SCALE:     float = 0.1
KLINGON_BASE_OFFSET:     float = 0.15

# Inverts the 1..5 PlayerType skill scale (Novice=1 ... Emeritus=5) into a
# 5..1 enemy firing interval multiplier (Emeritus=x1 fastest, Novice=x5 slowest).
SKILL_SCALE_INVERSION_BASE: int = PlayerType.Emeritus.value + 1

# SST2K 1000-point weighted device table for critical-hit selection (randdevice).
type DeviceDamageWeight  = Tuple[DeviceType, int]
type DeviceDamageWeights = List[DeviceDamageWeight]

DEVICE_DAMAGE_WEIGHT_TOTAL: int = 1000
DEVICE_DAMAGE_WEIGHTS: DeviceDamageWeights = [
    (DeviceType.ShortRangeSensors, 105),
    (DeviceType.LongRangeSensors,  105),
    (DeviceType.Phasers,           120),
    (DeviceType.PhotonTubes,       120),
    (DeviceType.LifeSupport,        25),
    (DeviceType.WarpEngines,        65),
    (DeviceType.ImpulseEngines,     70),
    (DeviceType.Shields,           145),
    (DeviceType.SubspaceRadio,      30),
    (DeviceType.ShuttleCraft,       45),
    (DeviceType.Computer,           15),
    (DeviceType.NavigationSystem,   20),
    (DeviceType.Transporter,        75),
    (DeviceType.ShieldControl,      20),
    (DeviceType.DeathRay,           10),
    (DeviceType.SpaceProbe,         30),
]
"""
Maps each DeviceType to its out-of-1000 critical-hit weight from SST2K's
randdevice() table so exposed systems (Shields, Phasers, Photon Tubes, Sensors)
are damaged more often than protected ones (Computer, Death Ray).
"""

# SST2K critical-hit (fry) formula constants.
CRITICAL_HIT_THRESHOLD_BASE:       float = 275.0
CRITICAL_HIT_SKILL_STEP:           float = 25.0
CRITICAL_HIT_THRESHOLD_MIN_SCALE:  float = 1.0
CRITICAL_HIT_THRESHOLD_MAX_SCALE:  float = 1.5
CRITICAL_HIT_COUNT_DIVISOR_BASE:   float = 500.0
CRITICAL_HIT_COUNT_DIVISOR_JITTER: float = 100.0
CRITICAL_HIT_DAMAGE_MIN_DIVISOR:   float = 75.0
CRITICAL_HIT_DAMAGE_MAX_DIVISOR:   float = 100.0

# SST2K phaser overheat formula constants.
PHASER_OVERHEAT_POWER_THRESHOLD:  float = 1500.0
PHASER_OVERHEAT_PROBABILITY_RATE: float = 0.00038
PHASER_OVERHEAT_DAMAGE_MIN:       float = 1.0
PHASER_OVERHEAT_DAMAGE_MAX:       float = 2.0

# SST2K torpedo misfire spread and tube-damage formula constants.
TORPEDO_MISFIRE_SPREAD_THRESHOLD:   float = 0.47
TORPEDO_MISFIRE_DAMAGE_PROBABILITY: float = 0.20
TORPEDO_MISFIRE_DAMAGE_MIN:         float = 1.0
TORPEDO_MISFIRE_DAMAGE_MAX:         float = 3.0

# SST2K collision / ramming damage formula constants.
COLLISION_DAMAGE_HARDNESS_SCALE: float = 10.0
COLLISION_DAMAGE_BASE_OFFSET:    float = 1.0
COLLISION_MIN_DEVICES_DAMAGED:   int   = 1
COLLISION_MAX_DEVICES_DAMAGED:   int   = 3
COLLISION_DEFAULT_HARDNESS:      float = 1.0


@dataclass
class CriticalHitDamage:
    """
    Represents a single device hit produced by SST2K critical-hit resolution.
    """
    deviceType:  DeviceType
    extraDamage: float


class Intelligence(metaclass=SingletonV3):
    """
    This is a smart piece of code;  It is essentially the game 'computer';  Keeps me
    from repeating computation code from all over the code;  Also contains Python versions
    of some the original 'C' code's built-in math functions
    """
    ADJACENT_DIRECTIONS: List[Direction] = [
        Direction.North, Direction.NorthEast, Direction.East
    ]

    def __init__(self):
        """
        """
        self.logger:        Logger        = getLogger(__name__)
        self._gameSettings: GameSettings  = GameSettings()
        self._devices:      DeviceManager = DeviceManager()

    def getTorpedoSpeeds(self, playerType: PlayerType) -> TorpedoSpeeds:
        """
        Get the TorpedoSpeeds based on the player type
        Args:
            playerType:  What is the player's professed skill level?

        Returns:  The appropriate torpedo speed object
        """
        if playerType == PlayerType.Novice:
            retSpeed: TorpedoSpeeds = self._gameSettings.noviceTorpedoSpeeds
        elif playerType == PlayerType.Fair:
            retSpeed = self._gameSettings.fairTorpedoSpeeds
        elif playerType == PlayerType.Good:
            retSpeed = self._gameSettings.goodTorpedoSpeeds
        elif playerType == PlayerType.Expert:
            retSpeed = self._gameSettings.expertTorpedoSpeeds
        elif playerType == PlayerType.Emeritus:
            retSpeed = self._gameSettings.emeritusTorpedoSpeeds
        else:
            raise ValueError('Unknown Player Type')

        retSpeed.playerType = playerType

        return retSpeed

    def generateSectorCoordinates(self) -> Coordinates:
        """
        Generate a random set of sector coordinates
        """
        x: int = randint(MIN_SECTOR_X_COORDINATE, MAX_SECTOR_X_COORDINATE)
        y: int = randint(MIN_SECTOR_Y_COORDINATE, MAX_SECTOR_Y_COORDINATE)

        return Coordinates(x=x, y=y)

    def generateQuadrantCoordinates(self) -> Coordinates:
        """
        Generate a random set of quadrant coordinates
        """
        x: int = randint(MIN_QUADRANT_X_COORDINATE, MAX_QUADRANT_X_COORDINATE)
        y: int = randint(MIN_QUADRANT_Y_COORDINATE, MAX_QUADRANT_Y_COORDINATE)

        return Coordinates(x, y)

    def generateInitialGameTime(self) -> float:
        """
        Computes the initial stardate allotment for the mission.

        Note:
            Canonical SST2K sets intime = 7.0 * game.length (7, 14, 28 stardates),
            matching Computer.GALACTIC_TRAVEL_FACTOR = 1.0 (1.0 per quadrant).
        """
        if self.logger.level == DEBUG:
            msg: str = (
                f'Game Length factor: {self._gameSettings.gameLengthFactor} '
                f'GameType: {self._gameSettings.gameType} '
                f'GameTypeValue: {self._gameSettings.gameType.value}'
            )
            self.logger.debug(msg)
        remainingGameTime: float = self._gameSettings.gameLengthFactor * self._gameSettings.gameType.value
        return remainingGameTime

    def generateInitialKlingonCount(self, gameType: GameType, playerType: PlayerType) -> int:
        """
        Generates the initial count of ordinary Klingon battle cruisers using
        canonical SST2K scaling:

            intime  = 7.0 * game.length
            inkling = int(2.0 * intime * ((skill + 1 - 2 * rand()) * skill * 0.1 + 0.15))

        Note:
            - Uses gameSettings.sstBaseTimeFactor (7.0) * gameType.value (1, 2, 4) so enemy
              counts are not inflated by PyTrek's 10x warp-distance factor.
            - Keeps + 0.15 inside the outer parentheses so Novice games always
              spawn at least 2 ordinary Klingons.
            - Returns ordinary Klingons directly; Commanders and the Super
              Commander are tracked separately rather than subtracted from this count.
        """
        skill:            int   = playerType.value
        inTime:           float = self._gameSettings.sstBaseTimeFactor * gameType.value
        ordinaryKlingons: int   = int(
            KLINGON_TIME_MULTIPLIER
            * inTime
            * (((skill + 1 - (KLINGON_RANDOM_FACTOR * self.rand())) * skill * KLINGON_SKILL_SCALE) + KLINGON_BASE_OFFSET)
        )

        if self.logger.level == DEBUG:
            message: str = (
                f'PlayerType: {playerType} '
                f'GameType: {gameType} '
                f'klingonCount: {ordinaryKlingons}'
            )
            self.logger.info(message)

        return ordinaryKlingons

    def generateInitialCommanderCount(self, playerType: PlayerType, generatedKlingons: int) -> int:
        """
        Generates the initial count of Klingon Commanders using canonical SST2K scaling:

            incom = min(MAXCMDR, int(skill + 0.0625 * inkling * rand()))

        Args:
            playerType:        The player's skill level (1..5).
            generatedKlingons: The initial ordinary Klingon count (inkling).

        Returns:
            Klingon Commander count in the range [skill ... gameSettings.maximumCommanders].
        """
        commanderRatio:    float = self._gameSettings.commanderKlingonRatio
        maximumCommanders: int   = self._gameSettings.maximumCommanders
        rawCommanderCount: int   = int(playerType.value + (commanderRatio * generatedKlingons * self.rand()))
        commanderCount:    int   = min(maximumCommanders, rawCommanderCount)

        return commanderCount

    def generateInitialStarDate(self) -> int:
        """
        d.date = indate = 100.0*(int)(31.0*Rand()+20.0);

        Returns:  A start star date
        """

        starDate: int = int(100.0 * (31.0 * random()) * 20.0)
        return starDate

    def generateInitialStarBaseCount(self) -> int:
        """
        Calculate and returns the star base count for the game start
        With the default values guarantees a minimum of 2 and a maximum of 5

        ```
        d.rembase = 3.0*Rand()+2.0;
        ```

        Returns:    A StarBase count
        """
        multiplier: float = self._gameSettings.starBaseMultiplier
        extender:   float = self._gameSettings.starBaseExtender
        # double rb = (3.0 * ourGPRandomGenerator.nextDouble()) + 2.0;
        nextDouble = random()
        self.logger.debug("nextDouble: %s", str(nextDouble))

        retBaseCount: float = (multiplier * nextDouble) + extender

        retBaseCount = round(retBaseCount)
        self.logger.debug("calculated retBaseCount: %s", str(retBaseCount))

        minimumStarBases: int = self._gameSettings.minimumStarBases
        maximumStarBases: int = self._gameSettings.maximumStarBases

        if retBaseCount < minimumStarBases:
            retBaseCount = minimumStarBases
            self.logger.info(f"adjusted retBaseCount: %s", str(retBaseCount))
        elif retBaseCount > maximumStarBases:
            retBaseCount = maximumStarBases
            self.logger.info(f"adjusted retBaseCount: %s", str(retBaseCount))

        return int(retBaseCount)

    def generateAdjacentCoordinates(self, centerCoordinates: Coordinates) -> LRScanCoordinatesList:

        coordinatesList: LRScanCoordinatesList = LRScanCoordinatesList([])

        for direction in Direction:
            self.logger.debug(f'{direction}')
            newCoordinates: Coordinates = centerCoordinates.newCoordinates(direction)
            if newCoordinates.valid() is True:

                lrScanCoordinates: LRScanCoordinates = LRScanCoordinates()
                lrScanCoordinates.coordinates = newCoordinates
                lrScanCoordinates.direction   = direction

                coordinatesList.append(lrScanCoordinates)

        return coordinatesList

    def computeKlingonPower(self) -> float:
        """
        Regular klingon
            kpower[i] = Rand()*150.0 +300.0 +25.0*skill;

        Returns:

        """
        kPower: float = (self.rand() * 150.0) + 300.0 + (25.0 * self._gameSettings.playerType.value)
        return kPower

    # noinspection SpellCheckingInspection
    def computeCommanderPower(self, playerType: PlayerType) -> float:
        """

        Commander
            kpower[klhere] = 950.0+400.0*Rand()+50.0*skill;

        Returns:

        """
        cPower: float = 950.0 + (400.0 * self.rand()) + (50.0 * playerType.value)
        return cPower

    def computeSuperCommanderPower(self, playerType: PlayerType) -> float:
        """

        Super Commander
            kpower[1] = 1175.0 + 400.0*Rand() + 125.0*skill;

        Returns:
        """
        scPower: float = 1175.0 + (400.0 * self.rand()) + (125.0 * playerType.value)
        return scPower

    def computeKlingonFiringInterval(self) -> int:
        """
        Klingons fire at different intervals;  Randomly compute something between the
        MIN_KLINGON_FIRING_INTERVAL and the MAX_KLINGON_FIRING_INTERVAL, scaled
        by the player's skill level (see _computeEnemyFiringSkillScale)

        Returns: A random time interval
        """
        minFiringInterval: int = self._gameSettings.minKlingonFiringInterval
        maxFiringInterval: int = self._gameSettings.maxKlingonFiringInterval

        return randint(minFiringInterval, maxFiringInterval) * self._computeEnemyFiringSkillScale()

    def computeCommanderFiringInterval(self) -> int:
        """
        Commander firing interval;  Randomly computed between the
        MIN_COMMANDER_FIRING_INTERVAL and MAX_COMMANDER_FIRING_INTERVAL,
        scaled by the player's skill level

        Returns: A random time interval
        """
        minFiringInterval: int = self._gameSettings.minCommanderFiringInterval
        maxFiringInterval: int = self._gameSettings.maxCommanderFiringInterval

        return randint(minFiringInterval, maxFiringInterval) * self._computeEnemyFiringSkillScale()

    def computeSuperCommanderFiringInterval(self) -> int:
        """
        Super Commander firing interval;  Randomly computed between the
        MIN_SUPER_COMMANDER_FIRING_INTERVAL and MAX_SUPER_COMMANDER_FIRING_INTERVAL,
        scaled by the player's skill level

        Returns: A random time interval
        """
        minFiringInterval: int = self._gameSettings.minSuperCommanderFiringInterval
        maxFiringInterval: int = self._gameSettings.maxSuperCommanderFiringInterval

        return randint(minFiringInterval, maxFiringInterval) * self._computeEnemyFiringSkillScale()

    def computeSuperCommanderMoveInterval(self) -> int:
        minMoveInterval: int = self._gameSettings.minSuperCommanderMoveInterval
        maxMoveInterval: int = self._gameSettings.maxSuperCommanderMoveInterval

        return randint(minMoveInterval, maxMoveInterval)

    def computeCommanderMoveInterval(self) -> int:
        minMoveInterval: int = self._gameSettings.minCommanderMoveInterval
        maxMoveInterval: int = self._gameSettings.maxCommanderMoveInterval

        return randint(minMoveInterval, maxMoveInterval)

    def computeKlingonMoveInterval(self) -> int:
        minMoveInterval: int = self._gameSettings.minKlingonMoveInterval
        maxMoveInterval: int = self._gameSettings.maxKlingonMoveInterval

        return randint(minMoveInterval, maxMoveInterval)

    def canKlingonMoveInQuadrant(self, playerType: PlayerType, commanderPresent: bool) -> bool:
        """
        Determines whether an ordinary Klingon vessel is permitted to reposition
        within the current quadrant under canonical SST2K tactical rules:
          * Novice, Fair, Good: Ordinary Klingons never move (only Commanders move).
          * Expert:             Ordinary Klingons move only when a Commander is present.
          * Emeritus:           All enemy vessels move.

        Args:
            playerType:       The player's skill level.
            commanderPresent: True if a Commander or SuperCommander is in the quadrant.

        Returns: True if an ordinary Klingon is eligible to move, else False.
        """
        canMove: bool = False

        if playerType == PlayerType.Emeritus:
            canMove = True
        elif playerType == PlayerType.Expert and commanderPresent is True:
            canMove = True

        return canMove

    def generateInitialPlanetCount(self) -> int:
        # noinspection SpellCheckingInspection
        """
        Will sometimes generate 1 more than maximumPlanets;  Hence my patch
        ```C
            nplan = (PLNETMAX/2) + (PLNETMAX/2+1)*Rand();
        ```
        Returns:  The planets to position in the Galaxy
        """
        maxPlanets:  int = self._gameSettings.maximumPlanets

        rb: float = (maxPlanets/2) + (maxPlanets/2 + 1) * self.randomFloat()

        planetCount: int = round(rb)
        if planetCount >= maxPlanets:
            planetCount = maxPlanets
        return planetCount

    def computeRandomPlanetType(self) -> PlanetType:

        return choice(list(PlanetType))

    def computeBaseAttackInterval(self, remainingGameTime: float) -> float:
        interval: float = self.exponentialRandom(0.3 * remainingGameTime)
        return interval

    def computeBaseDestroyedInterval(self) -> float:
        interval: float = 1.0 + 3.0 * self.rand()
        return interval

    # noinspection SpellCheckingInspection
    def computeTractorBeamFactors(self, energy: float) -> TractorBeamComputation:
        """
            game.warpfac = 6.0+2.0*tk.rand();
            game.wfacsq = game.warpfac * game.warpfac;
            ui.prout ("Warp factor set to %d", (int)game.warpfac);
            power = 0.75*game.energy;
            game.dist = power/(game.warpfac*game.warpfac*game.warpfac*((game.shldup ? 1 : 0) +1));
            distreq = 1.4142+tk.rand();
            if (distreq < game.dist)
                game.dist = distreq;
            game.optime = (game.wfacsq <= 0.0d) ? 0.0d : 10.0*game.dist/game.wfacsq;

        Args:
            energy:

        Returns:  The namedtuple TractorBeamComputation
        """
        warpFactor: float = 6.0 + 2.0 * self.rand()
        wSquared:   float = warpFactor * warpFactor
        power:      float = 0.75 * energy
        if self._devices.getDevice(DeviceType.Shields).deviceStatus == DeviceStatus.Up:
            shieldFactor: float = 1.0
        else:
            shieldFactor = 0

        distance:         float = power / wSquared * warpFactor * (shieldFactor + 1)
        requiredDistance: float = 1.4142 * self.rand()
        if requiredDistance < distance:
            distance = requiredDistance

        tractorBeamComputation: TractorBeamComputation = TractorBeamComputation(warpFactor=warpFactor, distance=distance, wSquared=wSquared)

        return tractorBeamComputation

    # noinspection SpellCheckingInspection
    def areWarpEngineAreDamaged(self, warpFactor: float, distance: float) -> bool:
        """
        double prob = dist*(6.0-warpfac)*(6.0-warpfac)/66.666666666;

        Args:
            warpFactor:
            distance:

        Returns: `True` if this trip with this warp factor caused warp engine damage, else `False`
        """
        assert warpFactor > MINIMUM_SAFE_WARP_FACTOR, 'Should only be called when warp Factor is greater an 6'

        damagedEngine:   bool  = False
        probability:     float = distance * (MINIMUM_SAFE_WARP_FACTOR - warpFactor) * (MINIMUM_SAFE_WARP_FACTOR - warpFactor) / 66.666666666

        if probability > self.rand():
            damagedEngine = True

        return damagedEngine

    def rand(self) -> float:
        """

        double Rand(void) {
            return rand()/(1.0 + (double)RAND_MAX);
        }

        Returns: Random float in range 0.0 - 0.99999

        """
        ans: float = random()

        return ans

    def randomFloat(self) -> float:
        """

        Returns:  0.0 .. 0.9999

        """
        weeNumber: float = random()
        return weeNumber

    def square(self, num: float):
        """
        Emulates sst square()

            double square(double i) { return i*i; }

        Args:
            num:  The number to square

        Returns:  The input number squared
        """
        return num * num

    def exponentialRandom(self, average: float) -> float:
        # noinspection SpellCheckingInspection
        """

        1e-7 -- 1 × 10 (minus 5) or 0.0000001
        double expran(double avrage) {
            return -avrage * log(1e-7 + Rand());
        }

        Returns:
        """
        return -average * log(1e-7 + self.rand())

    def selectRandomDeviceToDamage(self) -> DeviceType:
        """
        Selects a ship device using SST2K's 1000-point weighted probability table.

        Returns:
            Weighted random DeviceType
        """
        roll:      int = randint(0, DEVICE_DAMAGE_WEIGHT_TOTAL - 1)
        weightSum: int = 0
        for deviceType, weight in DEVICE_DAMAGE_WEIGHTS:
            weightSum += weight
            if roll < weightSum:
                return deviceType

        return DEVICE_DAMAGE_WEIGHTS[-1][0]

    def computeCriticalHitDamage(self, hitValue: float, playerType: PlayerType) -> List[CriticalHitDamage]:
        """
        Resolves SST2K critical-hit device damage (fry) for a hit that penetrated shields.

        Args:
            hitValue:   Degraded enemy hit strength that got past shields
            playerType: Current player skill level (Novice=1 ... Emeritus=5)

        Returns:
            List of CriticalHitDamage entries (empty if hitValue did not trigger a critical hit)
        """
        damagedDevices: List[CriticalHitDamage] = []
        if hitValue <= 0.0:
            return damagedDevices

        scaleRange:     float = CRITICAL_HIT_THRESHOLD_MAX_SCALE - CRITICAL_HIT_THRESHOLD_MIN_SCALE
        thresholdScale: float = CRITICAL_HIT_THRESHOLD_MIN_SCALE + (self.rand() * scaleRange)
        threshold:      float = (CRITICAL_HIT_THRESHOLD_BASE - (CRITICAL_HIT_SKILL_STEP * playerType.value)) * thresholdScale
        if hitValue < threshold:
            return damagedDevices

        countDivisor:  float = CRITICAL_HIT_COUNT_DIVISOR_BASE + (self.rand() * CRITICAL_HIT_COUNT_DIVISOR_JITTER)
        remainingCrit: int   = int(1.0 + (hitValue / countDivisor))
        damageFactor:  float = self._gameSettings.damageAdjuster * playerType.value
        divisorRange:  float = CRITICAL_HIT_DAMAGE_MAX_DIVISOR - CRITICAL_HIT_DAMAGE_MIN_DIVISOR

        while remainingCrit > 0:
            deviceType:  DeviceType = self.selectRandomDeviceToDamage()
            divisor:     float      = CRITICAL_HIT_DAMAGE_MIN_DIVISOR + (self.rand() * divisorRange)
            extraDamage: float      = (hitValue * damageFactor) / (remainingCrit * divisor)
            damagedDevices.append(CriticalHitDamage(deviceType=deviceType, extraDamage=extraDamage))
            remainingCrit -= 1

        return damagedDevices

    def computePhaserOverheatDamage(self, phaserPower: float, playerType: PlayerType) -> float:
        """
        Computes SST2K Phaser overheat damage when firing above PHASER_OVERHEAT_POWER_THRESHOLD.

        Args:
            phaserPower: Energy expended on the Phaser volley
            playerType:  Current player skill level (Novice=1 ... Emeritus=5)

        Returns:
            Extra damage to add to Phasers (0.0 if phasers did not overheat)
        """
        if phaserPower <= PHASER_OVERHEAT_POWER_THRESHOLD:
            return 0.0

        overheatProbability: float = (phaserPower - PHASER_OVERHEAT_POWER_THRESHOLD) * PHASER_OVERHEAT_PROBABILITY_RATE
        if self.rand() >= overheatProbability:
            return 0.0

        damageFactor: float = self._gameSettings.damageAdjuster * playerType.value
        damageRange:  float = PHASER_OVERHEAT_DAMAGE_MAX - PHASER_OVERHEAT_DAMAGE_MIN
        damageScale:  float = PHASER_OVERHEAT_DAMAGE_MIN + (self.rand() * damageRange)
        extraDamage:  float = damageFactor * damageScale * (1.0 + overheatProbability)

        return extraDamage

    def didTorpedoMisfire(self) -> bool:
        """
        Determines whether a photon torpedo misfires using the canonical SST2K
        check (exact probability: 0.0036, ~1 in 278 shots):
            r = (Rand() + Rand()) * 0.5 - 0.5
            misfire if fabs(r) >= 0.47

        Returns:
            True if the torpedo misfired, else False
        """
        spread: float = ((self.rand() + self.rand()) * 0.5) - 0.5
        return fabs(spread) >= TORPEDO_MISFIRE_SPREAD_THRESHOLD

    def computeTorpedoMisfireDamage(self, playerType: PlayerType) -> float:
        """
        Computes SST2K photon-tube damage on a torpedo misfire (20% chance).

        Args:
            playerType: Current player skill level (Novice=1 ... Emeritus=5)

        Returns:
            Extra damage to add to PhotonTubes (0.0 if tubes were not damaged)
        """
        if self.rand() >= TORPEDO_MISFIRE_DAMAGE_PROBABILITY:
            return 0.0

        damageFactor: float = self._gameSettings.damageAdjuster * playerType.value
        damageRange:  float = TORPEDO_MISFIRE_DAMAGE_MAX - TORPEDO_MISFIRE_DAMAGE_MIN
        extraDamage:  float = damageFactor * (TORPEDO_MISFIRE_DAMAGE_MIN + (self.rand() * damageRange))

        return extraDamage

    def computeCollisionDamage(
        self,
        opTime:     float,
        playerType: PlayerType,
        hardness:   float = COLLISION_DEFAULT_HARDNESS
    ) -> List[CriticalHitDamage]:
        """
        Computes SST2K collision / ramming device damage for 1 to 3 randomly selected devices.

        Args:
            opTime:     Elapsed operation time for the move
            playerType: Current player skill level (Novice=1 ... Emeritus=5)
            hardness:   Obstacle hardness factor

        Returns:
            List of CriticalHitDamage entries to apply to ship devices
        """
        damagedDevices: List[CriticalHitDamage] = []
        damageCount:    int   = randint(COLLISION_MIN_DEVICES_DAMAGED, COLLISION_MAX_DEVICES_DAMAGED)
        damageFactor:   float = self._gameSettings.damageAdjuster * playerType.value

        for _ in range(damageCount):
            deviceType:  DeviceType = self.selectRandomDeviceToDamage()
            extraDamage: float      = opTime + ((COLLISION_DAMAGE_HARDNESS_SCALE * hardness * self.rand()) + COLLISION_DAMAGE_BASE_OFFSET) * damageFactor
            damagedDevices.append(CriticalHitDamage(deviceType=deviceType, extraDamage=extraDamage))

        return damagedDevices

    def _computeEnemyFiringSkillScale(self) -> int:
        """
        Computes the multiplier applied to every enemy firing interval,
        relative to the player's skill level.

        Because PlayerType assigns smaller integers to easier levels
        (Novice=1 ... Emeritus=5) while firing intervals are delays, the scale
        must be inverted via SKILL_SCALE_INVERSION_BASE - playerType.value so
        easier levels wait longer between shots and Emeritus fires unscaled (x1).

        Each enemy in a quadrant fires on its own short
        timer; without scaling, a full quadrant of six enemies produces a
        near-continuous barrage.  Mirrors the skill-gating approach used for
        enemy movement (issue #147):

          * Novice(1)   => x5  (slowest enemy fire)
          * Fair(2)     => x4
          * Good(3)     => x3
          * Expert(4)   => x2
          * Emeritus(5) => x1  (fastest enemy fire)

        Returns: An integer multiplier >= 1
        """
        playerType: PlayerType = self._gameSettings.playerType
        return SKILL_SCALE_INVERSION_BASE - playerType.value
