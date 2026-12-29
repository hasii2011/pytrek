
from typing import List
from typing import NewType

from logging import Logger
from logging import getLogger

from collections import deque
from itertools import islice
from dataclasses import dataclass

from arcade import Text
from arcade.color import RED
from arcade.color import WHITE
from arcade.color import YELLOW
from arcade.types import Color

from pytrek.Constants import COMMAND_SECTION_HEIGHT
from pytrek.Constants import CONSOLE_SECTION_HEIGHT
from pytrek.Constants import FIXED_WIDTH_FONT_NAME

from pytrek.gui.BaseSection import BaseSection
from pytrek.gui.ConsoleMessageType import ConsoleMessageType


@dataclass
class MessageLine:
    message:   str   = ''
    textColor: Color = WHITE


MessageLines = NewType('MessageLines', deque[MessageLine])
TextObjects  = NewType('TextObjects',  List[Text])

MAX_VISIBLE_LINES:         int = 13
MAX_HISTORY_LINES:         int = 1000
CONSOLE_FONT_SIZE:         int = 10
BETWEEN_LINE_MARGIN:       int = 3
EXTRA_FIRST_LINE_Y_OFFSET: int = 5
FIRST_LINE_Y:              int = (CONSOLE_SECTION_HEIGHT + COMMAND_SECTION_HEIGHT) - CONSOLE_FONT_SIZE - BETWEEN_LINE_MARGIN - EXTRA_FIRST_LINE_Y_OFFSET
X_FIXED:                   int = 5
Y_DECREMENT:               int = CONSOLE_FONT_SIZE + BETWEEN_LINE_MARGIN
SCROLL_HINT_RIGHT_MARGIN:  int = 12


class MessageConsoleSection(BaseSection):
    """
    Caches game messages in a bounded history buffer and renders a sliding
    13-line viewport using pre-allocated arcade.Text objects.
    Supports mouse-wheel scrolling through history and clicking to jump back
    to the latest messages.

    Rationale for deque usage
        * Automatic size cap: Passing maxlen=1000 automatically discards the oldest message
        when a new one is appended — no manual if len(...) >= MAX_HISTORY_LINES: pop(0) logic needed.
        * O(1) eviction instead of O(n): list.pop(0) shifts all 1,000 elements in memory on
        every new message once full, whereas deque drops from the front in constant O(1) time.
        * Works cleanly with islice: _getVisibleLines() can slice the 13 visible items directly
        without copying or shifting the underlying buffer.

    """

    def __init__(self, left: int, bottom: int, width: int, height: int, **kwargs):

        self.logger: Logger = getLogger(__name__)

        super().__init__(left=left, bottom=bottom, width=width, height=height, **kwargs)

        self._statusLines:  MessageLines = MessageLines(deque(maxlen=MAX_HISTORY_LINES))
        self._scrollOffset: int          = 0
        self._textObjects:  TextObjects  = self._preCreateTextObjects()

        self._scrollHint:   Text         = Text(
            text='',
            x=self.right - SCROLL_HINT_RIGHT_MARGIN,
            y=FIRST_LINE_Y,
            color=YELLOW,
            font_size=CONSOLE_FONT_SIZE,
            font_name=FIXED_WIDTH_FONT_NAME,
            anchor_x='right'
        )

    def displayMessage(self, message: str, messageType: ConsoleMessageType = ConsoleMessageType.Normal):
        """
        Appends a new message to the history buffer. When scrolled up in history,
        advances _scrollOffset so the visible viewport stays on the same lines.

        Args:
            message:     New message to display
            messageType: How to display the message
        """
        msgLine: MessageLine = MessageLine(message=message)
        if messageType == ConsoleMessageType.Warning:
            msgLine.textColor = RED

        self._statusLines.append(msgLine)

        if self._scrollOffset > 0:
            self._scrollOffset = min(self._scrollOffset + 1, self._maxScrollOffset())

    def on_draw(self):
        """
        Renders the currently visible slice of messages into the prebuilt Text slots.
        """
        visibleLines: List[MessageLine] = self._getVisibleLines()

        for index, textObj in enumerate(self._textObjects):
            if index < len(visibleLines):
                msg: MessageLine = visibleLines[index]
                if textObj.text != msg.message:
                    textObj.text = msg.message
                if textObj.color != msg.textColor:
                    textObj.color = msg.textColor
                textObj.draw()
            elif textObj.text != '':
                textObj.text = ''

        if self._scrollOffset > 0:
            scrollHintStr: str = f'^ +{self._scrollOffset} (click for latest)'
            if self._scrollHint.text != scrollHintStr:
                self._scrollHint.text = scrollHintStr
            self._scrollHint.draw()

        self.drawDebug()

    def on_mouse_scroll(self, x: int, y: int, scroll_x: int, scroll_y: int):
        if scroll_y != 0:
            step: int = round(scroll_y)
            if step == 0:
                if scroll_y > 0:
                    step = 1
                else:
                    step = -1
            self._scrollBy(deltaLines=step)

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        if self._scrollOffset > 0:
            self._scrollToBottom()

    def _scrollBy(self, deltaLines: int):
        """
        Adjusts the scroll offset by deltaLines (positive = older, negative = newer),
        clamped to [0, _maxScrollOffset()].

        Args:
            deltaLines: Number of lines to scroll
        """
        newOffset: int = self._scrollOffset + deltaLines
        if newOffset < 0:
            newOffset = 0
        maxOffset: int = self._maxScrollOffset()
        if newOffset > maxOffset:
            newOffset = maxOffset
        self._scrollOffset = newOffset

    def _scrollToBottom(self):
        """
        Resets the viewport to the newest messages.
        """
        self._scrollOffset = 0

    def _maxScrollOffset(self) -> int:
        maxOffset: int = len(self._statusLines) - MAX_VISIBLE_LINES
        if maxOffset < 0:
            return 0
        return maxOffset

    def _getVisibleLines(self) -> List[MessageLine]:

        totalLines: int = len(self._statusLines)
        endIndex:   int = totalLines - self._scrollOffset
        if endIndex < 0:
            endIndex = 0
        startIndex: int = endIndex - MAX_VISIBLE_LINES
        if startIndex < 0:
            startIndex = 0

        #  slice an iterator without converting it into a list
        return list(islice(self._statusLines, startIndex, endIndex))

    def _preCreateTextObjects(self) -> TextObjects:

        textObjects: TextObjects = TextObjects([])
        runningY:    int         = FIRST_LINE_Y

        for _ in range(MAX_VISIBLE_LINES):
            textObj: Text = Text(
                text='',
                x=X_FIXED,
                y=runningY,
                color=WHITE,
                font_size=CONSOLE_FONT_SIZE,
                font_name=FIXED_WIDTH_FONT_NAME
            )
            textObjects.append(textObj)
            runningY -= Y_DECREMENT

        return textObjects
