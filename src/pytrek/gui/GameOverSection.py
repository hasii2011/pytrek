
from typing import Dict

from logging import Logger
from logging import getLogger

from arcade import exit as arcadeExit
from arcade import key as arcadeKey

from arcade.gui import UIManager
from arcade.gui import UIMessageBox
from arcade.gui import UIOnActionEvent

from pytrek.engine.GameOutcome import GameOutcome

from pytrek.gui.BaseSection import BaseSection
from pytrek.gui.Common import dimBackgroundForView

DIALOG_WIDTH:     int = 460
DIALOG_HEIGHT:    int = 220
QUIT_BUTTON_TEXT: str = 'Quit'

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
    Modal overlay section that displays the terminal game outcome (Victory, Out of Energy,
    Time Expired, or Lost in Transporter) and allows the player to quit the application.
    """

    def __init__(self, width: int, height: int):
        self.logger: Logger = getLogger(__name__)

        super().__init__(left=0, bottom=0, width=width, height=height, modal=True, enabled=False)

        self._uiManager: UIManager = UIManager()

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
            buttons=(QUIT_BUTTON_TEXT,),
        )

        @messageBox.event('on_action')
        def on_action(_event: UIOnActionEvent):
            arcadeExit()

        self._uiManager.add(messageBox)
        self.enabled = True

    def on_draw(self):
        dimBackgroundForView(windowWidth=self.window.width, windowHeight=self.window.height)
        self._uiManager.draw()
        self.drawDebug()

    def on_show_section(self):
        self._uiManager.enable()

    def on_hide_section(self):
        self._uiManager.disable()

    def on_key_press(self, symbol: int, modifiers: int):
        """
        Exit only on a fresh key press after the dialog is shown, so releasing
        the Return/Enter key that submitted the game-ending command cannot
        immediately dismiss the dialog.
        """
        if symbol == arcadeKey.Q or symbol == arcadeKey.ESCAPE or symbol == arcadeKey.RETURN:
            arcadeExit()
