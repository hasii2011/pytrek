
from enum import Enum


class GameType(Enum):
    """
    Canonical Super Star Trek (SST2K) game-length multipliers used to scale
    initial enemy counts, quadrant clumping, and initial stardate allotments.
    """
    Short  = 1
    Medium = 2
    Long   = 4

    @classmethod
    def toEnum(cls, strValue: str) -> 'GameType':

        match strValue:
            case 'Short':
                gameType: GameType = GameType.Short
            case 'Medium':
                gameType = GameType.Medium
            case 'Long':
                gameType = GameType.Long
            case _:
                raise Exception(f'Bad enumeration {strValue}')

        return gameType
