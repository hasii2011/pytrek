
from pytrek.GameState import GameState

from pytrek.engine.Computer import Computer
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.Intelligence import Intelligence
from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.futures.EventEngine import EventEngine

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy

from pytrek.mediators.GalaxyMediator import GalaxyMediator
from pytrek.mediators.GalaxyViewMediator import GalaxyViewMediator
from pytrek.mediators.LongRangeSensorScanMediator import LongRangeSensorScanMediator
from pytrek.mediators.QuadrantMediator import QuadrantMediator

from pytrek.model.Galaxy import Galaxy


def resetSingletons():
    """
    Release only the current game's instances. SingletonV3 shares its registry
    with GameSettings, SoundMachine and other application-level services.
    """
    eventEngine: EventEngine | None = EventEngine._instances.pop(EventEngine, None)
    if eventEngine is not None:
        eventEngine.pause()

    for singleton in (GameState, GameEngine, DeviceManager, Intelligence, Computer,
                      Galaxy, GalaxyMediator, QuadrantMediator, GalaxyViewMediator,
                      LongRangeSensorScanMediator, MessageConsoleProxy):
        singleton._instances.pop(singleton, None)
