
from enum import Enum


class CommandType(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """
    Abandon   = 'Abandon'
    Call      = 'Call'
    Chart     = 'Chart'
    Capture   = 'Capture'
    Cloak     = 'Cloak'
    Computer  = 'Computer'
    Crystals  = 'Crystals'
    Damages   = 'Damages'
    DeathRay  = 'DeathRay'
    Destruct  = 'Destruct'
    Dock      = 'Dock'
    Freeze    = 'Freeze'
    Frozen    = 'Frozen'
    Impulse   = 'Impulse'
    Mine      = 'Mine'
    Move      = 'Move'
    NewGame   = 'NewGame'
    Orbit     = 'Orbit'
    Phasers   = 'Phasers'
    Photons   = 'Photons'
    Planets   = 'Planets'
    Probe     = 'Probe'
    Report    = 'Report'
    Request   = 'Request'
    Rest      = 'Rest'
    Quit      = 'Quit'
    Score     = 'Score'
    Sensors   = 'Sensors'
    Shields   = 'Shields'
    Shuttle   = 'Shuttle'
    Status    = 'Status'
    Warp      = 'Warp'
    Help      = 'Help'
    Transport      = 'Transport'
    ShortScan      = 'ShortRangeScan'
    LongRangeScan  = 'LongRangeScan'
    EmergencyExit  = 'EmergencyExit'
    Event          = 'Event'
    NoCommand      = 'NoCommand'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
