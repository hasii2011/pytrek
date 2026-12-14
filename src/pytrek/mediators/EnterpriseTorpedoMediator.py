
from typing import List
from typing import cast
from typing import Callable
from typing import Optional

from logging import Logger
from logging import getLogger

from arcade import Sprite
from arcade import SpriteList
from arcade import SpriteSheet
from arcade import check_for_collision_with_list

from pytrek.SoundMachine import SoundMachine
from pytrek.SoundMachine import SoundType

from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.devices.DeviceType import DeviceType

from pytrek.gui.ConsoleMessageType import ConsoleMessageType
from pytrek.gui.gamepieces.base.BaseTorpedoExplosion import TextureList

from pytrek.gui.gamepieces.base.BaseEnemyTorpedo import BaseEnemyTorpedo
from pytrek.gui.gamepieces.Enterprise import Enterprise
from pytrek.gui.gamepieces.PhotonTorpedoExplosion import PhotonTorpedoExplosion
from pytrek.gui.gamepieces.GamePieceTypes import Enemies
from pytrek.gui.gamepieces.GamePieceTypes import Enemy
from pytrek.gui.gamepieces.PhotonTorpedo import PhotonTorpedo
from pytrek.gui.gamepieces.PhotonTorpedoMiss import PhotonTorpedoMiss

from pytrek.mediators.base.BaseMediator import LineOfSightResponse
from pytrek.mediators.base.MissesMediator import MissesMediator
from pytrek.mediators.base.MissesMediator import Misses
from pytrek.mediators.base.MissesMediator import Torpedoes

from pytrek.LocateResources import LocateResources

from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.engine.ShipCondition import ShipCondition

from pytrek.model.Quadrant import Quadrant

from pytrek.settings.TorpedoSpeeds import TorpedoSpeeds

TorpedoVolleyCompleteCallback = Callable[[Quadrant], None]


class EnterpriseTorpedoMediator(MissesMediator):
    """
    Handles photon torpedo firing, damage resolution, line-of-sight checks,
    and visual explosion animations for the USS Enterprise's torpedo systems.

    This mediator:
    - Preloads and manages photon torpedo explosion sprite sheets and textures.
    - Manages the lifecycles of active torpedo sprites, explosion animations, and miss markers.
    - Resolves multi-target torpedo firing sequences against all enemies in the current quadrant.
    - Assesses line-of-sight obstructions (e.g., planets, star-bases)
    - Applies hit calculations to damage or destroy targets and updates remaining enemy counts.
    """
    def __init__(self, volleyCompleteCallback: Optional[TorpedoVolleyCompleteCallback] = None):

        self.logger:        Logger        = getLogger(__name__)
        self._soundMachine: SoundMachine  = SoundMachine()
        self._devices:      DeviceManager = DeviceManager()
        super().__init__()

        self._volleyCompleteCallback: Optional[TorpedoVolleyCompleteCallback] = volleyCompleteCallback

        self._torpedoes:  SpriteList = SpriteList()
        self._misses:     SpriteList = SpriteList()
        self._explosions: SpriteList = SpriteList()

        self._torpedoExplosionTextures: TextureList = self._loadPhotonTorpedoExplosions()

    @property
    def torpedoExplosionTextures(self) -> TextureList:
        return self._torpedoExplosionTextures

    def draw(self):
        self._torpedoes.draw()
        self._explosions.draw()
        self._misses.draw()

    def clear(self):
        """
        Clears all active Enterprise torpedoes, misses, and explosions
        when leaving a quadrant.
        """
        self._torpedoes.clear()
        self._misses.clear()
        self._explosions.clear()

    def update(self, quadrant: Quadrant):
        hadActiveEffects: bool = len(self._torpedoes) > 0 or len(self._explosions) > 0
        self._torpedoes.update()
        self._explosions.update()
        self._handleTorpedoHits(quadrant=quadrant)
        self._handleTorpedoMisses(quadrant=quadrant)
        self._handleMissRemoval(quadrant, cast(Misses, self._misses))   # noqa

        if hadActiveEffects is True and len(self._torpedoes) == 0 and len(self._explosions) == 0:
            self._notifyVolleyComplete(quadrant=quadrant)

    def fireEnterpriseTorpedoesAtKlingons(self, quadrant: Quadrant):

        if self._gameState.torpedoCount <= 0:
            self._soundMachine.playSound(SoundType.UnableToComply)
            self._messageConsole.displayMessage("You are out of photon torpedoes!!")
            return  # Take a shortcut out of here

        self._messageConsole.displayMessage("Firing Torpedoes!!")

        enterprise:  Enterprise = quadrant.enterprise

        enemies: Enemies = Enemies([])
        enemies.extend(quadrant.klingons)
        enemies.extend(quadrant.commanders)
        enemies.extend(quadrant.superCommanders)

        numberOfEnemies: int = len(enemies)
        if numberOfEnemies == 0:
            self._messageConsole.displayMessage("Don't waste torpedoes.  Nothing to fire at")
            self._soundMachine.playSound(SoundType.Inaccurate)
        else:
            startingPoint: ArcadePoint = ArcadePoint(x=enterprise.center_x, y=enterprise.center_y)
            #
            #  Only fire as many torpedoes as we have available
            #  TODO:  Fire only 'N' torpedoes at randomly selected enemies
            #
            misfiredOnLaunch: bool = False
            for enemy in enemies:
                if self._gameState.torpedoCount <= 0:
                    self._soundMachine.playSound(SoundType.UnableToComply)
                    self._messageConsole.displayMessage('You are out of photon torpedoes!!')
                    break

                endPoint: ArcadePoint = ArcadePoint(x=enemy.center_x, y=enemy.center_y)

                clearLineOfSight: LineOfSightResponse = self._doWeHaveLineOfSight(quadrant, startingPoint, endPoint)
                if clearLineOfSight.answer is True:
                    self._pointAtEnemy(enterprise=enterprise, enemy=enemy)
                    if self._gameState.shipCondition != ShipCondition.Docked:
                        self._gameState.torpedoCount -= 1
                    if self._intelligence.didTorpedoMisfire() is True:
                        self._messageConsole.displayMessage(f'Torpedo pointed at {enemy} misfired')
                        self._soundMachine.playSound(SoundType.PhotonTorpedoMisfire)
                        misfiredOnLaunch = True
                        if self._didMisfireDamagePhotonTubes() is True:
                            break
                    else:
                        self._fireTorpedo(enterprise=enterprise, enemy=enemy)
                        self._soundMachine.playSound(SoundType.PhotonTorpedoFired)
                else:
                    msg: str = (
                        f'Cannot fire at {enemy.id} '
                        f'because a {clearLineOfSight.obstacle.id} is in the way'
                    )
                    self._messageConsole.displayMessage(message=msg)
                    self.logger.info(msg)

            if misfiredOnLaunch is True and len(self._torpedoes) == 0:
                self._notifyVolleyComplete(quadrant=quadrant)

    def _notifyVolleyComplete(self, quadrant: Quadrant):
        quadrant.enterprise.angle = 0
        if self._volleyCompleteCallback is not None:
            self._volleyCompleteCallback(quadrant)

    def _didMisfireDamagePhotonTubes(self) -> bool:
        """
        Applies SST2K 20% photon-tube damage check on torpedo misfire.

        Returns:
            True if PhotonTubes were damaged, else False
        """
        tubesDamaged:  bool  = False
        misfireDamage: float = self._intelligence.computeTorpedoMisfireDamage(playerType=self._gameState.playerType)
        if misfireDamage > 0.0:
            tubesDamaged = True
            self._devices.incrementDeviceDamage(deviceType=DeviceType.PhotonTubes, extraDamage=misfireDamage)
            self._messageConsole.displayMessage(
                '***Photon tubes damaged by torpedo misfire.',
                messageType=ConsoleMessageType.Warning
            )

        return tubesDamaged

    def _handleTorpedoHits(self, quadrant: Quadrant):

        if len(self._torpedoes) == 0:
            return

        enemies: Enemies = Enemies([])

        enemies.extend(quadrant.klingons)
        enemies.extend(quadrant.commanders)
        enemies.extend(quadrant.superCommanders)

        enemyKilled: bool       = False
        enterprise:  Enterprise = quadrant.enterprise
        for badGuy in enemies:
            enemy: Enemy = badGuy
            if enemy.power > 0:
                expendedTorpedoes: List[Sprite] = check_for_collision_with_list(sprite=enemy, sprite_list=self._torpedoes)

                for sprite in expendedTorpedoes:
                    killerTorpedo: PhotonTorpedo = cast(PhotonTorpedo, sprite)
                    self.logger.info(f'{killerTorpedo.id} hit')

                    self.__doExplosion(killerTorpedo)

                    killerTorpedo.remove_from_sprite_lists()

                    if enemy.power > 0:
                        self.__damageOrKillEnemy(enterprise, enemy)
                        if enemy.power <= 0:
                            enemyKilled = True

        if enemyKilled is True:
            quadrant.removeDeadEnemies()

    def _handleTorpedoMisses(self, quadrant: Quadrant):

        torpedoDuds: List[BaseEnemyTorpedo] = self._findTorpedoMisses(cast(Torpedoes, self._torpedoes))     # noqa

        for baseTorpedo in torpedoDuds:
            torpedoDud: PhotonTorpedo = cast(PhotonTorpedo, baseTorpedo)    # noqa
            self._messageConsole.displayMessage(f'{torpedoDud.id} missed {torpedoDud.firedAt} !!!!')

            miss: PhotonTorpedoMiss = PhotonTorpedoMiss(placedTime=self._gameEngine.gameClock)
            self._placeMiss(quadrant=quadrant, torpedoDud=torpedoDud, miss=miss)
            self._soundMachine.playSound(SoundType.PhotonTorpedoMisfire)
            self._misses.append(miss)

            torpedoDud.remove_from_sprite_lists()

    def _pointAtEnemy(self, enemy: Enemy, enterprise: Enterprise):

        self._pointAtTarget(shooter=enterprise, target=enemy, rotationAngle=Enterprise.ROTATION_ANGLE)
        self._messageConsole.displayMessage(f'Enterprise firing on course {enterprise.angle:.2f}')

    def _fireTorpedo(self, enterprise: Enterprise, enemy: Enemy):

        enterprisePoint: ArcadePoint = ArcadePoint(x=enterprise.center_x, y=enterprise.center_y)
        klingonPoint:    ArcadePoint = ArcadePoint(x=enemy.center_x, y=enemy.center_y)

        speeds: TorpedoSpeeds      = self._intelligence.getTorpedoSpeeds(playerType=self._gameState.playerType)
        torpedo: PhotonTorpedo = PhotonTorpedo(speed=speeds.enterprise)

        torpedo.center_x = enterprisePoint.x
        torpedo.center_y = enterprisePoint.y
        torpedo.angle    = torpedo.computeSpriteAngle(currentPoint=enterprisePoint, destinationPoint=klingonPoint)
        torpedo.inMotion = True
        torpedo.firedAt  = enemy.id
        torpedo.destinationPoint = klingonPoint

        self._torpedoes.append(torpedo)
        self._messageConsole.displayMessage(f'Enterprise fire from: {enterprise.gameCoordinates} at Klingon {enemy.id}')

    def _loadPhotonTorpedoExplosions(self) -> TextureList:
        """
        Cache the torpedo explosion textures

        Returns:  The texture list
        """
        nColumns:  int = 8
        tileCount: int = 21
        spriteWidth:  int = 128
        spriteHeight: int = 128
        bareFileName: str = f'PhotonTorpedoExplosionSpriteSheet.png'
        fqFileName:   str = LocateResources.getImagePath(bareFileName=bareFileName)

        sheet: SpriteSheet = SpriteSheet(fqFileName)

        explosions = sheet.get_texture_grid(
            size=(spriteWidth, spriteHeight),
            columns=nColumns,
            count=tileCount
        )

        return TextureList(explosions)

    def _doWeHaveLineOfSight(self, quadrant: Quadrant, startingPoint: ArcadePoint, endPoint: ArcadePoint) -> LineOfSightResponse:
        """
        Check to see if a planet or a StarBase prevents
        the Enterprise from shooting at the enemy

        Args:
            startingPoint:

        Returns:  `True` if no obstructions, else `False`
        """
        obstacles: SpriteList = SpriteList()
        if quadrant.hasPlanet:
            obstacles.append(quadrant.planet)
        if quadrant.hasStarBase:
            obstacles.append(quadrant.starBase)

        results: LineOfSightResponse = self._hasLineOfSight(startingPoint=startingPoint, endPoint=endPoint, obstacles=obstacles)

        self.logger.info(f'{results=}')
        return results

    def __doExplosion(self, killerTorpedo: PhotonTorpedo):

        explosion: PhotonTorpedoExplosion = PhotonTorpedoExplosion(textureList=self._torpedoExplosionTextures)
        explosion.center_x = killerTorpedo.center_x
        explosion.center_y = killerTorpedo.center_y

        self._explosions.append(explosion)

        self._soundMachine.playSound(SoundType.PhotonTorpedoExploded)

    def __damageOrKillEnemy(self, enterprise: Enterprise, enemy: Enemy):

        kHit: float = self._gameEngine.computeHitValueOnKlingon(enterprisePosition=enterprise.gameCoordinates,
                                                                klingonPosition=enemy.gameCoordinates,
                                                                klingonPower=enemy.power)
        enemy.power -= kHit
        self._messageConsole.displayMessage(f'{enemy.id} took hit: {kHit:.2f}  remaining: {enemy.power:.2f}')
        if enemy.power <= 0:
            self._messageConsole.displayMessage(f'{enemy.id} destroyed')
            enemy.power = 0
            enemy.remove_from_sprite_lists()

            self._decrementAppropriateEnemyCount(enemy)

    def _decrementAppropriateEnemyCount(self, enemy: Enemy):
        self._gameEngine.decrementEnemyCount(enemy=enemy)
