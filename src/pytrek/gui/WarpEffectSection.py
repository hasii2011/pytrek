
from typing import Tuple
from typing import Optional

from logging import Logger
from logging import getLogger

from pyglet.media import Player

from arcade import color
from arcade import Text

from arcade import SpriteSheet
from arcade import set_background_color

from arcade.particles import Emitter
from arcade.particles import make_interval_emitter

from pytrek.LocateResources import LocateResources

from pytrek.SoundMachine import SoundMachine
from pytrek.SoundMachine import SoundType

from pytrek.gui.Common import dimBackgroundForView

from pytrek.gui.UITypes import TextureList

from pytrek.gui.BaseSection import BaseSection

PARTICLE_SPEED_FAST:           float = 2.0
DEFAULT_EMIT_INTERVAL:         float = 0.003
DEFAULT_EMIT_DURATION:         float = 0.8
DEFAULT_SCALE:                 float = 1.0
DEFAULT_PARTICLE_LIFETIME_MIN: float = 1.5
DEFAULT_PARTICLE_LIFETIME_MAX: float = 2.1
WARP_SOUND_SPEED:              float = 2.5

DEFAULT_ALPHA: int = 32


class WarpEffectSection(BaseSection):
    """
    ### Synopsis of `WarpEffectSection`

    The `WarpEffectSection` class (inheriting from `BaseSection`) is responsible for managing the visual and auditory
    particle animation sequence shown when the ship is warping to another quadrant.

    Functionality:

    1. State & Screen Initialization**:
       - Configured as a full-screen modal section (`modal=True`) that starts disabled (`enabled=False`).
       - Clears the viewport to a solid black background when active.

    2. Visual Particle Animation:
       - Uses Arcade's particle engine (`arcade.particles.Emitter`) to create an explosion of stars radiating
       outwards from the center of the screen.
       - Loads and slices random star textures from `WarpEffectSpriteSheet.png` using the `SpriteSheet` class.
       - Restarts the animation lifecycle via a custom `setup()` method that generates a new interval-based emitter.
       - Displays a pale gold diagnostic label at the bottom left showing the active star count (e.g., `'Warping: 150'`).
       - Declares `isEffectComplete()` to determine when all particles have faded out and can be reaped.

    3. Sound Effects:
       - Integrates with the `SoundMachine` singleton to play the warping sound effect (`SoundType.Warp`) as soon as
       the first update cycle (`on_update`) is triggered.
    """
    def __init__(self, width: int, height: int):
        self.logger: Logger = getLogger(__name__)

        super().__init__(left=0, bottom=0, width=width, height=height, modal=True, enabled=False)

        self._soundMachine:       SoundMachine        = SoundMachine()
        self._centerPosition:     Tuple[float, float] = (width / 2, height / 2)
        self._warpEffectTextures: TextureList         = self._loadWarpEffectTextures()

        self._warpingText: Text = Text(
            text='Warping: ',
            x=10,
            y=30,
            font_size=12,
            color=color.PALE_GOLD,
        )

        self._emitter: Optional[Emitter] = None
        self._media:   Optional[Player]  = None

        self._playing: bool = False

        set_background_color(color.BLACK)

    def setup(self):
        """
        Call this to restart the emitter
        """
        self._emitter = self._createWarpEffectEmitter()
        self._playing = False
        self._media   = None

    def isEffectComplete(self) -> bool:
        complete: bool = True
        if self._emitter:
            complete = self._emitter.can_reap()
        return complete

    def on_draw(self):
        """
        Render the screen.
        """
        dimBackgroundForView(windowWidth=self.window.width, windowHeight=self.window.height)

        if self._emitter:
            self._emitter.draw()
            if not self.isEffectComplete():
                warpingStr: str = f'Warping: {self._emitter.get_count()}'
                if self._warpingText.text != warpingStr:
                    self._warpingText.text = warpingStr
                self._warpingText.draw()
        self.drawDebug()

    def on_update(self, delta_time: float):
        """
        """
        if self._emitter:
            self._emitter.update()
            if not self._playing:
                self._media = self._soundMachine.playSound(SoundType.Warp, speed=WARP_SOUND_SPEED)
                self._playing = True
            if self._emitter.can_reap():
                if self._media:
                    self._soundMachine.stopSound(self._media)
                    self._media = None

    def _createWarpEffectEmitter(self) -> Emitter:
        """
        Random particle textures
        """
        texture0 = self._warpEffectTextures[0]
        texture2 = self._warpEffectTextures[2]

        # 3.3.3 way to create a continuous emitter
        e: Emitter = make_interval_emitter(
            center_xy=self._centerPosition,
            filenames_and_textures=[texture0, texture2],
            # filenames_and_textures=self._warpEffectTextures,
            emit_interval=DEFAULT_EMIT_INTERVAL,
            emit_duration=DEFAULT_EMIT_DURATION,
            particle_speed=PARTICLE_SPEED_FAST,
            particle_lifetime_min=DEFAULT_PARTICLE_LIFETIME_MIN,
            particle_lifetime_max=DEFAULT_PARTICLE_LIFETIME_MAX
        )

        return e

    def _loadWarpEffectTextures(self) -> TextureList:

        nColumns:     int = 4
        tileCount:    int = 4
        spriteWidth:  int = 32
        spriteHeight: int = 32
        bareFileName: str = f'WarpEffectSpriteSheet.png'
        fqFileName:   str = LocateResources.getImagePath(bareFileName=bareFileName)

        sheet: SpriteSheet = SpriteSheet(fqFileName)
        textures = sheet.get_texture_grid(
            size=(spriteWidth, spriteHeight),
            columns=nColumns,
            count=tileCount
        )

        return TextureList(textures)
