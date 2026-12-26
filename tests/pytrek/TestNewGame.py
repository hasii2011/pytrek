
from unittest.mock import MagicMock
from unittest.mock import patch

from pyglet import clock

from pytrek.CommandHandler import CommandHandler
from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import SCREEN_WIDTH
from pytrek.GameState import GameState
from pytrek.PyTrek import PyTrek

from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.devices.DeviceManager import DeviceManager
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.futures.EventEngine import EventEngine
from pytrek.engine.futures.FutureEventType import FutureEventType

from pytrek.gui.GameOverSection import GameOverSection
from pytrek.gui.dialogs.StdConfirmationDialog import CANCEL_ANSWER
from pytrek.gui.dialogs.StdConfirmationDialog import OK_ANSWER
from pytrek.gui.dialogs.StdConfirmationDialog import StdConfirmationDialog

from pytrek.mediators.EnterpriseMediator import EnterpriseMediator
from pytrek.model.Coordinates import Coordinates
from pytrek.model.Galaxy import Galaxy
from pytrek.settings.GameSettings import GameSettings

from tests.ProjectTestBase import ProjectTestBase


class TestNewGame(ProjectTestBase):

    def setUp(self):
        super().setUp()
        self.resetSingletons()
        self._now: float = 0.0
        self.addCleanup(clock.set_default, clock.get_default())
        clock.set_default(clock.Clock(time_function=lambda: self._now))
        self.addCleanup(self.resetSingletons)

    def _tick(self):
        self._now += EventEngine.EVENT_CHECK_INTERVAL
        clock.tick()

    def testCancelResumesSameGameOnce(self):
        view: MagicMock = MagicMock()
        self.enterContext(patch.object(GameOverSection, 'window'))
        with patch('pytrek.gui.GameOverSection.UIManager'):
            view.gameOverSection = GameOverSection(width=SCREEN_WIDTH, height=SCREEN_HEIGHT, newGameCallback=view.startNewGame)

        handler: CommandHandler = CommandHandler(view=view)
        GameState().energy = 123.0
        with patch.object(StdConfirmationDialog, 'displayMessageBox') as dialog, patch.object(EventEngine(), '_checkEvents') as check:
            handler.doCommand('new')
            self._tick()
            check.assert_not_called()
            view.startNewGame.assert_not_called()
            dialog.call_args.kwargs['callback'](CANCEL_ANSWER)
            view.startNewGame.assert_not_called()
            self._tick()
            check.assert_called_once()
            self.assertEqual(123.0, GameState().energy)
            self.assertFalse(view.gameOverSection.enabled)

            handler.doCommand('restart')
            dialog.call_args.kwargs['callback'](OK_ANSWER)
            view.startNewGame.assert_called_once()

    def testRepeatedRestartRetiresEventsAndWarp(self):
        settings: GameSettings = GameSettings()
        for _ in range(2):
            oldState:  GameState   = GameState()
            oldGalaxy: Galaxy      = Galaxy()
            oldEvents: EventEngine = EventEngine()
            oldState.energy = 123.0
            oldState.helpCalls = 2
            GameEngine().shieldsChanged = True
            DeviceManager().setDeviceDamage(DeviceType.Phasers, 3.0)
            oldEvents.getEvent(FutureEventType.COMMANDER_DESTROYS_BASE).starDate = oldState.starDate

            view: MagicMock = MagicMock()
            view._enterpriseMediator = EnterpriseMediator()
            view._enterpriseMediator.setWarpEffectSection(view.warpEffectSection)
            view._enterpriseMediator.automaticMove(Coordinates(2, 2), Coordinates(1, 1))

            with patch('pytrek.PyTrek.PyTrek') as newView:
                PyTrek._startNewGame(view)
                view.window.hide_view.assert_called_once()
                newView.assert_called_once()
                view.window.show_view.assert_called_once_with(newView.return_value)

            self.assertIs(settings, GameSettings())
            self.assertIsNot(oldState, GameState())
            self.assertIsNot(oldGalaxy, Galaxy())
            self.assertIsNot(oldEvents, EventEngine())
            self.assertEqual(settings.initialEnergyLevel, GameState().energy)
            self.assertEqual(0, GameState().helpCalls)
            self.assertFalse(GameEngine().shieldsChanged)
            self.assertFalse(DeviceManager().isDamaged(DeviceType.Phasers))
            self.assertEqual(0.0, EventEngine().getEvent(FutureEventType.COMMANDER_DESTROYS_BASE).starDate)
            with patch.object(oldEvents, '_checkEvents') as oldCheck, patch.object(EventEngine(), '_checkEvents') as newCheck:
                self._tick()
                oldCheck.assert_not_called()
                newCheck.assert_called_once()
                view.warpEffectSection.isEffectComplete.assert_not_called()
