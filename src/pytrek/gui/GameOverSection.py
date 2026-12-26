
from typing import Callable
from typing import Dict

from logging import Logger
from logging import getLogger

from arcade import exit as arcadeExit
from arcade import key as arcadeKey

from arcade.gui import UIManager
from arcade.gui import UIMessageBox
from arcade.gui import UIOnActionEvent

from pytrek.engine.GameOutcome import GameOutcome
from pytrek.engine.futures.EventEngine import EventEngine

from pytrek.gui.BaseSection import BaseSection
from pytrek.gui.Common import dimBackgroundForView
from pytrek.gui.dialogs.StdConfirmationDialog import CANCEL_ANSWER
from pytrek.gui.dialogs.StdConfirmationDialog import OK_ANSWER
from pytrek.gui.dialogs.StdConfirmationDialog import StdConfirmationDialog

DIALOG_WIDTH:     int = 460
DIALOG_HEIGHT:    int = 220
QUIT_BUTTON_TEXT: str = 'Quit'
NEW_GAME_BUTTON_TEXT: str = 'New Game'

OUTCOME_MESSAGES: Dict[GameOutcome, str] = {
    GameOutcome.Victory: (
        'Congratulations, Captain! You have destroyed all Klingon forces and saved the Federation!'
    ),
    GameOutcome.OutOfEnergy: (
        'Your ship is out of energy and adrift in space.  The Federation has been conquered.'
    ),
    GameOutcome.TimeExpired: (
        'Federation resources are exhausted — your time has run out!  '
        'The Klingon Empire has conquered the galaxy.'
    ),
    GameOutcome.LostInTransporter: (
        'The starbase long-range transporter beam failed to rematerialize your ship.  '
        'The Enterprise is lost in subspace.'
    ),
}


class GameOverSection(BaseSection):
    """
    Modal overlay for ending a game or confirming a restart during play.
    """

    def __init__(self, width: int, height: int, newGameCallback: Callable[[], None]):
        self.logger: Logger = getLogger(__name__)

        super().__init__(left=0, bottom=0, width=width, height=height, modal=True, enabled=False)

        self._uiManager:       UIManager           = UIManager()
        self._eventEngine:     EventEngine         = EventEngine()
        self._newGameCallback: Callable[[], None]  = newGameCallback
        self._confirmation:    UIMessageBox | None = None

    def confirmNewGame(self):
        if self.enabled:
            return

        self._eventEngine.pause()
        self._confirmation = StdConfirmationDialog.displayMessageBox(
            uiManager=self._uiManager,
            msg='Start a new game? Unsaved progress will be lost. Saved games will be kept.',
            callback=self._onConfirmation,
        )
        self.enabled = True

    def _onConfirmation(self, answer: str):
        if self._confirmation is None:
            return

        # Arcade buttons hold their message box and its callback through the widget tree.
        self._confirmation.clear()
        self._confirmation = None
        self._uiManager.clear()
        self.enabled = False
        if answer == OK_ANSWER:
            self._newGameCallback()
        else:
            self._eventEngine.resume()

    def showOutcome(self, outcome: GameOutcome):
        """
        Displays the modal game-over message box for the given terminal outcome.

        Args:
            outcome: The terminal GameOutcome to present to the player
        """
        message: str = OUTCOME_MESSAGES.get(outcome, f'Game Over: {outcome}')
        self._uiManager.clear()

        messageBox: UIMessageBox = UIMessageBox(
            width=DIALOG_WIDTH,
            height=DIALOG_HEIGHT,
            message_text=message,
            buttons=(NEW_GAME_BUTTON_TEXT, QUIT_BUTTON_TEXT),
        )

        @messageBox.event('on_action')
        def on_action(event: UIOnActionEvent):
            messageBox.clear()
            if event.action == NEW_GAME_BUTTON_TEXT:
                self._newGameCallback()
            else:
                arcadeExit()

        self._uiManager.add(messageBox)
        self.enabled = True

    def on_draw(self):
        dimBackgroundForView(windowWidth=self.window.width, windowHeight=self.window.height)
        self._uiManager.draw()
        self.drawDebug()

    def on_show_section(self):
        # The disabled manager misses resize events while the game is in progress.
        self._uiManager.on_resize(self.window.width, self.window.height)
        self._uiManager.enable()

    def on_hide_section(self):
        self._uiManager.disable()

    def on_key_press(self, symbol: int, modifiers: int):
        """
        Exit only on a fresh key press after the dialog is shown, so releasing
        the Return/Enter key that submitted the game-ending command cannot
        immediately dismiss the dialog.
        """
        if self._confirmation is not None:
            if symbol == arcadeKey.ESCAPE:
                self._onConfirmation(CANCEL_ANSWER)
        elif symbol == arcadeKey.Q or symbol == arcadeKey.ESCAPE or symbol == arcadeKey.RETURN:
            arcadeExit()
