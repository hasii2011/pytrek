
from typing import Protocol

from logging import Logger
from logging import getLogger

from codeallybasic.SingletonV3 import SingletonV3

from pytrek.gui.ConsoleMessageType import ConsoleMessageType


class ConsoleWriter(Protocol):
    """
    Protocol for message console sinks so backend mediators and engine components
    do not depend on the concrete Arcade MessageConsoleSection widget.
    """

    def displayMessage(self, message: str, messageType: ConsoleMessageType = ConsoleMessageType.Normal):
        ...


class _LoggingConsoleWriter:
    """
    Default headless console sink used until a UI console section is attached.
    """

    def __init__(self):
        self._logger: Logger = getLogger(__name__)

    def displayMessage(self, message: str, messageType: ConsoleMessageType = ConsoleMessageType.Normal):
        self._logger.info(f'[{messageType.name}] {message}')


class MessageConsoleProxy(metaclass=SingletonV3):
    """
    Singleton proxy that routes game messages to the active ConsoleWriter.
    Defaults to a logging sink so callers can construct and use it in any order
    (including headless unit tests) before the UI attaches MessageConsoleSection.
    """

    def __init__(self):
        self.logger: Logger = getLogger(__name__)
        self._console: ConsoleWriter = _LoggingConsoleWriter()

    def _consoleDisplay(self, consoleWriter: ConsoleWriter):
        """
        Write-only property setter to attach the active console writer.

        Args:
            consoleWriter: Target ConsoleWriter implementation
        """
        self._console = consoleWriter

    console = property(fget=None, fset=_consoleDisplay, fdel=None)

    def displayMessage(self, message: str, messageType: ConsoleMessageType = ConsoleMessageType.Normal):
        self._console.displayMessage(message=message, messageType=messageType)
