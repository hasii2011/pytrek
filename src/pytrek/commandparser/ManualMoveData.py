
from dataclasses import dataclass

from enum import Enum


class ManualMoveType(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """
    SectorMove   = 'SectorMove'
    QuadrantMove = 'QuadrantMove'
    NotSet       = 'NotSet'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value


@dataclass
class ManualMoveData:
    """
    Less than 1 positive and negative values should be processed as moves within the quadrants
    (for example .1 .1)
    greater than one moves are deltas within the galaxy
    """
    moveType: ManualMoveType = ManualMoveType.NotSet
    deltaX: float = 0.0
    deltaY: float = 0.0
