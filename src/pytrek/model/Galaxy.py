
from typing import List
from typing import cast
from typing import NewType

from logging import Logger
from logging import getLogger

from random import choice

from codeallybasic.SingletonV3 import SingletonV3

from pytrek.Constants import GALAXY_ROWS
from pytrek.Constants import GALAXY_COLUMNS
from pytrek.Constants import MAX_KLINGONS_PER_QUADRANT

from pytrek.engine.Computer import Computer
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.Intelligence import Intelligence

from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import CoordinatesState
from pytrek.model.FrozenStates import GalaxyState
from pytrek.model.FrozenStates import QuadrantState
from pytrek.model.Quadrant import Quadrant

from pytrek.settings.GameSettings import GameSettings

from pytrek.GameState import GameState

QuadrantRow = NewType('QuadrantRow', List[Quadrant])
GalaxyGrid  = NewType('GalaxyGrid',  List[QuadrantRow])

type OptionalCoordinates = Coordinates | None

# SST2K quadrant clumping (klumper) formula constants:
#   klumper = min(MAXKLQUAD, 0.25 * skill * (9.0 - length) + 1.0)
KLUMPER_SKILL_SCALE:         float = 0.25
KLUMPER_LENGTH_BASE:         float = 9.0
KLUMPER_OFFSET:              float = 1.0
TEST_LOSING_GAME_TIME_LIMIT: float = 2.0
TEST_WINNING_GAME_KLINGONS:  int   = 1


class Galaxy(metaclass=SingletonV3):
    """
    The Galaxy model
    """
    def __init__(self):
        """"""
        self._computer:     Computer      = Computer()
        self._gameEngine:   GameEngine    = GameEngine()
        self._intelligence: Intelligence  = Intelligence()
        self._gameState:    GameState     = GameState()
        self._gameSettings: GameSettings  = GameSettings()

        self.logger: Logger = getLogger(__name__)

        self._currentQuadrant: Quadrant   = cast(Quadrant, None)    # noqa
        self.quadrants:        GalaxyGrid = GalaxyGrid([])          # 2D array aka python list

        self._createGalaxy()

        self._addEnemies()

        self._placeStarBasesInGalaxy()
        self._placePlanetsInGalaxy()
        self._setInitialQuadrant()

        self.logger.info(f'Galaxy singleton initialized')

    @property
    def currentQuadrant(self) -> Quadrant:
        return self._currentQuadrant

    @currentQuadrant.setter
    def currentQuadrant(self, quadrant: Quadrant):
        self._currentQuadrant = quadrant

    def updateGalaxy(self):
        """"""

    def getStarBaseCoordinates(self) -> OptionalCoordinates:
        """
        Single O(64) scan of the galaxy.

        Returns:  Coordinates of a uniformly random quadrant with a StarBase, or None if none remain
        """
        starBaseCoordinates: List[Coordinates] = []
        for quadrantRow in self.quadrants:
            for quadrant in quadrantRow:
                if quadrant.hasStarBase is True:
                    starBaseCoordinates.append(quadrant.coordinates)

        randomCoordinates: OptionalCoordinates = None
        if len(starBaseCoordinates) > 0:
            randomCoordinates = choice(starBaseCoordinates)

        return randomCoordinates

    def findNearestStarBase(self, origin: Coordinates) -> Quadrant | None:
        """
        Single O(64) scan of the galaxy to find the quadrant containing a
        StarBase closest to origin.

        Args:
            origin: Quadrant coordinates from which to measure galactic distance

        Returns: Nearest Quadrant with a StarBase, or None if no starbases remain
        """
        nearestQuadrant: Quadrant | None = None
        nearestDistance: float           = float('inf')

        for quadrantRow in self.quadrants:
            for quadrant in quadrantRow:
                if quadrant.hasStarBase is True:
                    distance: float = self._computer.computeGalacticDistance(
                        startQuadrantCoordinates=origin,
                        endQuadrantCoordinates=quadrant.coordinates,
                    )
                    if distance < nearestDistance:
                        nearestDistance = distance
                        nearestQuadrant = quadrant

        return nearestQuadrant

    def getCommanderCoordinates(self) -> OptionalCoordinates:
        """
        Single O(64) scan of the galaxy.

        Returns:  Coordinates of a uniformly random quadrant with a live Commander, or None if none remain
        """
        commanderCoordinates: List[Coordinates] = []
        for quadrantRow in self.quadrants:
            for quadrant in quadrantRow:
                if quadrant.commanderCount > 0:
                    commanderCoordinates.append(quadrant.coordinates)

        randomCoordinates: OptionalCoordinates = None
        if len(commanderCoordinates) > 0:
            randomCoordinates = choice(commanderCoordinates)

        return randomCoordinates

    def findCommanderQuadrant(self, excludeCoordinates: Coordinates | None = None) -> Quadrant | None:
        """
        Finds a random quadrant containing at least one live Commander,
        optionally excluding a specific quadrant (such as the Enterprise's).

        Args:
            excludeCoordinates: Optional quadrant coordinates to exclude.

        Returns: A matching Quadrant, or None if no eligible Commander exists.
        """
        eligibleQuadrants: List[Quadrant] = []
        for quadrantRow in self.quadrants:
            for quadrant in quadrantRow:
                if quadrant.commanderCount > 0:
                    if excludeCoordinates is None or quadrant.coordinates != excludeCoordinates:
                        eligibleQuadrants.append(quadrant)

        if len(eligibleQuadrants) == 0:
            return None

        return choice(eligibleQuadrants)

    def getQuadrant(self, quadrantCoordinates: Coordinates) -> Quadrant:

        assert quadrantCoordinates.valid(), f'Invalid quadrant coordinates: {quadrantCoordinates}'

        quadrantRow: QuadrantRow = self.quadrants[quadrantCoordinates.y - 1]
        quadrant:    Quadrant    = quadrantRow[quadrantCoordinates.x - 1]

        return quadrant

    def freezeState(self) -> GalaxyState:
        """
        Serializes all 64 quadrants and the current quadrant coordinates to a dictionary.

        Returns:
            Dictionary containing currentQuadrantCoordinates and quadrants grid
        """
        quadrantsData: List[List[QuadrantState]] = []
        for quadrantRow in self.quadrants:
            rowData: List[QuadrantState] = []
            for quadrant in quadrantRow:
                rowData.append(quadrant.freezeState())
            quadrantsData.append(rowData)

        return {
            'currentQuadrantCoordinates': self._currentQuadrant.coordinates.toJson(),
            'quadrants':                  quadrantsData,
        }

    def thawState(self, galaxyData: GalaxyState):
        """
        Restores all 64 quadrants and currentQuadrant in-place from frozen state data.

        Args:
            galaxyData: Frozen galaxy dictionary produced by freezeState()
        """
        quadrantsData: List[List[QuadrantState]] = galaxyData['quadrants']
        for rowIdx, rowData in enumerate(quadrantsData):
            for colIdx, quadrantData in enumerate(rowData):
                self.quadrants[rowIdx][colIdx].thawState(quadrantData)

        currentCoordDict: CoordinatesState = galaxyData['currentQuadrantCoordinates']
        currentCoords:    Coordinates    = Coordinates(x=int(currentCoordDict['x']), y=int(currentCoordDict['y']))
        self._currentQuadrant = self.getQuadrant(quadrantCoordinates=currentCoords)

    def _addEnemies(self):

        gameSettings: GameSettings = self._gameSettings
        """
            For debugging purposes, collect a list of the coordinates where we placed Klingons;  
            There may be duplicate coordinates if we randomly picked the same quadrant
            """
        self.logger.info(f'Galaxy: {gameSettings.collectKlingonQuadrantCoordinates=}')
        if gameSettings.collectKlingonQuadrantCoordinates is True:
            self._debugKlingonQuadrants: List[Coordinates] = []

        if gameSettings.testWinningGame is True:
            self.__configureTestWinningGame()
        else:
            self.__placeStandardEnemies()

        if gameSettings.testLosingGame is True:
            self.__configureTestLosingGame()

    def _createGalaxy(self):

        self.quadrants = GalaxyGrid([])
        for y in range(1, GALAXY_ROWS + 1):
            quadrantRow: QuadrantRow = QuadrantRow([])
            for x in range(1, GALAXY_COLUMNS + 1):
                coordinates = Coordinates(x, y)
                quadrant = Quadrant(coordinates)
                quadrantRow.append(quadrant)
                if self._gameSettings.announceQuadrantCreation is True:
                    self.logger.debug(f"Created quadrant: ({x},{y})")
            self.quadrants.append(quadrantRow)

    def _placePlanetsInGalaxy(self) -> int:
        # noinspection SpellCheckingInspection
        """
        ```java
            for (int i = 0; i < myPlanetCount; i++) {

                Coordinates pCoords = Intelligence.getRandomQuadrantCoordinates();
                int         x       = pCoords.getXCoordinate();
                int         y       = pCoords.getYCoordinate();
                Quadrant    pQuad   = myQuadrants[x][y];
                pQuad.addPlanet();
            }
        ```
        """
        planetCount: int = self._gameState.planetCount
        for x in range(planetCount):

            quadrantCoordinates: Coordinates = self._intelligence.generateQuadrantCoordinates()
            quadrant:            Quadrant    = self.getQuadrant(quadrantCoordinates)
            #
            # Quadrants are allowed only a single planet and cannot have a starbase
            #
            while quadrant.hasPlanet is True or quadrant.hasStarBase is True:
                quadrantCoordinates = self._intelligence.generateQuadrantCoordinates()
                quadrant            = self.getQuadrant(quadrantCoordinates)
                self.logger.debug(f'Generated new quadrant for planet')

            quadrant.addPlanet()
            self.logger.debug(f'Quadrant: {quadrantCoordinates} has a planet')

        return planetCount

    def _placeStarBasesInGalaxy(self):
        """
        Place a random number of bases in the galaxy

        """
        starBaseCount: int = self._gameState.starBaseCount
        while starBaseCount != 0:
            quadrantCoordinates: Coordinates = self._intelligence.generateQuadrantCoordinates()
            quadrant:            Quadrant  = self.getQuadrant(quadrantCoordinates)
            while not quadrant.hasStarBase:
                # TODO this code seems wrong
                quadrantCoordinates = self._intelligence.generateQuadrantCoordinates()
                quadrant            = self.getQuadrant(quadrantCoordinates)

                self.logger.debug(f"StarBase at quadrant {quadrantCoordinates}")
                quadrant.addStarBase()
                starBaseCount -= 1

    def _setInitialQuadrant(self):
        """"""
        coordinates: Coordinates = self._intelligence.generateQuadrantCoordinates()
        self.logger.debug(f'Current Quadrant set to: {coordinates}')

        row: QuadrantRow = self.quadrants[coordinates.y - 1]
        self._currentQuadrant = row[coordinates.x - 1]

    def _getQuadrantTotalEnemies(self, quadrant: Quadrant) -> int:
        totalEnemies: int = quadrant.klingonCount + quadrant.commanderCount + quadrant.superCommanderCount
        return totalEnemies

    def __placeKlingonsInGalaxy(self):
        """
        Places ordinary Klingon battle cruisers into quadrants in squadrons
        ('clumps') using canonical SST2K clumping rather than dropping 1 ship
        at a time uniformly across all 100 quadrants:

            klumper = min(MAXKLQUAD, 0.25 * skill * (9.0 - length) + 1.0)
            klump   = min(krem, int((1.0 - r * r) * klumper))

        Why clumping is used:
            - Concentrates enemies into multi-ship tactical battlegrounds,
              especially in Short games (length = 1 -> 9.0 - length = 8.0),
              preventing tedious single-ship hide-and-seek across the 8x8 galaxy.
            - Enforces MAX_KLINGONS_PER_QUADRANT (9) so the hundreds digit in
              3-digit KBS sensor/chart codes never overflows into 4 digits.
        """
        remainingToPlace: int   = self._gameState.remainingKlingons
        skill:            int   = self._gameState.playerType.value
        gameLength:       int   = self._gameState.gameType.value
        rawKlumper:       float = (KLUMPER_SKILL_SCALE * skill * (KLUMPER_LENGTH_BASE - gameLength)) + KLUMPER_OFFSET
        klumper:          float = min(float(MAX_KLINGONS_PER_QUADRANT), rawKlumper)

        self.logger.debug(f'Placing {remainingToPlace} Klingons with klumper={klumper}')

        while remainingToPlace > 0:
            randomVal: float = self._intelligence.rand()
            klump:     int   = int((1.0 - (randomVal * randomVal)) * klumper)
            if klump <= 0:
                continue
            if klump > remainingToPlace:
                klump = remainingToPlace

            while True:
                coordinates: Coordinates = self._intelligence.generateQuadrantCoordinates()
                quadrant:    Quadrant    = self.getQuadrant(coordinates)
                projectedEnemies: int    = self._getQuadrantTotalEnemies(quadrant=quadrant) + klump
                if quadrant.hasSuperNova is False and projectedEnemies <= MAX_KLINGONS_PER_QUADRANT:
                    break

            for clumpIdx in range(klump):
                if self._gameSettings.collectKlingonQuadrantCoordinates is True:
                    self._debugKlingonQuadrants.append(coordinates)
                quadrant.addKlingon()

            remainingToPlace -= klump

        if self._gameSettings.printKlingonPlacement is True:
            self.__debugPrintKlingonPlacement()

    def __placeCommandersInGalaxy(self):
        """
        Places Klingon Commanders using canonical SST2K rules:
            - At most 1 Commander per quadrant.
            - Total Klingon-empire ships in the quadrant cannot exceed MAX_KLINGONS_PER_QUADRANT (9).
            - Commanders prefer joining quadrants that already contain ordinary Klingons
              (controlled by gameSettings.loneCommanderProbability, default 0.25).
        """
        loneCommanderProbability: float = self._gameSettings.loneCommanderProbability
        for cmdrIdx in range(self._gameState.remainingCommanders):
            while True:
                coordinates:  Coordinates = self._intelligence.generateQuadrantCoordinates()
                quadrant:     Quadrant    = self.getQuadrant(coordinates)
                totalEnemies: int         = self._getQuadrantTotalEnemies(quadrant=quadrant)
                if quadrant.hasSuperNova is True:
                    continue
                if quadrant.commanderCount > 0 or totalEnemies >= MAX_KLINGONS_PER_QUADRANT:
                    continue
                if quadrant.klingonCount > 0 or self._intelligence.rand() < loneCommanderProbability:
                    break
            quadrant.addCommander()

    def __placeSuperCommandersInGalaxy(self):
        """
        Places the Super Commander in a valid quadrant without exceeding
        MAX_KLINGONS_PER_QUADRANT (9).
        """
        for scIdx in range(self._gameState.remainingSuperCommanders):
            while True:
                coordinates:  Coordinates = self._intelligence.generateQuadrantCoordinates()
                quadrant:     Quadrant    = self.getQuadrant(coordinates)
                totalEnemies: int         = self._getQuadrantTotalEnemies(quadrant=quadrant)
                if quadrant.hasSuperNova is False and totalEnemies < MAX_KLINGONS_PER_QUADRANT:
                    break
            quadrant.addSuperCommander()

    def __debugPrintKlingonPlacement(self):
        """
        """
        for y in range(GALAXY_ROWS):
            quadRow = self.quadrants[y]
            for x in range(GALAXY_COLUMNS):
                quadrant: Quadrant = quadRow[x]
                self.logger.debug(f'Quadrant({quadrant.coordinates}) Klingon Count: {quadrant.klingonCount}')

    def __configureTestWinningGame(self):
        """
        Places only a single Klingon in the galaxy for testing game victory.
        """
        self._gameState.remainingKlingons        = TEST_WINNING_GAME_KLINGONS
        self._gameState.remainingCommanders      = 0
        self._gameState.remainingSuperCommanders = 0
        self.__placeKlingonsInGalaxy()
        self._gameState.syncRemainingResources()

    def __configureTestLosingGame(self):
        """
        Sets a minimal remaining game time for testing game defeat by time expiration.
        """
        self._gameState.remainingGameTime = TEST_LOSING_GAME_TIME_LIMIT
        self._gameState.syncRemainingResources()

    def __placeStandardEnemies(self):
        """
        Places Klingons, Commanders, and Super Commanders according to debug/standard settings.
        """
        gameSettings: GameSettings = self._gameSettings
        if gameSettings.noKlingons is True:
            self._gameState.remainingKlingons = 0
        else:
            self.__placeKlingonsInGalaxy()
        if gameSettings.noCommanders is True:
            self._gameState.remainingCommanders = 0
        else:
            self.__placeCommandersInGalaxy()
        if gameSettings.noSuperCommanders is True:
            self._gameState.remainingSuperCommanders = 0
        else:
            self.__placeSuperCommandersInGalaxy()

        if (
            gameSettings.noKlingons is True
            or gameSettings.noCommanders is True
            or gameSettings.noSuperCommanders is True
        ):
            self._gameState.syncRemainingResources()
