
from typing import List
from typing import cast
from typing import Callable
from typing import Optional

from logging import Logger
from logging import getLogger

from arcade import Sprite
from arcade import SpriteList
from arcade import SpriteSheet

from pytrek.GameState import GameState

from pytrek.LocateResources import LocateResources
from pytrek.SoundMachine import SoundMachine
from pytrek.SoundMachine import SoundType
from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType

from pytrek.gui.ConsoleMessageType import ConsoleMessageType
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.GamePieceTypes import Enemies
from pytrek.gui.gamepieces.GamePieceTypes import Enemy
from pytrek.gui.gamepieces.PhaserBolt import PhaserBolt
from pytrek.gui.gamepieces.base.BaseTorpedoExplosion import TextureList
from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy

from pytrek.mediators.base.BaseMediator import BaseMediator
from pytrek.model.Coordinates import Coordinates

from pytrek.model.Quadrant import Quadrant

from pytrek.settings.GameSettings import GameSettings


PhaserVolleyCompleteCallback = Callable[[Quadrant], None]

HIGH_SPEED_SHIELD_CONTROL_ENERGY: float = 200.0


class EnterprisePhaserMediator(BaseMediator):
    """
    Handles Phaser firing, damage calculations, visual rendering, and audio
    feedback for the USS Enterprise's Phaser weapons.

    This mediator:
    - Preloads and coordinates Phaser fire
    - Manages the lifecycle, updating, and drawing of active Phaser bolts.
    - Resolves Phaser firing targeting for all enemies within the current quadrant.
    - Calculates
        * Distance-based Phaser hit damage
        * Updates enemy energy
        * Processes enemy destruction and removal from the quadrant.
    """

    def __init__(self, volleyCompleteCallback: Optional[PhaserVolleyCompleteCallback] = None):

        super().__init__()

        self.logger: Logger = getLogger(__name__)

        self._volleyCompleteCallback: Optional[PhaserVolleyCompleteCallback] = volleyCompleteCallback

        self._gameSettings:   GameSettings   = GameSettings()
        self._gameEngine:     GameEngine     = GameEngine()
        self._gameState:      GameState      = GameState()
        self._intelligence:   Intelligence   = Intelligence()
        self._devices:        DeviceManager  = DeviceManager()
        # self._messageConsole: MessageConsole = MessageConsole()
        self._soundMachine:   SoundMachine   = SoundMachine()

        self._messageConsole: MessageConsoleProxy = MessageConsoleProxy()

        self._phaserBolts:     SpriteList      = SpriteList()
        self._pendingKills:    List[Enemy]     = []
        self._pendingQuadrant: Quadrant | None = None
        self._phaserFireTextures: TextureList = self._loadFirePhaserTextures()

    def draw(self):
        self._phaserBolts.draw()

    def update(self, quadrant: Quadrant):
        hadActiveBolts: bool = len(self._phaserBolts) > 0
        self._phaserBolts.update()
        if hadActiveBolts is True and len(self._phaserBolts) == 0:
            for enemy in self._pendingKills:
                self._killEnemy(enemy=enemy)
            self._pendingKills.clear()
            self._pendingQuadrant = None
            quadrant.removeDeadEnemies()
            quadrant.enterprise.angle = 0
            if self._volleyCompleteCallback:
                self._volleyCompleteCallback(quadrant)

    def clear(self):
        """
        Clears all active Phaser bolts when leaving a quadrant, finalizing any
        pending lethal hits so GameState and Quadrant counts remain in sync.
        """
        if len(self._pendingKills) > 0:
            for enemy in self._pendingKills:
                self._killEnemy(enemy=enemy)
            self._pendingKills.clear()
            if self._pendingQuadrant is not None:
                self._pendingQuadrant.removeDeadEnemies()
        self._pendingQuadrant = None
        self._phaserBolts.clear()

    def phaserFireTextures(self) -> TextureList:
        return self._phaserFireTextures

    def firePhasers(self, quadrant: Quadrant, phaserPower: float = 300.0, raiseShieldsAfterPhasers: bool = True):
        """
        Fires Phasers across enemies in the quadrant using phaserPower as a shared
        energy budget (tracking remainingPower across targets to match SST2K's
        automatic phasers rather than giving each enemy the full phaserPower).

        When shields are up, enforces the safety interlock via high-speed shield
        control (200 units of energy) or drops shields when raiseShieldsAfterPhasers
        is False.

        Args:
            quadrant:                  The quadrant we are in
            phaserPower:               How much energy to expend
            raiseShieldsAfterPhasers:  If True and shields are up, activate high-speed
                                       shield control; if False, lower shields and leave
                                       them down after firing.
        """

        enemies: Enemies = Enemies([])
        enemies.extend(quadrant.klingons)
        enemies.extend(quadrant.commanders)
        enemies.extend(quadrant.superCommanders)

        if len(enemies) == 0:
            self._soundMachine.playSound(soundType=SoundType.UnableToComply)
            self._messageConsole.displayMessage("Nothing to fire at")
        else:
            if self._handleShieldInterlock(phaserPower=phaserPower, raiseShieldsAfterPhasers=raiseShieldsAfterPhasers) is False:
                return

            enterpriseCoordinates: Coordinates = quadrant.enterpriseCoordinates

            self._gameState.energy -= phaserPower
            if self._didPhasersOverheat(quadrant=quadrant, phaserPower=phaserPower) is False:
                remainingPower: float = phaserPower
                for enemy in enemies:
                    if enemy.power > 0.0 and remainingPower > 0.0:
                        expendedPower: float = self._damageEnemy(enemy, enterpriseCoordinates, remainingPower)
                        remainingPower -= expendedPower

                        self._placePhaserBolt(enterprise=quadrant.enterprise, enemy=enemy)
                        self._soundMachine.playSound(soundType=SoundType.PhaserFired)
                        if enemy.power <= 0.0:
                            enemy.power = 0.0
                            self._pendingKills.append(enemy)
                            self._pendingQuadrant = quadrant

    def _handleShieldInterlock(self, phaserPower: float, raiseShieldsAfterPhasers: bool) -> bool:
        """
        Enforces the phaser/shield safety interlock when shields are raised.

        Returns:
            True if firing may proceed, False if aborted due to insufficient energy.
        """
        if self._devices.getDeviceStatus(deviceType=DeviceType.Shields) != DeviceStatus.Up:
            return True

        if raiseShieldsAfterPhasers is True:
            requiredEnergy: float = phaserPower + HIGH_SPEED_SHIELD_CONTROL_ENERGY
            if self._gameState.energy < requiredEnergy:
                self._soundMachine.playSound(soundType=SoundType.UnableToComply)
                self._messageConsole.displayMessage(
                    'Insufficient energy for high-speed shield control; cannot fire phasers through shields.',
                    messageType=ConsoleMessageType.Warning,
                )
                return False
            self._gameState.energy -= HIGH_SPEED_SHIELD_CONTROL_ENERGY
            self._messageConsole.displayMessage(
                f'High-speed shield control activated ({HIGH_SPEED_SHIELD_CONTROL_ENERGY:.0f} units).'
            )
        else:
            self._devices.setDeviceStatus(deviceType=DeviceType.Shields, deviceStatus=DeviceStatus.Down)
            self._messageConsole.displayMessage('Shields lowered for Phaser fire.')

        return True

    def _didPhasersOverheat(self, quadrant: Quadrant, phaserPower: float) -> bool:
        """
        Checks for SST2K Phaser overheat when firing high power, damaging Phasers
        and aborting the volley if overheat occurs.
        """
        overheated:     bool  = False
        overheatDamage: float = self._intelligence.computePhaserOverheatDamage(
            phaserPower=phaserPower,
            playerType=self._gameState.playerType
        )
        if overheatDamage > 0.0:
            overheated = True
            self._devices.incrementDeviceDamage(deviceType=DeviceType.Phasers, extraDamage=overheatDamage)
            self._messageConsole.displayMessage(
                'Weapons officer Sulu- Phasers overheated, sir.',
                messageType=ConsoleMessageType.Warning
            )
            self._soundMachine.playSound(soundType=SoundType.UnableToComply)
            if self._volleyCompleteCallback is not None:
                self._volleyCompleteCallback(quadrant)

        return overheated

    def _placePhaserBolt(self, enterprise: Enterprise, enemy: Enemy):

        self._pointAtTarget(shooter=enterprise, target=enemy, rotationAngle=Enterprise.ROTATION_ANGLE)

        start: ArcadePoint = ArcadePoint(x=enterprise.center_x, y=enterprise.center_y)
        end:   ArcadePoint = ArcadePoint(x=enemy.center_x, y=enemy.center_y)
        centerPoint: ArcadePoint = self._computer.computeCenterPoint(start=start, end=end)

        phaserBolt: PhaserBolt = PhaserBolt(textureList=self._phaserFireTextures)

        phaserBolt.center_x = centerPoint.x
        phaserBolt.center_y = centerPoint.y

        self._pointAtTarget(shooter=phaserBolt, target=enterprise, rotationAngle=180)

        self._phaserBolts.append(phaserBolt)

    def _loadFirePhaserTextures(self) -> TextureList:

        nColumns:  int = 3
        tileCount: int = 17
        spriteWidth:  int = 231
        spriteHeight: int = 134
        bareFileName: str = f'PhaserSpriteSheet.png'
        fqFileName:   str = LocateResources.getImagePath(bareFileName=bareFileName)

        # textureList: TextureList = cast(TextureList, load_spritesheet(fqFileName, spriteWidth, spriteHeight, nColumns, tileCount))

        sheet: SpriteSheet = SpriteSheet(fqFileName)
        textureList = sheet.get_texture_grid(
            size=(spriteWidth, spriteHeight),
            columns=nColumns,
            count=tileCount
        )

        return TextureList(textureList)

    def _damageEnemy(self, enemy: Enemy, enterpriseCoordinates: Coordinates, phaserPower: float) -> float:
        """
        Appropriately apply Phaser damage to this agitator and return the
        Phaser power allocated to it so firePhasers() can deduct it from the
        volley's remainingPower budget.
        Args:
            enemy:      The subversive who is trying to demolish us
            enterpriseCoordinates:  Where the patriot is in the quadrant
            phaserPower:    How much to "jack" up the insurgent

        Returns:  The Phaser power expended on this enemy
        """

        gameEngine: GameEngine = self._gameEngine

        distance:   float = self._computer.computeQuadrantDistance(startSector=enterpriseCoordinates, endSector=enemy.gameCoordinates)
        hit:        float = gameEngine.doPhasers(distance=distance, enemyPower=enemy.power, powerAmount=phaserPower)
        enemyDrain: float = gameEngine.hitThem(distance=distance, hit=hit, enemyPower=enemy.power)

        enemy.power -= enemyDrain

        msg: str = f'Unit hit {enemyDrain:.2f} on {enemy.gameCoordinates} available: {enemy.power:.2f}'
        self._messageConsole.displayMessage(msg)
        self.logger.info(msg)

        return hit

    def _killEnemy(self, enemy: Enemy):
        """
        Remove enemy from board and update the game engine
        Args:
            enemy:  The "whacked" bad dude
        """

        deadMsg: str = f'Enemy at {enemy.gameCoordinates} destroyed'

        self._messageConsole.displayMessage(deadMsg)
        self.logger.info(deadMsg)
        enemy.power = 0.0
        self._gameEngine.decrementEnemyCount(enemy=enemy)

        sprite: Sprite = cast(Sprite, enemy)
        sprite.remove_from_sprite_lists()
