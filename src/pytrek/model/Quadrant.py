
from typing import List
from typing import NewType
from typing import cast

from logging import Logger
from logging import getLogger

from pytrek.Constants import QUADRANT_COLUMNS
from pytrek.Constants import QUADRANT_ROWS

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

            oldEnterpriseRow = self._sectors[self._enterpriseCoordinates.y]
            oldSector: Sector = oldEnterpriseRow[self._enterpriseCoordinates.x]
            oldSector.type   = SectorType.EMPTY
            oldSector.sprite = None

        self.logger.debug(f"Placing enterprise @quadrant: {coordinates}")

        sectorRow: SectorRow = self._sectors[coordinates.y]
        sector: Sector = sectorRow[coordinates.x]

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
        sectorRow: SectorRow = self._sectors[sectorCoordinates.y]
        sector:    Sector    = sectorRow[sectorCoordinates.x]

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
                sector: Sector = self.getSector(enemy.gameCoordinates)
                sector.type   = SectorType.EMPTY
                sector.sprite = None
            else:
                liveEnemies.append(enemy)

        return liveEnemies

    def _createQuadrant(self):
        for y in range(QUADRANT_ROWS):
            row: SectorRow = SectorRow([])
            for x in range(QUADRANT_COLUMNS):

                coordinates: Coordinates = Coordinates(x=x, y=y)
                sector: Sector = Sector(sprite=None, type=SectorType.EMPTY, coordinates=coordinates)
                row.append(sector)
                self.logger.debug(f'Created empty sector ({x},{y})')
            self._sectors.append(row)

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
