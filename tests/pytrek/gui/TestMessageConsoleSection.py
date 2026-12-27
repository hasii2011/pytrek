
from typing import List

from unittest import TestSuite
from unittest import main as unitTestMain
from unittest.mock import PropertyMock
from unittest.mock import call
from unittest.mock import patch

from arcade import Text
from arcade.color import RED
from arcade.color import WHITE

from tests.ProjectTestBase import ProjectTestBase

from pytrek.gui.ConsoleMessageType import ConsoleMessageType
from pytrek.gui.MessageConsoleSection import MAX_HISTORY_LINES
from pytrek.gui.MessageConsoleSection import MAX_VISIBLE_LINES
from pytrek.gui.MessageConsoleSection import MessageConsoleSection
from pytrek.gui.MessageConsoleSection import MessageLine


class TestMessageConsoleSection(ProjectTestBase):
    """
    Unit tests for MessageConsoleSection history buffering and scrolling.
    """

    def setUp(self):
        super().setUp()
        self.messageConsole: MessageConsoleSection = MessageConsoleSection(left=0, bottom=0, width=0, height=0)

    def testOnlyChangedMessageColorsAreSet(self):

        self.messageConsole.displayMessage('Ready')
        self.messageConsole.displayMessage('Ready', ConsoleMessageType.Warning)

        # Reusing a slot can change its warning color even when the message stays the same.
        for current, changed in ((WHITE, RED), (RED, WHITE)):
            with (
                patch.object(Text, 'text', new_callable=PropertyMock, return_value='Ready'),
                patch.object(Text, 'color', new_callable=PropertyMock, return_value=current) as color,
                patch.object(Text, 'draw') as draw,
                patch.object(self.messageConsole, 'drawDebug'),
            ):
                self.messageConsole.on_draw()

            self.assertNotIn(call(current), color.call_args_list)
            self.assertIn(call(changed), color.call_args_list)
            self.assertEqual(2, draw.call_count)

    def testMaxBufferedMessages(self):

        overflowCount: int = MAX_HISTORY_LINES + 25

        for x in range(overflowCount):
            self.messageConsole.displayMessage(f'Message {x}')

        self.assertEqual(MAX_HISTORY_LINES, len(self.messageConsole._statusLines), 'History should cap at MAX_HISTORY_LINES')

        visibleLines: List[MessageLine] = self.messageConsole._getVisibleLines()
        self.assertEqual(MAX_VISIBLE_LINES, len(visibleLines), 'Viewport should show MAX_VISIBLE_LINES lines')
        self.assertEqual(f'Message {overflowCount - 1}', visibleLines[-1].message, 'Newest message should be at bottom')

    def testScrollClampingAndViewport(self):

        totalMessages: int = MAX_VISIBLE_LINES * 2
        for x in range(totalMessages):
            self.messageConsole.displayMessage(f'Message {x}')

        self.messageConsole._scrollBy(deltaLines=5)
        self.assertEqual(5, self.messageConsole._scrollOffset, 'Scroll offset should advance by 5')

        visibleLines: List[MessageLine] = self.messageConsole._getVisibleLines()
        self.assertEqual(f'Message {totalMessages - 6}', visibleLines[-1].message, 'Bottom visible line should reflect scroll offset')

        self.messageConsole._scrollBy(deltaLines=1000)
        self.assertEqual(totalMessages - MAX_VISIBLE_LINES, self.messageConsole._scrollOffset, 'Scroll offset should clamp at max')

        self.messageConsole._scrollBy(deltaLines=-1000)
        self.assertEqual(0, self.messageConsole._scrollOffset, 'Scroll offset should clamp at 0')

    def testScrollOffsetPreservedOnNewMessage(self):

        totalMessages: int = MAX_VISIBLE_LINES * 2
        for x in range(totalMessages):
            self.messageConsole.displayMessage(f'Message {x}')

        self.messageConsole._scrollBy(deltaLines=4)
        beforeLines: List[str] = [line.message for line in self.messageConsole._getVisibleLines()]

        self.messageConsole.displayMessage('New arrival')
        afterLines: List[str] = [line.message for line in self.messageConsole._getVisibleLines()]

        self.assertEqual(5, self.messageConsole._scrollOffset, 'Scroll offset should increment to hold viewport steady')
        self.assertEqual(beforeLines, afterLines, 'Visible lines should not jump when a new message arrives while scrolled up')

        self.messageConsole._scrollToBottom()
        self.assertEqual(0, self.messageConsole._scrollOffset, '_scrollToBottom should reset offset to 0')


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestMessageConsoleSection))

    return testSuite


if __name__ == '__main__':
    unitTestMain()
