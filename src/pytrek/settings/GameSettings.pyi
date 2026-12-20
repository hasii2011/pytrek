
from codeallybasic.DynamicConfiguration import DynamicConfiguration
from codeallybasic.DynamicConfiguration import Sections
from codeallybasic.SingletonV3 import SingletonV3

from pytrek.engine.EnemyMovementMode import EnemyMovementMode
from pytrek.engine.GameType import GameType
from pytrek.engine.PlayerType import PlayerType
from pytrek.gui.Common import PyTrekColor
from pytrek.model.Coordinates import Coordinates
from pytrek.settings.Defaults import DEFAULT_COMMANDER_KLINGON_RATIO as DEFAULT_COMMANDER_KLINGON_RATIO
from pytrek.settings.Defaults import DEFAULT_COMMANDER_RESOURCE_MULTIPLIER as DEFAULT_COMMANDER_RESOURCE_MULTIPLIER
from pytrek.settings.Defaults import DEFAULT_DIM_RGB_VALUE as DEFAULT_DIM_RGB_VALUE
from pytrek.settings.Defaults import DEFAULT_GAME_LENGTH_FACTOR as DEFAULT_GAME_LENGTH_FACTOR
from pytrek.settings.Defaults import DEFAULT_LONE_COMMANDER_PROBABILITY as DEFAULT_LONE_COMMANDER_PROBABILITY
from pytrek.settings.Defaults import DEFAULT_MAXIMUM_COMMANDERS as DEFAULT_MAXIMUM_COMMANDERS
from pytrek.settings.Defaults import DEFAULT_SST_BASE_TIME_FACTOR as DEFAULT_SST_BASE_TIME_FACTOR
from pytrek.settings.Defaults import DEFAULT_SUPER_NOVA_INTERVAL_MULTIPLIER as DEFAULT_SUPER_NOVA_INTERVAL_MULTIPLIER
from pytrek.settings.Defaults import DEFAULT_TRANSPORTER_BASE_PROBABILITY as DEFAULT_TRANSPORTER_BASE_PROBABILITY
from pytrek.settings.Defaults import DEFAULT_TRANSPORTER_DECAY_PER_QUADRANT as DEFAULT_TRANSPORTER_DECAY_PER_QUADRANT
from pytrek.settings.SoundVolume import SoundVolume
from pytrek.settings.TorpedoSpeeds import TorpedoSpeeds

GAME_SETTINGS_SECTIONS: Sections


class GameSettings(DynamicConfiguration, metaclass=SingletonV3):
    maximumStars:                             int
    minimumStarBases:                         int
    maximumStarBases:                         int
    maximumPlanets:                           int
    maximumCommanders:                        int
    defaultFullShields:                       int
    initialEnergyLevel:                       int
    initialShieldEnergy:                      int
    initialTorpedoCount:                      int
    minimumImpulseEnergy:                     int
    defaultWarpFactor:                        int
    phaserFactor:                             float
    lowEnergyThresholdRatio:                  float
    lowTimeThresholdRatio:                    float
    playerType:                               PlayerType
    gameType:                                 GameType
    soundVolume:                              SoundVolume
    enemyMovementMode:                        EnemyMovementMode
    gameLengthFactor:                         float
    sstBaseTimeFactor:                        float
    commanderKlingonRatio:                    float
    commanderResourceMultiplier:              int
    loneCommanderProbability:                 float
    starBaseExtender:                         float
    starBaseMultiplier:                       float
    minKlingonFiringInterval:                 int
    maxKlingonFiringInterval:                 int
    minCommanderFiringInterval:               int
    maxCommanderFiringInterval:               int
    minSuperCommanderFiringInterval:          int
    maxSuperCommanderFiringInterval:          int
    minKlingonMoveInterval:                   int
    maxKlingonMoveInterval:                   int
    minCommanderMoveInterval:                 int
    maxCommanderMoveInterval:                 int
    minSuperCommanderMoveInterval:            int
    maxSuperCommanderMoveInterval:            int
    basicMissDisplayInterval:                 int
    photonTorpedoMisfireRate:                 float
    phaserBurstToTerminate:                   float
    damageAdjuster:                           float
    superNovaIntervalMultiplier:                float
    transporterBaseProbability:                 float
    transporterDecayPerQuadrant:                float
    noviceTorpedoSpeeds:                      TorpedoSpeeds
    fairTorpedoSpeeds:                        TorpedoSpeeds
    goodTorpedoSpeeds:                        TorpedoSpeeds
    expertTorpedoSpeeds:                      TorpedoSpeeds
    emeritusTorpedoSpeeds:                    TorpedoSpeeds
    viewDimRGBA:                              PyTrekColor
    manualPlaceShipInQuadrant:                bool
    manualSectorCoordinates:                  Coordinates
    addKlingons:                              bool
    klingonCount:                             int
    addCommanders:                            bool
    commanderCount:                           int
    addSuperCommanders:                       bool
    superCommanderCount:                      int
    printKlingonPlacement:                    bool
    addPlanet:                                bool
    addStarBase:                              bool
    noKlingons:                               bool
    noCommanders:                             bool
    noSuperCommanders:                        bool
    consoleShowInternals:                     bool
    scheduleSuperNova:                        bool
    scheduleTractorBeam:                      bool
    scheduleCommanderAttacksBase:             bool
    collectKlingonQuadrantCoordinates:        bool
    collectCommanderQuadrantCoordinates:      bool
    collectSuperCommanderQuadrantCoordinates: bool
    announceQuadrantCreation:                 bool
    debugBaseEnemyTorpedo:                    bool
    debugBaseEnemyTorpedoInterval:            int
    debugSmoothMotion:                        bool
    debugSmoothMotionInterval:                int
    drawSectionBoundaries:                    bool
    debugEvents:                              bool
    testWinningGame:                          bool
    testLosingGame:                           bool

    def __init__(self): ...
