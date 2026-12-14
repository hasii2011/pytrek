
from enum import Enum


class KlingonTorpedoExplosionColor(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """

    White = 'White'
    Grey  = 'Grey'
    Blue  = 'Blue'
    Red   = 'Red'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
