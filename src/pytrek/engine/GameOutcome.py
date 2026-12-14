
from enum import Enum


class GameOutcome(str, Enum):
    """
    Represents the terminal or active state of a PyTrek game session.

    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum

    """
    Active            = 'Active'
    Victory           = 'Victory'
    OutOfEnergy       = 'Out of Energy'
    TimeExpired       = 'Time Expired'
    LostInTransporter = 'Lost in Transporter'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
