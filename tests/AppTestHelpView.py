
"""
Force pyglet's native NSApp.run() loop (CocoaAlternateEventLoop) before importing
arcade so Cmd-Tab / Alt-Tab restores window focus on Apple Silicon Macs. Pyglet 2.1.19
only auto-enables this for M1 chips ("M1" in get_chip_model()), leaving M2+ Macs on
the legacy manual polling loop.

TODO: Remove once upstream pyglet enables osx_alt_loop for all Apple Silicon Macs.
"""
from pyglet import options as pygletOptions

pygletOptions.osx_alt_loop = True

from arcade import Window
from arcade import color

from arcade import run as arcadeRun

from pytrek.gui.HelpView import HelpView


from tests.ProjectTestBase import ProjectTestBase

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Test Help View"


def completeCallback():

    import os

    print(f'Help View has been terminated')
    # noinspection PyUnresolvedReferences
    # noinspection PyProtectedMember
    os._exit(0)


def main():

    ProjectTestBase.setUpLogging()

    arcadeWindow: Window = Window(title=SCREEN_TITLE, width=SCREEN_WIDTH, height=SCREEN_HEIGHT)

    arcadeWindow.background_color = color.BLUE_YONDER

    arcadeWindow.clear()

    helpView:  HelpView = HelpView(completeCallback=completeCallback)

    arcadeWindow.show_view(helpView)

    arcadeRun()


if __name__ == "__main__":
    main()
