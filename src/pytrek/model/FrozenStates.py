
from typing import Dict
from typing import List
from typing import NewType
from typing import TypedDict


class CoordinatesState(TypedDict):
    """
    Frozen form of a pytrek.model.Coordinates
    """
    x: int
    y: int


class EnemyState(TypedDict):
    """
    Frozen form of a Klingon, Commander, or SuperCommander
    """
    coordinates:    CoordinatesState
    power:          float
    moveInterval:   int
    firingInterval: int


class PlanetState(TypedDict):
    """
    Frozen form of a Planet;  planetType is the PlanetType enumeration name
    """
    planetType:  str
    coordinates: CoordinatesState


class QuadrantState(TypedDict):
    """
    Frozen form of a Quadrant
    """
    coordinates:         CoordinatesState
    scanned:             bool
    hasSuperNova:        bool
    hasStarBase:         bool
    starBaseCoordinates: CoordinatesState | None
    hasPlanet:           bool
    planet:              PlanetState | None
    klingons:            List[EnemyState]
    commanders:          List[EnemyState]
    superCommanders:     List[EnemyState]


class GalaxyState(TypedDict):
    """
    Frozen form of the Galaxy
    """
    currentQuadrantCoordinates: CoordinatesState
    quadrants:                  List[List[QuadrantState]]


class DeviceState(TypedDict):
    """
    Frozen form of a single Device;  deviceStatus is the DeviceStatus enumeration name
    """
    deviceStatus: str
    damage:       float


DeviceManagerState = NewType('DeviceManagerState', Dict[str, DeviceState])
"""
Frozen form of the DeviceManager;  keyed by the DeviceType enumeration name
"""


class FutureEventState(TypedDict):
    """
    Frozen form of a single FutureEvent.  The event callback is not frozen;
    the EventEngine re-attaches it when it thaws
    """
    starDate:            float
    schedulable:         bool
    quadrantCoordinates: CoordinatesState | None


EventEngineState = NewType('EventEngineState', Dict[str, FutureEventState])
"""
Frozen form of the EventEngine;  keyed by the FutureEventType enumeration name
"""


class GameEngineState(TypedDict):
    """
    Frozen form of the GameEngine real time clock
    """
    gameClock:        float
    accumulatedDelta: float


class MissionState(TypedDict):
    """
    Frozen form of the GameState;  shipCondition, playerType, and gameType are
    enumeration names
    """
    energy:                     float
    shieldEnergy:               float
    opTime:                     float
    starDate:                   float
    initialGameTime:            float
    remainingGameTime:          float
    remainingResources:         float
    remainingKlingons:          int
    remainingCommanders:        int
    remainingSuperCommanders:   int
    torpedoCount:               int
    warpFactor:                 int
    baseAttackUnderway:         bool
    shipCondition:              str
    playerType:                 str
    gameType:                   str
    currentQuadrantCoordinates: CoordinatesState
    currentSectorCoordinates:   CoordinatesState
    starBaseCount:              int
    planetCount:                int
    helpCalls:                  int


class FreezeFileState(TypedDict):
    """
    The complete contents of a freeze file (one ending in FREEZE_FILE_SUFFIX)
    """
    gameState:  MissionState
    galaxy:     GalaxyState
    devices:    DeviceManagerState
    events:     EventEngineState
    gameEngine: GameEngineState
