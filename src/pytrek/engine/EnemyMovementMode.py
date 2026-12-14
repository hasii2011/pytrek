
from enum import StrEnum


class EnemyMovementMode(StrEnum):
    """
    Controls how and when enemies reposition within the current quadrant:
    * RealTime:  SST2K skill-gated movement on a real-time interval timer
    * TurnBased: SST2K skill-gated movement once after each player weapon or impulse turn
    * Classic:   Enemies remain stationary inside the quadrant (1971/1974 BASIC Star Trek)
    """
    RealTime  = 'RealTime'
    TurnBased = 'TurnBased'
    Classic   = 'Classic'
