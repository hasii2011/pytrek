
from enum import Enum



class SectorType(str, Enum):
    """
    TODO:
    This should be just StrEnum.  But there is a
    known PyCharm static-analyzer quirk with enum.StrEnum
    """

    UNKNOWN                 = 'Unknown'
    ENTERPRISE              = 'Enterprise'
    EMPTY                   = 'Empty'
    STAR                    = 'Star'
    PLANET                  = 'Planet'
    STARBASE                = 'Starbase'
    KLINGON                 = 'Klingon'
    COMMANDER               = 'Commander'
    SUPER_COMMANDER         = 'SuperCommander'
    BLACK_HOLE              = 'BlackHole'
    PHOTON_TORPEDO          = 'PhotonTorpedo'
    EXPLOSION               = 'Explosion'
    KLINGON_TORPEDO         = 'KlingonTorpedo'
    KLINGON_TORPEDO_MISS    = 'KlingonTorpedoMiss'
    ENTERPRISE_TORPEDO_MISS = 'EnterpriseTorpedoMiss'

    def __str__(self) -> str:
        """
        TODO:
        Work around for the PyCharm static-analyzer

        Returns:  string value

        """
        return self.value
