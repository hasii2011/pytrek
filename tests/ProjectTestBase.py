
from codeallybasic.UnitTestBase import UnitTestBase

from pytrek.GameSession import resetSingletons
from pytrek.settings.GameSettings import GameSettings


class ProjectTestBase(UnitTestBase):

    RESOURCES_TEST_DATA_PACKAGE_NAME: str = f'{UnitTestBase.RESOURCES_PACKAGE_NAME}.testdata'
    """
    A project base unit test class to define additional items we need
    """
    @classmethod
    def setUpClass(cls):
        """"""
        super().setUpClass()

    def setUp(self):
        super().setUp()

    def tearDown(self):
        super().tearDown()

    @classmethod
    def resetSingletons(cls):
        """
        Force stateful singletons to re-initialize
        """
        resetSingletons()
        GameSettings._instances.pop(GameSettings, None)
