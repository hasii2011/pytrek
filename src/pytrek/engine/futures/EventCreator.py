
from logging import Logger
from logging import getLogger

from pytrek.GameState import GameState

from pytrek.engine.Intelligence import Intelligence

from pytrek.engine.futures.FutureEvent import FutureEvent
from pytrek.engine.futures.FutureEventHandlers import FutureEventHandlers
from pytrek.engine.futures.FutureEventType import FutureEventType

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Galaxy import Galaxy
from pytrek.settings.GameSettings import GameSettings


class EventCreator:

    def __init__(self, messageConsole: MessageConsoleProxy):

        self.logger: Logger = getLogger(__name__)

        self._intelligence: Intelligence = Intelligence()
        self._gameState:    GameState    = GameState()
        self._galaxy:       Galaxy       = Galaxy()
        self._gameSettings: GameSettings = GameSettings()

        self._futureEventHandlers: FutureEventHandlers = FutureEventHandlers(messageConsole)

    def createSuperNovaEvent(self) -> FutureEvent:
        # noinspection SpellCheckingInspection
        """
        ```java
            schedule (FSNOVA, tk.expran(0.5 * game.intime));
        ```
        """

        elapsedStarDates:    float       = self._intelligence.exponentialRandom(self._gameSettings.superNovaIntervalMultiplier * self._gameState.initialGameTime)
        eventStarDate:       float       = self._gameState.starDate + elapsedStarDates
        quadrantCoordinates: Coordinates = self._intelligence.generateQuadrantCoordinates()

        futureEvent: FutureEvent = FutureEvent(type=FutureEventType.SUPER_NOVA, starDate=eventStarDate, quadrantCoordinates=quadrantCoordinates)
        futureEvent.callback = self._futureEventHandlers.superNovaEventHandler
        return futureEvent

    def createCommanderAttacksBaseEvent(self) -> FutureEvent:
        # noinspection SpellCheckingInspection
        """
        ```java
        schedule(FBATTAK, tk.expran(0.3*game.intime));
        ```
        """
        self.logger.debug(f'{self._gameState.initialGameTime=}')
        elapsedStarDates: float       = self._intelligence.exponentialRandom(0.3 * self._gameState.initialGameTime)
        eventStarDate:    float       = self._gameState.starDate + elapsedStarDates
        coordinates:      Coordinates | None = self._galaxy.getStarBaseCoordinates()

        futureEvent: FutureEvent = FutureEvent(type=FutureEventType.COMMANDER_ATTACKS_BASE, starDate=eventStarDate, quadrantCoordinates=coordinates)

        futureEvent.callback = self._futureEventHandlers.commanderAttacksBaseEventHandler

        return futureEvent

    def createCommanderDestroysBaseEvent(self, coordinates: Coordinates | None = None) -> FutureEvent:

        futureEvent: FutureEvent = FutureEvent(type=FutureEventType.COMMANDER_DESTROYS_BASE)
        futureEvent.quadrantCoordinates = coordinates
        futureEvent.callback            = self._futureEventHandlers.commanderDestroysBaseEventHandler

        return futureEvent

    def createTractorBeamEvent(self) -> FutureEvent:
        # noinspection SpellCheckingInspection
        """
        ```java
        schedule(FTBEAM, tk.expran(1.5 * (game.intime / game.state.remcom)));
        ```
        """
        inTime:              float       = self._gameState.initialGameTime
        remainingCommanders: int         = self._gameState.remainingCommanders

        if remainingCommanders == 0:
            futureEvent: FutureEvent = FutureEvent(type=FutureEventType.TRACTOR_BEAM, starDate=0.0, quadrantCoordinates=Coordinates(x=-1, y=-1))
            futureEvent.schedulable = False
        else:
            elapsedStarDates:    float       = self._intelligence.exponentialRandom(2.5 * (inTime / remainingCommanders))
            eventStarDate:       float       = self._gameState.starDate + elapsedStarDates
            coordinates:         Coordinates = self._gameState.currentQuadrantCoordinates

            futureEvent = FutureEvent(type=FutureEventType.TRACTOR_BEAM, starDate=eventStarDate, quadrantCoordinates=coordinates)

            futureEvent.callback = self._futureEventHandlers.tractorBeamEventHandler

        return futureEvent
