
from enum import StrEnum


class GameOutcome(StrEnum):
    """
    Represents the terminal or active state of a PyTrek game session.
    """
    Active      = 'Active'
    Victory     = 'Victory'
    OutOfEnergy = 'Out of Energy'
    TimeExpired = 'Time Expired'
