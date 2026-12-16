
from typing import List
from typing import cast
from typing import NewType

from logging import Logger
from logging import getLogger

from pytrek.Constants import QUADRANT_COLUMNS
from pytrek.Constants import QUADRANT_ROWS

from pytrek.engine.ArcadePoint import ArcadePoint

from pytrek.gui.gamepieces.GamePiece import GamePiece
from pytrek.gui.gamepieces.StarBase import StarBase
from pytrek.gui.gamepieces.commander.Commander import Commander
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.GamePieceTypes import Enemies
from pytrek.gui.gamepieces.GamePieceTypes import Enemy

from pytrek.gui.gamepieces.klingon.Klingon import Klingon
from pytrek.gui.gamepieces.Planet import Planet
from pytrek.gui.gamepieces.PlanetType import PlanetType
from pytrek.gui.gamepieces.supercommander.SuperCommander import SuperCommander

from pytrek.model.Coordinates import Coordinates
from pytrek.model.FrozenStates import CoordinatesState
from pytrek.model.FrozenStates import EnemyState
from pytrek.model.FrozenStates import PlanetState
from pytrek.model.FrozenStates import QuadrantState
from pytrek.model.Sector import Sector
from pytrek.model.SectorType import SectorType

from pytrek.engine.Intelligence import Intelligence

from pytrek.settings.GameSettings import GameSettings

SectorRow    = NewType('SectorRow', List[Sector])
QuadrantGrid = NewType('QuadrantGrid', List[SectorRow])


class Quadrant:
    """
    Quadrant Management
    """
    def __init__(self, coordinates: Coordinates):
        """
            Initialize a quadrant
        """
        from pytrek.engine.GameEngine import GameEngine     # Avoid recursion

        self.logger:       Logger       = getLogger(__name__)
        self._coordinates: Coordinates  = coordinates
        self._sectors:     QuadrantGrid = QuadrantGrid([])

        self._intelligence: Intelligence = Intelligence()
        self._gameEngine:   GameEngine   = GameEngine()
        self._gameSettings: GameSettings = GameSettings()

        self._klingonCount:        int = 0
        self._commanderCount:      int = 0
        self._superCommanderCount: int = 0
        self._hasStarBase:    bool = False
        self._hasPlanet:      bool = False
        self._hasSuperNova:   bool = False
        self._scanned:        bool = False

        self._klingons:        Enemies = Enemies([])
        self._commanders:      Enemies = Enemies([])
        self._superCommanders: Enemies = Enemies([])

        self._planet:   Planet | None   = None
        self._starBase: StarBase | None = None

        self._enterprise:            Enterprise | None  = None
        self._starBaseCoordinates:   Coordinates | None = None
        self._enterpriseCoordinates: Coordinates | None = None

        self._createQuadrant()

    def placeEnterprise(self, enterprise: Enterprise, coordinates: Coordinates):
        """
        Explicitly place the Enterprise;   Since only there can be only one it is not possible to
        have doppelganger Enterprise's from alternate timelines;  Hopefully, not woke timelines.

        Args:
            enterprise:     The fighting ship to place in this quadrant

            coordinates:    The sector coordinates in which to place the Enterprise
        """
        if self._enterpriseCoordinates is not None:

            oldEnterpriseRow = self._sectors[self._enterpriseCoordinates.y - 1]
            oldSector: Sector = oldEnterpriseRow[self._enterpriseCoordinates.x - 1]
            oldSector.type   = SectorType.EMPTY
            oldSector.sprite = None

        self.logger.debug(f"Placing enterprise @quadrant: {coordinates}")

        sectorRow: SectorRow = self._sectors[coordinates.y - 1]
        sector: Sector = sectorRow[coordinates.x - 1]

        sector.type        = SectorType.ENTERPRISE
        sector.coordinates = coordinates
        sector.sprite      = enterprise

        self.logger.info(f"Enterprise @sector: {coordinates}")

        self._enterprise = enterprise
        enterprise.gameCoordinates  = coordinates
        self._enterpriseCoordinates = coordinates
        self.scanned = True     # Naturally, we are here

    @property
    def coordinates(self) -> Coordinates:
        """
        Read-only as set when the quadrant is created

        Returns:  Our coordinates in the Galaxy
        """
        return self._coordinates

    @property
    def enterprise(self) -> Enterprise:
        """
        Read only property as we cannot have doppelganger Enterprises from other timelines !!!

        Returns:  The Enterprise Sprite
        """
        assert self._enterprise is not None, 'Developer Error'
        return self._enterprise

    @property
    def enterpriseCoordinates(self) -> Coordinates:
        assert self._enterpriseCoordinates is not None, 'Developer Error'
        return self._enterpriseCoordinates

    @enterpriseCoordinates.setter
    def enterpriseCoordinates(self, newCoordinates: Coordinates):
        self._enterpriseCoordinates = newCoordinates

    @property
    def klingonCount(self) -> int:
        """"""
        return self._klingonCount

    @klingonCount.setter
    def klingonCount(self, newValue: int):
        self._klingonCount = newValue

    @property
    def commanderCount(self) -> int:
        return self._commanderCount

    @commanderCount.setter
    def commanderCount(self, newValue: int):
        self._commanderCount = newValue

    @property
    def superCommanderCount(self) -> int:
        return self._superCommanderCount

    @superCommanderCount.setter
    def superCommanderCount(self, newValue: int):
        self._superCommanderCount = newValue

    @property
    def klingons(self) -> Enemies:
        return self._klingons

    @property
    def commanders(self) -> Enemies:
        return self._commanders

    @property
    def superCommanders(self) -> Enemies:
        return self._superCommanders

    @property
    def scanned(self) -> bool:
        """
        Returns whether this quadrant was part of a long range sensor scan

        Returns:  `True` if this quadrant participated in a long range sensor scan, else `False`
        """
        return self._scanned

    @scanned.setter
    def scanned(self, newValue: bool):
        self._scanned = newValue

    @property
    def hasStarBase(self) -> bool:
        return self._hasStarBase

    @hasStarBase.setter
    def hasStarBase(self, newValue: bool):
        self._hasStarBase = newValue

    @property
    def hasPlanet(self) -> bool:
        return self._hasPlanet

    @hasPlanet.setter
    def hasPlanet(self, newValue: bool):
        self._hasPlanet = newValue

    @property
    def hasSuperNova(self) -> bool:
        return self._hasSuperNova

    @hasSuperNova.setter
    def hasSuperNova(self, newValue: bool):
        """
        Should only be used by the Super Nova event handler

        Args:
            newValue: Should always be true;  No way to "un-SuperNova"
        """
        assert newValue is True, "Sorry, you cannot undo a Super Nova event"
        self._hasSuperNova = True

    @property
    def planet(self) -> Planet:
        assert self._planet is not None, 'Developer Error'
        return self._planet

    @property
    def starBase(self) -> StarBase:
        assert self._starBase is not None, 'Developer Error'
        return self._starBase

    def getSector(self, sectorCoordinates: Coordinates) -> Sector:
        """

        Args:
            sectorCoordinates:

        Returns:  The sector at x,y

        """
        sectorRow: SectorRow = self._sectors[sectorCoordinates.y - 1]
        sector:    Sector    = sectorRow[sectorCoordinates.x - 1]

        return sector

    def addKlingon(self) -> Klingon:
        """
        Returns the added Klingon for use by our testing/debugging code

        Returns:  The 'added' Klingon
        """
        self._klingonCount += 1
        klingon: Klingon = self._placeAKlingon()
        self._klingons.append(cast(Enemy, klingon))

        return klingon

    def addCommander(self) -> Commander:
        """
        Returns the added  commander for use by our testing/debugging code

        Returns:  The 'added' Commander
        """
        self._commanderCount += 1
        commander: Commander = self._placeACommander()

        self._commanders.append(cast(Enemy, commander))

        return commander

    def addSuperCommander(self) -> SuperCommander:
        """
        Returns the added super commander for use by our testing/debugging code

        Returns:  The 'added' SuperCommander
        """
        self._superCommanderCount += 1
        superCommander: SuperCommander = self._placeASuperCommander()
        
        self._superCommanders.append(cast(Enemy, superCommander))

        return superCommander

    def addPlanet(self):

        self.hasPlanet = True

        sector      = self.getRandomEmptySector()
        sector.type = SectorType.PLANET

        planetType: PlanetType = self._intelligence.computeRandomPlanetType()
        self._planet = Planet(planetType=planetType, sectorCoordinates=sector.coordinates)

    def addStarBase(self):
        """
        """
        self.hasStarBase = True
        self.placeAStarBase()

    def getRandomEmptySector(self) -> Sector:
        """

        Returns:  An empty sector
        """

        randomSectorCoordinates = self._intelligence.generateSectorCoordinates()
        sector                  = self.getSector(randomSectorCoordinates)

        while sector.type != SectorType.EMPTY:
            randomSectorCoordinates = self._intelligence.generateSectorCoordinates()
            sector = self.getSector(randomSectorCoordinates)

        return sector

    def isSectorEmpty(self, sectorCoordinates: Coordinates) -> bool:
        """

        Args:
            sectorCoordinates:   The coordinates to check

        Returns: True if sector is unoccupied else False
        """
        ans: bool = False

        checkSector: Sector = self.getSector(sectorCoordinates=sectorCoordinates)
        if checkSector.type == SectorType.EMPTY:
            ans = True
        return ans

    def removeDeadEnemies(self):

        self._klingons        = self._removeZombies(self._klingons)
        self._commanders      = self._removeZombies(self._commanders)
        self._superCommanders = self._removeZombies(self._superCommanders)

    def placeAStarBase(self):
        """
        Randomly place a StarBase
        """
        self.logger.info(f"StarBase @Quadrant {self.coordinates}")

        sector: Sector = self.getRandomEmptySector()
        sector.type    = SectorType.STARBASE

        self._starBaseCoordinates = sector.coordinates

        self._starBase = StarBase(sectorCoordinates=sector.coordinates)

        sector.sprite = self._starBase

        self.logger.info(f"Star Base @Sector {sector}")

    def removeCommander(self) -> Commander | None:
        """
        Removes and returns a live Commander from this quadrant, clearing its
        sector and detaching it from any active sprite lists.

        Returns: The removed Commander, or None if none are present.
        """
        if len(self._commanders) == 0:
            return None

        commander: Commander = cast(Commander, self._commanders.pop())
        self._commanderCount -= 1
        sector: Sector = self.getSector(commander.gameCoordinates)
        sector.type   = SectorType.EMPTY
        sector.sprite = None
        commander.remove_from_sprite_lists()

        return commander

    def placeExistingCommander(self, commander: Commander):
        """
        Places an existing Commander relocated from another quadrant into a
        random empty sector of this quadrant.

        Args:
            commander: The Commander to relocate into this quadrant.
        """
        sector: Sector = self.getRandomEmptySector()
        sector.type    = SectorType.COMMANDER
        sector.sprite  = commander

        arcadePoint: ArcadePoint = GamePiece.gamePositionToScreenPosition(sector.coordinates)
        commander.gameCoordinates   = sector.coordinates
        commander.center_x          = arcadePoint.x
        commander.center_y          = arcadePoint.y
        commander.lastTimeCheck     = round(self._gameEngine.gameClock)
        commander.timeSinceMovement = self._gameEngine.gameClock

        self._commanderCount += 1
        self._commanders.append(cast(Enemy, commander))

    def removeStarBase(self):
        """
        Removes this quadrant's StarBase, clearing its sector and detaching its sprite.
        """
        if self._hasStarBase is True:
            if self._starBaseCoordinates is not None:
                sector: Sector = self.getSector(self._starBaseCoordinates)
                sector.type   = SectorType.EMPTY
                sector.sprite = None
            if self._starBase is not None:
                self._starBase.remove_from_sprite_lists()
                self._starBase = None
            self._starBaseCoordinates = None
            self._hasStarBase = False

    def decrementEnemyCount(self, enemy: Enemy):
        """
        Decrements the appropriate counter
        Args:
            enemy:  The enemy we just whacked
        """
        if isinstance(enemy, Klingon):
            self._klingonCount -= 1
        elif isinstance(enemy, Commander):
            self._commanderCount -= 1
        elif isinstance(enemy, SuperCommander):
            self._superCommanderCount -= 1

    def freezeState(self) -> QuadrantState:
        """
        Serializes this quadrant's state to a JSON-compatible dictionary.

        Returns:
            Dictionary containing scanned/supernova flags, starbase, planet, and enemies
        """
        starBaseCoordsData: CoordinatesState | None = None
        if self._starBaseCoordinates is not None:
            starBaseCoordsData = self._starBaseCoordinates.toJson()

        planetData: PlanetState | None = None
        if self._planet is not None:
            planetData = {
                'planetType':  self._planet.planetType.name,
                'coordinates': self._planet.gameCoordinates.toJson(),
            }

        return {
            'coordinates':         self._coordinates.toJson(),
            'scanned':             self._scanned,
            'hasSuperNova':        self._hasSuperNova,
            'hasStarBase':         self._hasStarBase,
            'starBaseCoordinates': starBaseCoordsData,
            'hasPlanet':           self._hasPlanet,
            'planet':              planetData,
            'klingons':            self._serializeEnemies(self._klingons),
            'commanders':          self._serializeEnemies(self._commanders),
            'superCommanders':     self._serializeEnemies(self._superCommanders),
        }

    def thawState(self, quadrantData: QuadrantState):
        """
        Restores this quadrant's state in-place from a frozen state dictionary.

        Args:
            quadrantData: Frozen quadrant dictionary produced by freezeState()
        """
        self._clearQuadrantState()

        self._scanned      = bool(quadrantData['scanned'])
        self._hasSuperNova = bool(quadrantData['hasSuperNova'])

        starBaseCoordsData: CoordinatesState | None = quadrantData['starBaseCoordinates']
        if bool(quadrantData['hasStarBase']) is True and starBaseCoordsData is not None:
            sbCoords: Coordinates = self._coordsFromDict(starBaseCoordsData)
            sbSector: Sector      = self.getSector(sbCoords)
            sbSector.type         = SectorType.STARBASE
            self._starBaseCoordinates = sbCoords
            self._starBase            = StarBase(sectorCoordinates=sbCoords)
            sbSector.sprite           = self._starBase
            self._hasStarBase         = True

        planetData: PlanetState | None = quadrantData['planet']
        if bool(quadrantData['hasPlanet']) is True and planetData is not None:
            planetCoords: Coordinates = self._coordsFromDict(planetData['coordinates'])
            planetType:   PlanetType  = PlanetType[planetData['planetType']]
            planetSector: Sector      = self.getSector(planetCoords)
            planetSector.type         = SectorType.PLANET
            self._planet              = Planet(planetType=planetType, sectorCoordinates=planetCoords)
            self._hasPlanet           = True

        self._reloadEnemies(enemyListData=quadrantData['klingons'],        sectorType=SectorType.KLINGON)
        self._reloadEnemies(enemyListData=quadrantData['commanders'],      sectorType=SectorType.COMMANDER)
        self._reloadEnemies(enemyListData=quadrantData['superCommanders'], sectorType=SectorType.SUPER_COMMANDER)

    def _placeAKlingon(self) -> Klingon:
        """
        Creates an enemy and places it at a random empty sector
        """

        sector        = self.getRandomEmptySector()
        sector.type   = SectorType.KLINGON

        moveInterval: int      = self._intelligence.computeKlingonMoveInterval()
        klingon     = Klingon(coordinates=sector.coordinates, moveInterval=moveInterval)

        klingon.power             = self._intelligence.computeKlingonPower()
        klingon.firingInterval    = self._intelligence.computeKlingonFiringInterval()
        klingon.lastTimeCheck     = round(self._gameEngine.gameClock)
        klingon.timeSinceMovement = self._gameEngine.gameClock

        sector.sprite = klingon

        if sector.coordinates.x == 0 and sector.coordinates.y == 0:
            self.logger.debug(f'{self.coordinates} {klingon.id=} is at sector: {sector.coordinates}')

        self.logger.debug(f"Placed enemy at quadrant: {self._coordinates} {klingon=}")
        return klingon

    def _placeACommander(self) -> Commander:
        """
        Create and place a Commander at a random empty sector

        Returns:  The 'placed' commander
        """
        sector      = self.getRandomEmptySector()
        sector.type = SectorType.COMMANDER

        moveInterval: int       = self._intelligence.computeCommanderMoveInterval()
        commander:    Commander = Commander(coordinates=sector.coordinates, moveInterval=moveInterval)
        cPower:       float     = self._intelligence.computeCommanderPower(playerType=self._gameSettings.playerType)

        commander.power             = cPower
        commander.firingInterval    = self._intelligence.computeCommanderFiringInterval()
        commander.lastTimeCheck     = round(self._gameEngine.gameClock)
        commander.timeSinceMovement = self._gameEngine.gameClock

        sector.sprite = commander

        self.logger.debug(f'Placed commander at quadrant: {self.coordinates} {commander=}')
        return commander

    def _placeASuperCommander(self) -> SuperCommander:

        sector: Sector      = self.getRandomEmptySector()
        sector.type = SectorType.SUPER_COMMANDER

        moveInterval: int = self._intelligence.computeSuperCommanderMoveInterval()

        superCommander: SuperCommander = SuperCommander(coordinates=sector.coordinates, moveInterval=moveInterval)

        superCommander.power             = self._intelligence.computeSuperCommanderPower(playerType=self._gameSettings.playerType)
        superCommander.firingInterval    = self._intelligence.computeSuperCommanderFiringInterval()
        superCommander.lastTimeCheck     = round(self._gameEngine.gameClock)
        superCommander.timeSinceMovement = self._gameEngine.gameClock

        sector.sprite = superCommander
        return superCommander

    def _removeZombies(self, enemies: Enemies) -> Enemies:
        """
        Filters out destroyed enemies (power <= 0.0) from the given enemy list,
        decrements the matching quadrant enemy counter, and clears each dead
        enemy's sector.

        Args:
            enemies: The list of enemies to inspect and prune.

        Returns: The remaining live enemies.
        """

        liveEnemies: Enemies = Enemies([])

        for zombie in enemies:
            enemy: Enemy = zombie
            if enemy.power <= 0.0:
                self.logger.info(f'Found dead enemy: {enemy.id}')
                self.decrementEnemyCount(enemy=enemy)
                enemy.remove_from_sprite_lists()
                sector: Sector = self.getSector(enemy.gameCoordinates)
                sector.type   = SectorType.EMPTY
                sector.sprite = None
            else:
                liveEnemies.append(enemy)

        return liveEnemies

    def _createQuadrant(self):
        for y in range(1, QUADRANT_ROWS + 1):
            row: SectorRow = SectorRow([])
            for x in range(1, QUADRANT_COLUMNS + 1):

                coordinates: Coordinates = Coordinates(x=x, y=y)
                sector: Sector = Sector(sprite=None, type=SectorType.EMPTY, coordinates=coordinates)
                row.append(sector)
                self.logger.debug(f'Created empty sector ({x},{y})')
            self._sectors.append(row)

    def _clearQuadrantState(self):
        """
        Clears all sector contents, sprites, and enemy/object references in-place.
        """
        for enemy in self._klingons + self._commanders + self._superCommanders:
            enemy.remove_from_sprite_lists()

        if self._starBase is not None:
            self._starBase.remove_from_sprite_lists()

        self._klingons            = Enemies([])
        self._commanders          = Enemies([])
        self._superCommanders     = Enemies([])
        self._klingonCount        = 0
        self._commanderCount      = 0
        self._superCommanderCount = 0

        self._hasStarBase         = False
        self._starBase            = None
        self._starBaseCoordinates = None
        self._hasPlanet           = False
        self._planet              = None
        self._enterprise          = None
        self._enterpriseCoordinates = None
        self._hasSuperNova        = False
        self._scanned             = False

        for row in self._sectors:
            for sector in row:
                sector.type   = SectorType.EMPTY
                sector.sprite = None

    def _serializeEnemies(self, enemies: Enemies) -> List[EnemyState]:
        """
        Serializes an enemy list into JSON-compatible dictionaries.
        """
        serialized: List[EnemyState] = []
        for enemy in enemies:
            serialized.append({
                'coordinates':    enemy.gameCoordinates.toJson(),
                'power':          enemy.power,
                'moveInterval':   enemy.moveInterval,
                'firingInterval': enemy.firingInterval,
            })
        return serialized

    def _reloadEnemies(self, enemyListData: List[EnemyState], sectorType: SectorType):
        """
        Reconstructs enemies of the specified SectorType from saved JSON data.
        """
        for enemyData in enemyListData:
            coords:         Coordinates = self._coordsFromDict(enemyData['coordinates'])
            moveInterval:   int         = int(enemyData['moveInterval'])
            firingInterval: int         = int(enemyData['firingInterval'])
            power:          float       = float(enemyData['power'])

            enemy: Enemy
            if sectorType == SectorType.KLINGON:
                klingon: Klingon = Klingon(coordinates=coords, moveInterval=moveInterval)
                enemy = cast(Enemy, klingon)
                self._klingons.append(enemy)
                self._klingonCount += 1
            elif sectorType == SectorType.COMMANDER:
                commander: Commander = Commander(coordinates=coords, moveInterval=moveInterval)
                enemy = cast(Enemy, commander)
                self._commanders.append(enemy)
                self._commanderCount += 1
            else:
                superCommander: SuperCommander = SuperCommander(coordinates=coords, moveInterval=moveInterval)
                enemy = cast(Enemy, superCommander)
                self._superCommanders.append(enemy)
                self._superCommanderCount += 1

            enemy.power             = power
            enemy.firingInterval    = firingInterval
            enemy.lastTimeCheck     = round(self._gameEngine.gameClock)
            enemy.timeSinceMovement = self._gameEngine.gameClock

            sector: Sector = self.getSector(coords)
            sector.type    = sectorType
            sector.sprite  = enemy

    def _coordsFromDict(self, coordDict: CoordinatesState) -> Coordinates:
        return Coordinates(x=int(coordDict['x']), y=int(coordDict['y']))

    def __str__(self) -> str:

        depiction: str = (
            f'coordinates={self.coordinates} '
            f'klingonCount={self.klingonCount} '
            f'commanderCount={self.commanderCount} '
            f'superCommanderCount={self._superCommanderCount} '
            f'hasStarBase={self.hasStarBase}'
        )

        return depiction

    def __repr__(self) -> str:
        return self.__str__()
