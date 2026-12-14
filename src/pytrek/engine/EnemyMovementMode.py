
from enum import Enum


class EnemyMovementMode(str, Enum):
    """
    Controls how and when enemies reposition within the current quadrant:
    * RealTime:  SST2K skill-gated movement on a real-time interval timer
    * TurnBased: SST2K skill-gated movement once after each player weapon or impulse turn
    * Classic:   Enemies remain stationary inside the quadrant (1971/1974 BASIC Star Trek)

    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """
    RealTime  = 'RealTime'
    TurnBased = 'TurnBased'
    Classic   = 'Classic'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
