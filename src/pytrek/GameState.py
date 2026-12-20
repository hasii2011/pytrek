
from typing import cast

from logging import Logger
from logging import getLogger

from pathlib import Path

from json import dumps as jsonDumps
from json import loads as jsonLoads

from codeallybasic.ConfigurationLocator import ConfigurationLocator
from codeallybasic.SingletonV3 import SingletonV3

from pytrek.Constants import APPLICATION_NAME
from pytrek.Constants import DEPLETED_ENEMIES_REMAINING_TIME
from pytrek.Constants import FREEZE_FILE_SUFFIX
from pytrek.engine.Intelligence import Intelligence
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import CoordinatesState
from pytrek.model.FrozenStates import MissionState

from pytrek.engine.PlayerType import PlayerType
from pytrek.engine.GameType import GameType
from pytrek.engine.ShipCondition import ShipCondition

from pytrek.settings.GameSettings import GameSettings

GAME_STATE_FILE_NAME: str = f'GameState{FREEZE_FILE_SUFFIX}'

SINGLE_SUPER_COMMANDER_COUNT: int = 1


class GameState(metaclass=SingletonV3):
    """
    Keeps track of the runtime game state, including ship reserves, active
    enemy counts, and the Federation resource pool (SST2K remres).

    Federation Resources & Remaining Game Time (SST2K Model):
        - remainingResources represents the United Federation of Planets' total
          defensive endurance against the Klingon invasion fleet across the galaxy
          (distinct from the Enterprise's own ship energy, shields, and torpedoes).
        - Every living enemy drains Federation resources on every elapsed stardate:
            * Each ordinary Klingon and Super Commander drains 1 unit/stardate.
            * Each Klingon Commander drains 5 units/stardate
              (1 ship + gameSettings.commanderResourceMultiplier = 4).
            * Total fleet drain rate:
              drainRate = (remainingKlingons + remainingCommanders + remainingSuperCommanders)
                          + (4 * remainingCommanders)
        - Remaining game time ('Time Left') reflects how long the Federation can
          survive at the current fleet drain rate:
              remainingGameTime = remainingResources / drainRate
        - Example (Short / Good game: 70 initial stardates, 14 Klingons, 3 Commanders, 1 SC):
            1. Start: drainRate = 30/stardate -> remainingResources = 30 * 70 = 2,100.
            2. Warp for 10 stardates (consumeGameTime): drains 300 resources, leaving
               1,800 resources (1,800 / 30 = 60.0 stardates left).
            3. Destroy 1 Commander and 2 Klingons (recomputeRemainingGameTime):
               remainingResources is still 1,800, while drainRate drops to 23/stardate,
               increasing remainingGameTime from 60.0 up to 1,800 / 23 = 78.26 stardates.
    """
    def __init__(self):

        self.logger:  Logger       = getLogger(__name__)
        gameSettings: GameSettings = GameSettings()
        intelligence: Intelligence = Intelligence()
        playerType:   PlayerType   = gameSettings.playerType
        gameType:     GameType     = gameSettings.gameType

        self._gameSettings: GameSettings = gameSettings
        self._playerType:   PlayerType   = playerType
        self._gameType:     GameType   = gameType
        self._energy:       float      = gameSettings.initialEnergyLevel
        self._shieldEnergy: float      = gameSettings.initialShieldEnergy
        self._torpedoCount: int        = gameSettings.initialTorpedoCount
        self._warpFactor:   int        = gameSettings.defaultWarpFactor
        self._starDate:     float      = intelligence.generateInitialStarDate()
        self._opTime:       float      = 0.0

        self._initialGameTime:     float = intelligence.generateInitialGameTime()
        self._remainingGameTime:   float = self._initialGameTime
        self._remainingKlingons:   int   = intelligence.generateInitialKlingonCount(gameType=gameType, playerType=playerType)
        self._remainingCommanders: int   = intelligence.generateInitialCommanderCount(playerType=playerType, generatedKlingons=self._remainingKlingons)

        self._starBaseCount: int = intelligence.generateInitialStarBaseCount()
        self._planetCount:   int = intelligence.generateInitialPlanetCount()

        # Novice and Fair players do not get a Super Commander.
        # In canonical SST2K, ordinary Klingons (inkling), Commanders (incom),
        # and the Super Commander (inscom) are separate counts rather than
        # subtracted from inkling.
        if playerType != PlayerType.Novice and playerType != PlayerType.Fair:
            self._remainingSuperCommanders: int = SINGLE_SUPER_COMMANDER_COUNT
        else:
            self._remainingSuperCommanders = 0

        # Canonical SST2K Federation resource pool:
        #   initial_klingons = inkling + incom + inscom
        #   remres = (initial_klingons + 4 * incom) * intime
        self._remainingResources: float = self.computeEnemyResourceDrain() * self._remainingGameTime

        self._shipCondition:             ShipCondition = ShipCondition.Green
        self._baseAttackUnderway:        bool          = False
        self._helpCalls:                 int           = 0
        self._lostInTransporter:         bool          = False

        self._currentQuadrantCoordinates: Coordinates    = cast(Coordinates, None)      # noqa
        self._currentSectorCoordinates:   Coordinates    = cast(Coordinates, None)      # noqa


        self._enterprise: Enterprise = Enterprise()

        self._configurationLocator: ConfigurationLocator = ConfigurationLocator()

        self.logger.info(f'Game State singleton initialized')

    @property
    def warpFactor(self) -> int:
        return self._warpFactor

    @warpFactor.setter
    def warpFactor(self, newValue: int):
        self._warpFactor = newValue

    @property
    def enterprise(self) -> Enterprise:
        return self._enterprise

    @property
    def energy(self) -> float:
        return self._energy

    @energy.setter
    def energy(self, theNewValue: float):
        self._energy = theNewValue

    @property
    def shieldEnergy(self) -> float:
        return self._shieldEnergy

    @shieldEnergy.setter
    def shieldEnergy(self, theNewValue: float):
        self._shieldEnergy = theNewValue

    @property
    def opTime(self) -> float:
        """
        Returns:    The time it took for the last operation to complete
        """
        return self._opTime

    @opTime.setter
    def opTime(self, theNewValue: float):
        self._opTime = theNewValue

    @property
    def starDate(self) -> float:
        return self._starDate

    @starDate.setter
    def starDate(self, theNewValue: float):
        self._starDate = theNewValue

    @property
    def initialGameTime(self) -> float:
        return self._initialGameTime

    @property
    def remainingGameTime(self) -> float:
        return self._remainingGameTime

    @remainingGameTime.setter
    def remainingGameTime(self, theNewValue: float):
        self._remainingGameTime = theNewValue
        self.syncRemainingResources()

    @property
    def remainingResources(self) -> float:
        return self._remainingResources

    @remainingResources.setter
    def remainingResources(self, theNewValue: float):
        self._remainingResources = theNewValue

    @property
    def remainingKlingons(self) -> int:
        return self._remainingKlingons

    @remainingKlingons.setter
    def remainingKlingons(self, theNewValue: int):
        self._remainingKlingons = theNewValue

    @property
    def remainingCommanders(self) -> int:
        return self._remainingCommanders

    @remainingCommanders.setter
    def remainingCommanders(self, theNewValue: int):
        self._remainingCommanders = theNewValue

    @property
    def remainingSuperCommanders(self) -> int:
        return self._remainingSuperCommanders

    @remainingSuperCommanders.setter
    def remainingSuperCommanders(self, theNewValue: int):
        self._remainingSuperCommanders = theNewValue

    @property
    def torpedoCount(self) -> int:
        return self._torpedoCount

    @torpedoCount.setter
    def torpedoCount(self, theNewValue: int):
        self._torpedoCount = theNewValue

    @property
    def shipCondition(self) -> ShipCondition:
        return self._shipCondition

    @shipCondition.setter
    def shipCondition(self, theNewValue: ShipCondition):
        self._shipCondition = theNewValue

    @property
    def baseAttackUnderway(self) -> bool:
        return self._baseAttackUnderway

    @baseAttackUnderway.setter
    def baseAttackUnderway(self, newValue: bool):
        self._baseAttackUnderway = newValue

    @property
    def playerType(self) -> PlayerType:
        return self._playerType

    @playerType.setter
    def playerType(self, theNewValue: PlayerType):
        self._playerType = theNewValue

    @property
    def gameType(self) -> GameType:
        return self._gameType

    @gameType.setter
    def gameType(self, theNewValue: GameType):
        self._gameType = theNewValue

    @property
    def currentQuadrantCoordinates(self) -> Coordinates:
        return self._currentQuadrantCoordinates

    @currentQuadrantCoordinates.setter
    def currentQuadrantCoordinates(self, theNewValue: Coordinates):
        self._currentQuadrantCoordinates = theNewValue

    @property
    def currentSectorCoordinates(self) -> Coordinates:
        return self._currentSectorCoordinates

    @currentSectorCoordinates.setter
    def currentSectorCoordinates(self, theNewValue: Coordinates):
        self._currentSectorCoordinates = theNewValue

    @property
    def starBaseCount(self) -> int:
        return self._starBaseCount

    @starBaseCount.setter
    def starBaseCount(self, newValue: int):
        self._starBaseCount = newValue

    @property
    def planetCount(self) -> int:
        return self._planetCount

    @planetCount.setter
    def planetCount(self, newValue: int):
        self._planetCount = newValue

    @property
    def helpCalls(self) -> int:
        return self._helpCalls

    @helpCalls.setter
    def helpCalls(self, newValue: int):
        self._helpCalls = newValue

    @property
    def lostInTransporter(self) -> bool:
        return self._lostInTransporter

    @lostInTransporter.setter
    def lostInTransporter(self, newValue: bool):
        self._lostInTransporter = newValue

    @property
    def gameStateFileName(self) -> Path:
        """

        Returns:  The fully qualified file name for the game state save file
        """
        configPath: Path = self._configurationLocator.applicationPath(applicationName=APPLICATION_NAME)

        fqFileName: Path = configPath / GAME_STATE_FILE_NAME

        return fqFileName

    def computeEnemyResourceDrain(self) -> float:
        """
        Computes the canonical SST2K Federation resource drain rate:
            (remkl + 4 * remcom)
        where remkl is the total remaining Klingon-empire ships
        (ordinary Klingons + Commanders + Super Commanders).

        Returns:
            Current resource drain per stardate.
        """
        totalKlingonShips: int   = self._remainingKlingons + self._remainingCommanders + self._remainingSuperCommanders
        cmdrMultiplier:    int   = self._gameSettings.commanderResourceMultiplier
        extraCmdrWeight:   int   = cmdrMultiplier * self._remainingCommanders
        drainRate:         float = float(totalKlingonShips + extraCmdrWeight)
        if drainRate < 0.0:
            drainRate = 0.0
        return drainRate

    def syncRemainingResources(self):
        """
        Synchronizes the Federation resource pool with the current enemy counts
        and remaining game time.
        """
        self._remainingResources = self.computeEnemyResourceDrain() * self._remainingGameTime

    def consumeGameTime(self, elapsedTime: float):
        """
        Advances Federation resource depletion by elapsedTime stardates at the
        current enemy drain rate:
            remres -= (remkl + 4 * remcom) * elapsedTime
            remtime = remres / (remkl + 4 * remcom)
        """
        self._remainingGameTime = self._remainingGameTime - elapsedTime
        self._remainingResources = self.computeEnemyResourceDrain() * self._remainingGameTime

    def recomputeRemainingGameTime(self):
        """
        Recomputes remainingGameTime from the Federation resource pool (remres)
        after one or more enemies are destroyed, increasing remaining time as
        the invasion force weakens:
            remtime = remres / (remkl + 4 * remcom)
        """
        drainRate: float = self.computeEnemyResourceDrain()
        if drainRate > 0.0:
            self._remainingGameTime = self._remainingResources / drainRate
        else:
            if self._remainingGameTime < DEPLETED_ENEMIES_REMAINING_TIME:
                self._remainingGameTime = DEPLETED_ENEMIES_REMAINING_TIME

    def getSaveFileName(self, saveName: str = '') -> Path:
        """
        Resolves the save file path in $HOME/.config/pytrek.

        Args:
            saveName: Optional save slot name (defaults to GAME_STATE_FILE_NAME when empty)

        Returns:
            Fully qualified Path to the freeze file (using FREEZE_FILE_SUFFIX)
        """
        if saveName == '':
            return self.gameStateFileName

        cleanName: str = saveName.removesuffix(FREEZE_FILE_SUFFIX)
        configPath: Path = self._configurationLocator.applicationPath(applicationName=APPLICATION_NAME)
        return configPath / f'{cleanName}{FREEZE_FILE_SUFFIX}'

    def saveState(self, saveName: str = ''):
        """

        """

        fqFileName: Path = self.getSaveFileName(saveName=saveName)

        gameStateJson: str = jsonDumps(self.freezeState(), indent=4)

        with fqFileName.open(mode='w') as fd:
            fd.write(gameStateJson)

    def restoreState(self, saveName: str = ''):
        """

        """

        fqFileName: Path = self.getSaveFileName(saveName=saveName)
        with fqFileName.open(mode='r') as fd:
            gameStateStr: str = fd.read()

            gStateDict: MissionState = cast(MissionState, jsonLoads(gameStateStr))

            self.thawState(gStateDict=gStateDict)

    def freezeState(self) -> MissionState:
        return {
            'energy':                     self.energy,
            'shieldEnergy':               self.shieldEnergy,
            'opTime':                     self.opTime,
            'starDate':                   self.starDate,
            'initialGameTime':            self.initialGameTime,
            'remainingGameTime':          self.remainingGameTime,
            'remainingResources':         self.remainingResources,
            'remainingKlingons':          self.remainingKlingons,
            'remainingCommanders':        self.remainingCommanders,
            'remainingSuperCommanders':   self.remainingSuperCommanders,
            'torpedoCount':               self.torpedoCount,
            'warpFactor':                 self.warpFactor,
            'baseAttackUnderway':         self.baseAttackUnderway,
            'shipCondition':              self.shipCondition.name,
            'playerType':                 self.playerType.name,
            'gameType':                   self.gameType.name,
            'currentQuadrantCoordinates': self.currentQuadrantCoordinates.toJson(),
            'currentSectorCoordinates':   self.currentSectorCoordinates.toJson(),
            'starBaseCount':              self.starBaseCount,
            'planetCount':                self.planetCount,
            'helpCalls':                  self.helpCalls,
        }

    def thawState(self, gStateDict: MissionState):
        self.energy                     = float(gStateDict['energy'])
        self.shieldEnergy               = float(gStateDict['shieldEnergy'])
        self.opTime                     = float(gStateDict['opTime'])
        self.starDate                   = float(gStateDict['starDate'])
        self._initialGameTime           = float(gStateDict['initialGameTime'])
        self._remainingGameTime         = float(gStateDict['remainingGameTime'])
        self.remainingResources         = float(gStateDict['remainingResources'])
        self.remainingKlingons          = int(gStateDict['remainingKlingons'])
        self.remainingCommanders        = int(gStateDict['remainingCommanders'])
        self.remainingSuperCommanders   = int(gStateDict['remainingSuperCommanders'])
        self.torpedoCount               = int(gStateDict['torpedoCount'])
        self.warpFactor                 = int(gStateDict['warpFactor'])
        self.baseAttackUnderway         = bool(gStateDict['baseAttackUnderway'])

        self.shipCondition              = ShipCondition(gStateDict['shipCondition'])
        self.playerType                 = PlayerType.toEnum(gStateDict['playerType'])
        self.gameType                   = GameType.toEnum(gStateDict['gameType'])

        self.currentQuadrantCoordinates = self._dictToCoordinates(gStateDict['currentQuadrantCoordinates'])
        self.currentSectorCoordinates   = self._dictToCoordinates(gStateDict['currentSectorCoordinates'])

        self.starBaseCount              = int(gStateDict['starBaseCount'])
        self.planetCount                = int(gStateDict['planetCount'])
        self.helpCalls                  = int(gStateDict['helpCalls'])
        self._lostInTransporter         = False

    def _dictToCoordinates(self, coordinateDict: CoordinatesState) -> Coordinates:
        coordinates: Coordinates = Coordinates(x=int(coordinateDict['x']),
                                               y=int(coordinateDict['y'])
                                               )

        return coordinates

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} at {hex(id(self))}>'
