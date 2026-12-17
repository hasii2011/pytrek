
from enum import Enum


class ShipCondition(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """

    Green   = 'Green'
    Yellow  = 'Yellow'
    Red     = 'Red'
    Docked  = 'Docked'
    Dead    = 'Dead'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
