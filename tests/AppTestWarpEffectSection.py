
"""
Force pyglet's native NSApp.run() loop (CocoaAlternateEventLoop) before importing
arcade so Cmd-Tab / Alt-Tab restores window focus on Apple Silicon Macs. Pyglet 2.1.19
only auto-enables this for M1 chips ("M1" in get_chip_model()), leaving M2+ Macs on
the legacy manual polling loop.

TODO: Remove once upstream pyglet enables osx_alt_loop for all Apple Silicon Macs.
"""
from pyglet import options as pygletOptions

pygletOptions.osx_alt_loop = True

from arcade import Text
from arcade import View
from arcade import Window
from arcade import SectionManager

from arcade.color import BLACK
from arcade.color import WHITE

from arcade.types import RGBOrA255

from arcade import schedule
from arcade import unschedule

from arcade import run as arcadeRun
from arcade import key as arcadeKey
from arcade import exit as arcadeExit

from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import SCREEN_WIDTH

from pytrek.gui.WarpEffectSection import WarpEffectSection
from tests.DrawTextSection import DrawTextSection

from tests.ProjectTestBase import ProjectTestBase

SCREEN_TITLE:               str       = 'Test Warp Effect Section'
WARP_EFFECT_CHECK_INTERVAL: float     = 0.1
HELP_TEXT_X:                int       = 50
HELP_TEXT_Y:                int       = 50
HELP_TEXT_COLOR:            RGBOrA255 = WHITE


class TestView(View):
    """
    The test view
    """

    def __init__(self):
        super().__init__()

        self.sectionManager: SectionManager = SectionManager(self)

        # We want to capture A and Q
        self._drawTextSection:   DrawTextSection   = DrawTextSection(enabled=True, accept_keyboard_keys=False)
        self._warpEffectSection: WarpEffectSection = WarpEffectSection(width=self.window.width, height=self.window.height)

        self._helpText: Text = Text(
            text='A) - \'A\'gain    Q - \'Q\'uit',
            x=HELP_TEXT_X,
            y=HELP_TEXT_Y,
            color=HELP_TEXT_COLOR
        )

        self._warpEffectSection.setup()
        self.sectionManager.add_section(self._drawTextSection)
        self.sectionManager.add_section(self._warpEffectSection)

        schedule(function_pointer=self.checkEffectComplete, interval=WARP_EFFECT_CHECK_INTERVAL)

        self._warpEffectSection.enabled = True

    def on_draw(self):
        self.clear()
        self._helpText.draw()

    def on_show_view(self):
        self.sectionManager.enable()
        schedule(function_pointer=self.checkEffectComplete, interval=WARP_EFFECT_CHECK_INTERVAL)

    def on_hide_view(self):
        self.sectionManager.disable()

    def on_key_release(self, releasedKey: int, key_modifiers: int):
        """
        Called whenever the user releases a previously pressed key.
        """
        if releasedKey == arcadeKey.Q:
            arcadeExit()
        elif releasedKey == arcadeKey.A:
            self._warpEffectSection.setup()
            self._warpEffectSection.enabled = True
            schedule(function_pointer=self.checkEffectComplete, interval=WARP_EFFECT_CHECK_INTERVAL)

    def checkEffectComplete(self, _delta_time: float):
        """
        Periodically check if the warp effect is finished
        """
        if self._warpEffectSection.isEffectComplete():
            print('Warp test effect complete.')
            unschedule(self.checkEffectComplete)
            self._warpEffectSection.enabled = False


def main():

    ProjectTestBase.setUpLogging()

    arcadeWindow: Window = Window(title=SCREEN_TITLE, width=SCREEN_WIDTH, height=SCREEN_HEIGHT)
    arcadeWindow.background_color = BLACK
    arcadeWindow.clear()

    testView: TestView = TestView()
    arcadeWindow.show_view(testView)

    arcadeRun()


if __name__ == '__main__':
    main()
