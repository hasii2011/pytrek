
from enum import Enum


class ExplosionColor(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """

    GREY     = 'grey'
    BLUE     = 'blue'
    RED      = 'red'
    WHITE    = 'white'

    __order__ = 'GREY BLUE RED WHITE'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
