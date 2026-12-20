
from enum import Enum


class PlanetType(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """

    Pluto   = 'Pluto'
    Mars    = 'Mars'
    Mercury = 'Mercury'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
