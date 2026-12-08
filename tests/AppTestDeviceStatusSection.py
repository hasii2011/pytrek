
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
from arcade import View
from arcade import Window
from arcade.color import BLACK

from arcade import run as arcadeRun

from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import SCREEN_WIDTH
from pytrek.engine.devices.DeviceStatus import DeviceStatus
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceManager import DeviceManager

from pytrek.gui.DeviceStatusSection import DeviceStatusSection
from tests.DrawTextSection import DrawTextSection

from tests.ProjectTestBase import ProjectTestBase

SCREEN_TITLE: str = 'Test Device Status Section'


class TestView(View):
    """
    The test view
    """

    def __init__(self):
        super().__init__()

        self.sectionManager: SectionManager = SectionManager(self)

        self._drawTextSection:     DrawTextSection     = DrawTextSection(enabled=True)
        self._deviceStatusSection: DeviceStatusSection = DeviceStatusSection(enabled=True)
        self.sectionManager.add_section(self._drawTextSection)
        self.sectionManager.add_section(self._deviceStatusSection)

        #
        # Set these to test status colors:
        #
        self._devices: DeviceManager = DeviceManager()

        self._devices.setDeviceStatus(deviceType=DeviceType.ImpulseEngines, deviceStatus=DeviceStatus.Damaged)
        self._devices.setDeviceDamage(deviceType=DeviceType.ImpulseEngines, damageValue=20)

        self._devices.setDeviceStatus(deviceType=DeviceType.Transporter, deviceStatus=DeviceStatus.Down)
        self._devices.setDeviceDamage(deviceType=DeviceType.Transporter, damageValue=100)

    def on_draw(self):
        self.clear()

    def on_show_view(self):
        self.sectionManager.enable()

    def on_hide_view(self):
        self.sectionManager.disable()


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
