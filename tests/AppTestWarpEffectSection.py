
"""
Force pyglet's native NSApp.run() loop (CocoaAlternateEventLoop) before importing
arcade so Cmd-Tab / Alt-Tab restores window focus on Apple Silicon Macs. Pyglet 2.1.19
only auto-enables this for M1 chips ("M1" in get_chip_model()), leaving M2+ Macs on
the legacy manual polling loop.

TODO: Remove once upstream pyglet enables osx_alt_loop for all Apple Silicon Macs.
"""
from pyglet import options as pygletOptions

pygletOptions.osx_alt_loop = True

from arcade import View
from arcade import Window

from arcade.color import BLACK

from arcade import schedule

from arcade import SectionManager

from arcade import run as arcadeRun

from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import SCREEN_WIDTH

from pytrek.gui.WarpEffectSection import WarpEffectSection
from tests.DrawTextSection import DrawTextSection

from tests.ProjectTestBase import ProjectTestBase

SCREEN_TITLE: str = 'Test Warp Effect Section'


class TestView(View):
    """
    The test view
    """

    def __init__(self):
        super().__init__()

        self.sectionManager: SectionManager = SectionManager(self)

        self._drawTextSection:   DrawTextSection   = DrawTextSection(enabled=True)
        self._warpEffectSection: WarpEffectSection = WarpEffectSection(width=self.window.width, height=self.window.height)

        self._warpEffectSection.setup()
        self.sectionManager.add_section(self._drawTextSection)
        self.sectionManager.add_section(self._warpEffectSection)

        schedule(function_pointer=self.checkEffectComplete, interval=1.0)

        self._warpEffectSection.enabled = True

    def on_draw(self):
        self.clear()

    def on_show_view(self):
        self.sectionManager.enable()
        from arcade import schedule
        schedule(self.checkEffectComplete, 1.0)

    def on_hide_view(self):
        self.sectionManager.disable()

    def checkEffectComplete(self, _delta_time: float):
        """
        Periodically check if the warp effect is finished
        """
        if self._warpEffectSection.isEffectComplete():
            from arcade import unschedule
            print("Warp test effect complete.")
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


if __name__ == "__main__":
    main()
