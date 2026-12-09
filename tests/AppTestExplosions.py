
"""
Used to test sprites that used a time based tiled image sheet to display themselves
"""

"""
Force pyglet's native NSApp.run() loop (CocoaAlternateEventLoop) before importing
arcade so Cmd-Tab / Alt-Tab restores window focus on Apple Silicon Macs. Pyglet 2.1.19
only auto-enables this for M1 chips ("M1" in get_chip_model()), leaving M2+ Macs on
the legacy manual polling loop.

TODO: Remove once upstream pyglet enables osx_alt_loop for all Apple Silicon Macs.
"""
from pyglet import options as pygletOptions

pygletOptions.osx_alt_loop = True

from arcade import SectionManager
from arcade import SpriteList
from arcade import Text
from arcade import View
from arcade import color
from arcade import Window
from arcade import draw_line
from arcade import draw_text
from arcade.types import RGBOrA255

from arcade import set_background_color

from arcade import run as arcadeRun
from arcade import key as arcadeKey
from arcade import exit as arcadeExit

from arcade.color import WHITE

from pytrek.Constants import COMMAND_SECTION_HEIGHT
from pytrek.Constants import CONSOLE_SECTION_HEIGHT
from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import SCREEN_WIDTH

from pytrek.engine.ArcadePoint import ArcadePoint

from pytrek.gui.gamepieces.base.BaseTorpedoExplosion import TextureList
from pytrek.gui.gamepieces.PhaserBolt import PhaserBolt
from pytrek.gui.gamepieces.PhotonTorpedoExplosion import PhotonTorpedoExplosion

from pytrek.gui.gamepieces.commander.CommanderTorpedoExplosion import CommanderTorpedoExplosion
from pytrek.gui.gamepieces.klingon.KlingonTorpedoExplosion import KlingonTorpedoExplosion
from pytrek.gui.gamepieces.supercommander.SuperCommanderTorpedoExplosion import SuperCommanderTorpedoExplosion
from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.MessageConsoleSection import MessageConsoleSection

from pytrek.mediators.CommanderTorpedoMediator import CommanderTorpedoMediator
from pytrek.mediators.EnterprisePhaserMediator import EnterprisePhaserMediator
from pytrek.mediators.EnterpriseTorpedoMediator import EnterpriseTorpedoMediator
from pytrek.mediators.KlingonTorpedoMediator import KlingonTorpedoMediator
from pytrek.mediators.SuperCommanderTorpedoMediator import SuperCommanderTorpedoMediator

from tests.ProjectTestBase import ProjectTestBase

SCREEN_TITLE:    str = 'Test Sprite Sheet'
EXPLOSION_TITLE: str = 'Explosions'
#
# New Constants
#
TITLE_X: int = SCREEN_WIDTH // 2 - 32
TITLE_Y: int = SCREEN_HEIGHT - 32

LINE_Y:       int = TITLE_Y - 10
LINE_START_X: int = 32
LINE_END_X:  int = SCREEN_WIDTH - 32

LEFT_X:   int = 125
OFFSET_Y: int = TITLE_Y - 96
INC_Y:    int = 150

TITLE_TORPEDO_X_OFFSET: int = 80
TITLE_TORPEDO_Y_OFFSET: int = 48

HELP_LINE_Y_OFFSET: int = 150
HELP_TEXT_X_OFFSET: int = 50
HELP_TEXT_Y_OFFSET: int = 32

"""
Typed as RGBOrA255 rather than Color because PyCharm's type checker does not
recognize arcade.types.Color as matching tuple[int, int, int] | tuple[int, int, int, int].
"""
HELP_TEXT_COLOR: RGBOrA255 = WHITE
ETX_COLOR:       RGBOrA255 = color.WHITE


class AppTestExplosions(View):
    """
    """

    def __init__(self):

        super().__init__()

        self.sectionManager: SectionManager = SectionManager(self)

        set_background_color(color.BLACK)

        self._messageConsole:   MessageConsoleSection = MessageConsoleSection(left=0,
                                                                              bottom=COMMAND_SECTION_HEIGHT,
                                                                              height=CONSOLE_SECTION_HEIGHT,
                                                                              width=SCREEN_WIDTH,
                                                                              accept_keyboard_keys=False
                                                                              )
        self._messageConsoleProxy: MessageConsoleProxy = MessageConsoleProxy()
        self._messageConsoleProxy.console = self._messageConsole

        self._sprites:     SpriteList = SpriteList()

        em:  EnterpriseTorpedoMediator     = EnterpriseTorpedoMediator()
        km:  KlingonTorpedoMediator        = KlingonTorpedoMediator()
        cm:  CommanderTorpedoMediator      = CommanderTorpedoMediator()
        sm:  SuperCommanderTorpedoMediator = SuperCommanderTorpedoMediator()
        epm: EnterprisePhaserMediator      = EnterprisePhaserMediator()

        self._enterpriseTorpedoExplosionTextures:     TextureList = em.torpedoExplosionTextures
        self._klingonTorpedoExplosionTextures:        TextureList = km.torpedoExplosionTextures
        self._commanderTorpedoExplosionTextures:      TextureList = cm.torpedoExplosionTextures
        self._superCommanderTorpedoExplosionTextures: TextureList = sm.torpedoExplosionTextures
        self._phaserFireTextures:                     TextureList = epm.phaserFireTextures()

        self._titleText: Text = Text(
            text=EXPLOSION_TITLE,
            x=TITLE_X,
            y=TITLE_Y,
            color=ETX_COLOR,
            font_size=16
        )
        self._ktxPoint:        ArcadePoint = ArcadePoint(x=LEFT_X, y=OFFSET_Y)
        self._ctxPoint:        ArcadePoint = ArcadePoint(x=self._ktxPoint.x + LEFT_X * 2, y=OFFSET_Y)
        self._stxPoint:        ArcadePoint = ArcadePoint(x=self._ctxPoint.x + LEFT_X * 2, y=OFFSET_Y)
        self._etxPoint:        ArcadePoint = ArcadePoint(x=LEFT_X, y=self._ktxPoint.y - INC_Y)
        self._phaserFirePoint: ArcadePoint = ArcadePoint(x=self._stxPoint.x, y=self._stxPoint.y - INC_Y)

        self._helpText: Text

        self._setup()

    @property
    def klingonTorpedoExplosionPoint(self) -> ArcadePoint:
        return self._ktxPoint

    @property
    def commanderTorpedoExplosionPoint(self) -> ArcadePoint:
        return self._ctxPoint

    @property
    def superCommanderTorpedoExplosionPoint(self) -> ArcadePoint:
        return self._stxPoint

    @property
    def enterpriseTorpedoExplosionPoint(self) -> ArcadePoint:
        return self._etxPoint

    @property
    def phaserFirePoint(self) -> ArcadePoint:
        return self._phaserFirePoint

    def on_draw(self):
        """
        Render the screen.
        """
        self.clear()

        self._titleText.draw()
        draw_line(start_x=LINE_START_X, start_y=LINE_Y, end_x=LINE_END_X, end_y=LINE_Y, color=WHITE, line_width=2)

        self._drawPhaserFireTitle()
        self._sprites.draw()
        self._drawEnterpriseTorpedoExplosionTitle()
        self._drawKlingonTorpedoExplosionTitle()
        self._drawCommanderTorpedoExplosionTitle()
        self._drawSuperCommanderTorpedoExplosionTitle()

        self._drawHelpText()

    def on_update(self, delta_time: float):
        """
        All the logic to move, and the game logic goes here.
        Normally, you'll call update() on the sprite lists that
        need it.
        """
        self._sprites.update(delta_time=delta_time)

    def on_key_release(self, releasedKey: int, key_modifiers: int):
        """
        Called whenever the user releases a previously pressed key.
        """
        if releasedKey == arcadeKey.Q:
            arcadeExit()

        elif releasedKey == arcadeKey.A:
            self._setup(initial=False)

    def _setup(self, initial: bool = True):
        """
        Set up the game here. Call this function to restart the game.
        """
        enterpriseTorpedoExplosion:     PhotonTorpedoExplosion         = self._getEnterpriseTorpedoExplosion()
        klingonTorpedoExplosion:        KlingonTorpedoExplosion        = self._getKlingonTorpedoExplosion()
        commanderTorpedoExplosion:      CommanderTorpedoExplosion      = self._getCommanderTorpedoExplosion()
        superCommanderTorpedoExplosion: SuperCommanderTorpedoExplosion = self._getSuperCommanderTorpedoExplosion()
        phaserFire:                     PhaserBolt                     = self._getPhaserFire()

        self._sprites.append(enterpriseTorpedoExplosion)
        self._sprites.append(klingonTorpedoExplosion)
        self._sprites.append(commanderTorpedoExplosion)
        self._sprites.append(superCommanderTorpedoExplosion)
        self._sprites.append(phaserFire)

        if initial:
            y: float = self.enterpriseTorpedoExplosionPoint.y - HELP_LINE_Y_OFFSET
            y = y - HELP_TEXT_Y_OFFSET

            # noinspection SpellCheckingInspection
            self._helpText = Text(
                text="A - 'A'gain    Q - 'Q'uit",
                x=HELP_TEXT_X_OFFSET,
                y=y,
                color=HELP_TEXT_COLOR
            )

            self.sectionManager.add_section(self._messageConsole)

    def _getEnterpriseTorpedoExplosion(self) -> PhotonTorpedoExplosion:

        explosion: PhotonTorpedoExplosion = PhotonTorpedoExplosion(textureList=self._enterpriseTorpedoExplosionTextures)

        etxPoint: ArcadePoint = self.enterpriseTorpedoExplosionPoint
        explosion.center_x = etxPoint.x
        explosion.center_y = etxPoint.y

        return explosion

    def _getKlingonTorpedoExplosion(self) -> KlingonTorpedoExplosion:

        explosion: KlingonTorpedoExplosion = KlingonTorpedoExplosion(textureList=self._klingonTorpedoExplosionTextures)

        ktxPoint: ArcadePoint = self.klingonTorpedoExplosionPoint

        explosion.center_x = ktxPoint.x
        explosion.center_y = ktxPoint.y

        return explosion

    def _getCommanderTorpedoExplosion(self) -> CommanderTorpedoExplosion:

        explosion: CommanderTorpedoExplosion = CommanderTorpedoExplosion(textureList=self._commanderTorpedoExplosionTextures)

        ctxPoint: ArcadePoint = self.commanderTorpedoExplosionPoint

        explosion.center_x = ctxPoint.x
        explosion.center_y = ctxPoint.y

        return explosion

    def _getSuperCommanderTorpedoExplosion(self) -> SuperCommanderTorpedoExplosion:

        explosion: SuperCommanderTorpedoExplosion = SuperCommanderTorpedoExplosion(textureList=self._superCommanderTorpedoExplosionTextures)

        stxPoint: ArcadePoint = self.superCommanderTorpedoExplosionPoint
        explosion.center_x = stxPoint.x
        explosion.center_y = stxPoint.y

        return explosion

    def _getPhaserFire(self) -> PhaserBolt:

        phaserFire: PhaserBolt = PhaserBolt(textureList=self._phaserFireTextures)

        arcadePoint: ArcadePoint = self.phaserFirePoint

        phaserFire.center_x = arcadePoint.x
        phaserFire.center_y = arcadePoint.y

        return phaserFire

    def _drawEnterpriseTorpedoExplosionTitle(self):

        etxPoint: ArcadePoint = self.enterpriseTorpedoExplosionPoint
        msg:      str         = 'Enterprise Torpedo'

        draw_text(msg, etxPoint.x - TITLE_TORPEDO_X_OFFSET, etxPoint.y - TITLE_TORPEDO_Y_OFFSET, color=ETX_COLOR)

    def _drawKlingonTorpedoExplosionTitle(self):

        ktxPoint: ArcadePoint = self.klingonTorpedoExplosionPoint
        msg:      str         = 'Klingon Torpedo'

        draw_text(msg, ktxPoint.x - TITLE_TORPEDO_X_OFFSET, ktxPoint.y - TITLE_TORPEDO_Y_OFFSET, color=ETX_COLOR)

    def _drawCommanderTorpedoExplosionTitle(self):

        ctxPoint: ArcadePoint = self.commanderTorpedoExplosionPoint
        msg:      str         = 'Commander Torpedo'

        draw_text(msg, ctxPoint.x - TITLE_TORPEDO_X_OFFSET, ctxPoint.y - TITLE_TORPEDO_Y_OFFSET, color=ETX_COLOR)

    def _drawSuperCommanderTorpedoExplosionTitle(self):

        stxPoint: ArcadePoint = self.superCommanderTorpedoExplosionPoint
        msg:      str         = 'Super Commander Torpedo'

        draw_text(msg, stxPoint.x - TITLE_TORPEDO_X_OFFSET, stxPoint.y - TITLE_TORPEDO_Y_OFFSET, color=ETX_COLOR)

    def _drawPhaserFireTitle(self):

        pfPoint: ArcadePoint = self.phaserFirePoint
        msg: str = 'Phaser Fire Effect'
        draw_text(msg, pfPoint.x - 80, pfPoint.y - TITLE_TORPEDO_Y_OFFSET, color=ETX_COLOR)

    def _drawHelpText(self):

        y: float = self.enterpriseTorpedoExplosionPoint.y - HELP_LINE_Y_OFFSET

        draw_line(start_x=LINE_START_X, start_y=y, end_x=LINE_END_X, end_y=y, color=WHITE, line_width=2)

        self._helpText.draw()

def main():
    """
    Main method
    """
    ProjectTestBase.setUpLogging()

    arcadeWindow: Window = Window(title=SCREEN_TITLE, width=SCREEN_WIDTH, height=SCREEN_HEIGHT)
    arcadeWindow.background_color = color.BLACK
    arcadeWindow.clear()

    testView: AppTestExplosions = AppTestExplosions()
    arcadeWindow.show_view(testView)

    arcadeRun()


if __name__ == '__main__':
    main()
