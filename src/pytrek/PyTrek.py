
from typing import Any
from typing import List

from logging import Logger
from logging import getLogger

from sys import modules as sysModules
from sys import platform
from types import ModuleType
from subprocess import SubprocessError
from subprocess import check_output

# noinspection PyPackageRequirements
from PIL import ImageFont

"""
Force pyglet's native NSApp.run() loop (CocoaAlternateEventLoop) before importing
arcade so Cmd-Tab / Alt-Tab restores window focus on Apple Silicon Macs. Pyglet 2.1.19
only auto-enables this for M1 chips ("M1" in get_chip_model()), leaving M2+ Macs on
the legacy manual polling loop.

TODO: Remove once upstream pyglet enables osx_alt_loop for all Apple Silicon Macs.
"""
from pyglet import options as pygletOptions

pygletOptions.osx_alt_loop = True


def _isMacOSVM() -> bool:
    isVM: bool = False
    if platform == 'darwin':
        try:
            hwModel: str = check_output(['sysctl', '-n', 'hw.model'], text=True).strip()
            isVM = hwModel.startswith('VirtualMac')
        except (OSError, SubprocessError):
            isVM = False
    return isVM


def _stubMacOSDarwinHID():
    """
    Prevent pyglet's macOS HIDManager from calling IOKit IOHIDManagerCopyDevices
    at import time, which crashes with SIGSEGV in CoreFoundation!CFSetGetCount on
    macOS VMs (VirtualMac2,1) when IOKit returns a NULL CFSetRef.
    """
    if _isMacOSVM() and 'pyglet.input.macos.darwin_hid' not in sysModules:
        class _StubDarwinControllerManager:
            def __init__(self, _display: Any = None):
                pass

            def get_controllers(self) -> List[Any]:
                return []

        stubModule: Any = ModuleType('pyglet.input.macos.darwin_hid')
        stubModule.get_devices             = lambda display=None: []
        stubModule.get_joysticks           = lambda display=None: []
        stubModule.get_apple_remote        = lambda display=None: None
        stubModule.get_controllers         = lambda display=None: []
        stubModule.DarwinControllerManager = _StubDarwinControllerManager
        sysModules['pyglet.input.macos.darwin_hid'] = stubModule


_stubMacOSDarwinHID()

from arcade import View
from arcade import Window
from arcade import SectionManager

from arcade import run as arcadeRun


from pytrek.CommandHandler import CommandHandler

from pytrek.GameSession import resetSingletons
from pytrek.GameState import GameState
from pytrek.SoundMachine import SoundMachine

from pytrek.LocateResources import LocateResources

from pytrek.Constants import COMMAND_SECTION_HEIGHT
from pytrek.Constants import CONSOLE_SECTION_HEIGHT
from pytrek.Constants import FIXED_WIDTH_FONT_FILENAME
from pytrek.Constants import QUADRANT_GRID_HEIGHT
from pytrek.Constants import QUADRANT_GRID_WIDTH
from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import SCREEN_WIDTH
from pytrek.Constants import STATUS_VIEW_WIDTH
from pytrek.Constants import THE_GREAT_MAC_PLATFORM

from pytrek.commandparser.InvalidCommandException import InvalidCommandException
from pytrek.commandparser.InvalidCommandValueException import InvalidCommandValueException

from pytrek.engine.Computer import Computer
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.GameOutcome import GameOutcome
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.futures.EventEngine import EventEngine
from pytrek.gui.CommandInputSection import CommandInputSection

from pytrek.gui.ConsoleMessageType import ConsoleMessageType

from pytrek.gui.GalaxySection import GalaxySection
from pytrek.gui.GameOverSection import GameOverSection
from pytrek.gui.QuadrantSection import QuadrantSection
from pytrek.gui.WarpEffectSection import WarpEffectSection
from pytrek.gui.DeviceStatusSection import DeviceStatusSection
from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy
from pytrek.gui.StatusConsoleSection import StatusConsoleSection
from pytrek.gui.MessageConsoleSection import MessageConsoleSection
from pytrek.gui.LongRangeSensorScanSection import LongRangeSensorScanSection

from pytrek.mediators.EnterpriseMediator import EnterpriseMediator

from pytrek.model.Galaxy import Galaxy

from pytrek.settings.GameSettings import GameSettings

SCREEN_TITLE:           str = "PyTrek"
MACOS_PERSISTENCE_KEY:  str = 'ApplePersistenceIgnoreState'
NS_USER_DEFAULTS_CLASS: str = 'NSUserDefaults'


class PyTrek(View):

    def __init__(self):

        LocateResources.setupSystemLogging()

        self.logger: Logger = getLogger(__name__)
        super().__init__()

        #
        # I am cheating here because I know arcade uses PIL under the covers
        #
        fqFileName: str = LocateResources.getResourcesPath(bareFileName=FIXED_WIDTH_FONT_FILENAME,
                                                           resourcePath=LocateResources.FONT_RESOURCES_PATH,
                                                           packageName=LocateResources.FONT_RESOURCES_PACKAGE_NAME,
                                                           )
        ImageFont.truetype(fqFileName)

        self._sectionManager: SectionManager = SectionManager(self)

        self._gameSettings: GameSettings
        self._gameState:    GameState
        self._gameEngine:   GameEngine
        self._intelligence: Intelligence
        self._computer:     Computer
        self._galaxy:       Galaxy
        self._eventEngine:  EventEngine
        self._instantiateGameSingletons()   # Instantiate the above

        self.messageConsoleSection: MessageConsoleSection
        self._messageConsoleProxy:  MessageConsoleProxy
        self._statusConsole:        StatusConsoleSection
        self._enterpriseMediator:   EnterpriseMediator
        self._quadrantSection:      QuadrantSection
        self._commandInputSection:  CommandInputSection

        self.galaxySection:              GalaxySection
        self.longRangeSensorScanSection: LongRangeSensorScanSection
        self.warpEffectSection:          WarpEffectSection
        self.deviceStatusSection:        DeviceStatusSection
        self.gameOverSection:            GameOverSection

        self._setupUI()     # Instantiate the above UI sections and mediators

        self._enterpriseMediator.setWarpEffectSection(self.warpEffectSection)

        self._commandHandler:     CommandHandler = CommandHandler(view=self)
        self._commandHandler.enterpriseMediator  = self._enterpriseMediator

        self._gameOver:        bool = False
        self._lowEnergyWarned: bool = False
        self._lowTimeWarned:   bool = False

    def on_draw(self):
        self.clear()

    def on_show_view(self):
        self._sectionManager.enable()

        self.galaxySection.enabled = False
        self.longRangeSensorScanSection.enabled = False
        self.warpEffectSection.enabled = False
        self.deviceStatusSection.enabled = False
        self.gameOverSection.enabled = False

        # Push our custom handler to intercept the window's close event
        self.window.push_handlers(on_close=self.onWindowClose)

    def on_hide_view(self):
        self._sectionManager.disable()
        # Remove the handler when this view is no longer active
        self.window.remove_handlers(on_close=self.onWindowClose)

    def on_update(self, delta_time: float):
        if self._gameOver is False and self.gameOverSection.enabled is False:
            self._checkLowResourceWarnings()
            outcome: GameOutcome = self._gameEngine.evaluateGameOutcome()
            if outcome != GameOutcome.Active:
                self._handleGameOver(outcome=outcome)

    def onWindowClose(self) -> bool:
        # 1. Perform your view-specific cleanup here

        # 2. Return False/None to let the event propagate to the window's
        # default handler, which will destroy the window and exit the app.
        # (Returning True would consume the event and block the window from closing).
        return False

    def _instantiateGameSingletons(self):
        """
        We need to set up the game singletons in the correct order.  Do this here
        """

        self._gameSettings = GameSettings()     # Be able to read the preferences file
        self._gameState    = GameState()        # Set up the game parameters which uses the above
        self._gameEngine   = GameEngine()       # Then the engine needs to be initialized
        self._intelligence = Intelligence()
        self._computer     = Computer()
        self._galaxy       = Galaxy()           # This essentially finishes initializing most of the game
        self._eventEngine  = EventEngine()

    def _setupUI(self):
        """
        Create the UI sections including the overlays like long range scan and the warp visual
        """
        #
        # Message console is public because subsections use it to send messages
        #
        self.messageConsoleSection = MessageConsoleSection(left=0, bottom=COMMAND_SECTION_HEIGHT, height=CONSOLE_SECTION_HEIGHT, width=SCREEN_WIDTH, accept_keyboard_keys=False)
        # Create proxy and inject the console
        self._messageConsoleProxy = MessageConsoleProxy()
        self._messageConsoleProxy.console = self.messageConsoleSection

        self._statusConsole = StatusConsoleSection(left=QUADRANT_GRID_WIDTH, bottom=SCREEN_HEIGHT - QUADRANT_GRID_HEIGHT,
                                                   height=QUADRANT_GRID_HEIGHT + CONSOLE_SECTION_HEIGHT, width=STATUS_VIEW_WIDTH,
                                                   accept_keyboard_keys=False)

        self._enterpriseMediator = EnterpriseMediator()

        self._quadrantSection = QuadrantSection(left=0, bottom=SCREEN_HEIGHT - QUADRANT_GRID_HEIGHT,
                                                height=QUADRANT_GRID_HEIGHT, width=QUADRANT_GRID_WIDTH,
                                                accept_keyboard_keys=False)

        self._quadrantSection.enterpriseMediator = self._enterpriseMediator

        self._commandInputSection = CommandInputSection(left=0, bottom=1, commandEnteredCallback=self._handleCommands)
        #
        # These sections are not enabled by default and disabled externally to here;  So make them public
        #
        self.galaxySection = GalaxySection(left=0, bottom=SCREEN_HEIGHT - QUADRANT_GRID_HEIGHT, height=QUADRANT_GRID_HEIGHT, width=SCREEN_WIDTH)

        self.longRangeSensorScanSection = LongRangeSensorScanSection(left=SCREEN_WIDTH // 2,
                                                                     bottom=(QUADRANT_GRID_HEIGHT // 2) + CONSOLE_SECTION_HEIGHT,
                                                                     width=LongRangeSensorScanSection.BACKGROUND_WIDTH,
                                                                     height=LongRangeSensorScanSection.BACKGROUND_HEIGHT)
        viewWindow: Window = self.window
        viewWidth:  int    = viewWindow.width
        viewHeight: int    = viewWindow.height

        self.warpEffectSection   = WarpEffectSection(width=viewWidth, height=viewHeight)
        self.deviceStatusSection = DeviceStatusSection(enabled=False)
        self.gameOverSection     = GameOverSection(width=viewWidth, height=viewHeight, newGameCallback=self._startNewGame)

        #
        # Make the sections available
        #
        self._sectionManager.add_section(self._quadrantSection)
        self._sectionManager.add_section(self._statusConsole)
        self._sectionManager.add_section(self.messageConsoleSection)
        self._sectionManager.add_section(self._commandInputSection)
        #
        #   These will be disabled in .on_show_view()
        #
        self._sectionManager.add_section(self.galaxySection)
        self._sectionManager.add_section(self.longRangeSensorScanSection)
        self._sectionManager.add_section(self.warpEffectSection)
        self._sectionManager.add_section(self.deviceStatusSection)
        self._sectionManager.add_section(self.gameOverSection)

    def _startNewGame(self):
        self.window.hide_view()
        self._commandInputSection.dispose()
        self._enterpriseMediator.cancelWarp()
        SoundMachine().stopAll()
        resetSingletons()
        self.window.show_view(PyTrek())

    def _handleCommands(self, commandStr: str):
        try:
            self._commandHandler.doCommand(commandStr=commandStr)
        except InvalidCommandException as ice:
            self.messageConsoleSection.displayMessage(message=str(ice), messageType=ConsoleMessageType.Warning)
        except InvalidCommandValueException as e:
            self.messageConsoleSection.displayMessage(message=str(e), messageType=ConsoleMessageType.Warning)

    def _checkLowResourceWarnings(self):
        self._checkLowEnergyWarning()
        self._checkLowTimeWarning()

    def _checkLowEnergyWarning(self):
        lowEnergyThreshold: float = self._gameSettings.initialEnergyLevel * self._gameSettings.lowEnergyThresholdRatio
        currentEnergy:      float = self._gameState.energy
        if 0.0 < currentEnergy < lowEnergyThreshold:
            if self._lowEnergyWarned is False:
                self.messageConsoleSection.displayMessage(
                    message='Lt. Uhura - "Captain, ship energy is critically low! Dock at a starbase to refuel."',
                    messageType=ConsoleMessageType.Warning,
                )
                self._lowEnergyWarned = True
        elif currentEnergy >= lowEnergyThreshold:
            self._lowEnergyWarned = False

    def _checkLowTimeWarning(self):
        lowTimeThreshold: float = self._gameState.initialGameTime * self._gameSettings.lowTimeThresholdRatio
        remainingTime:    float = self._gameState.remainingGameTime
        if 0.0 < remainingTime < lowTimeThreshold:
            if self._lowTimeWarned is False:
                self.messageConsoleSection.displayMessage(
                    message=f'Lt. Uhura - `Captain, Federation resources are running low! Less than {lowTimeThreshold:.1f} stardates remaining.`',
                    messageType=ConsoleMessageType.Warning,
                )
                self._lowTimeWarned = True
        elif remainingTime >= lowTimeThreshold:
            self._lowTimeWarned = False

    def _handleGameOver(self, outcome: GameOutcome):
        self.logger.info(f'Game ended with outcome: {outcome}')
        self._gameOver = True
        self._eventEngine.pause()
        self._enterpriseMediator.cancelWarp()
        self._commandInputSection.enabled = False
        self.gameOverSection.showOutcome(outcome=outcome)


def _disableMacOSPersistenceIgnoreState():
    """
    Prevents pyglet's macOS 10.8 workaround (pyglet/app/cocoa.py) from setting
    ApplePersistenceIgnoreState=True in NSUserDefaults, which causes AppKit to
    log a startup notice on modern macOS.

    TODO: Remove once upstream pyglet drops the ApplePersistenceIgnoreState
    workaround in pyglet/app/cocoa.py and PyTrek upgrades to that release.
    """
    if platform == THE_GREAT_MAC_PLATFORM:
        from pyglet.libs.darwin.cocoapy import CFSTR
        from pyglet.libs.darwin.cocoapy import ObjCClass

        nsUserDefaultsClass: Any = ObjCClass(NS_USER_DEFAULTS_CLASS)
        defaults:            Any = nsUserDefaultsClass.standardUserDefaults()
        ignoreStateKey:      Any = CFSTR(MACOS_PERSISTENCE_KEY)
        defaults.setBool_forKey_(False, ignoreStateKey)


def main():

    _disableMacOSPersistenceIgnoreState()
    arcadeWindow: Window = Window(title=SCREEN_TITLE, width=SCREEN_WIDTH, height=SCREEN_HEIGHT, resizable=True)
    arcadeWindow.show_view(PyTrek())

    arcadeRun()


if __name__ == '__main__':
    main()
