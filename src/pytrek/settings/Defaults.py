
from pytrek.gui.Common import PyTrekColor

DEFAULT_DIM_RGB_VALUE: PyTrekColor = PyTrekColor(r=20, g=40, b=75, alpha=160)

# Canonical SST2K uses intime = 7.0 * game.length (7, 14, 28 stardates).
# Because Computer.GALACTIC_TRAVEL_FACTOR = 10.0 scales inter-quadrant warp
# distances (and thus warp travel time) by 10x in PyTrek, DEFAULT_GAME_LENGTH_FACTOR
# is 70.0 (70, 140, 280 initial stardates) to preserve SST2K's travel-to-time ratio.
DEFAULT_GAME_LENGTH_FACTOR: float = 70.0

# SST2K enemy-generation, Commander placement, and Federation resource-drain defaults
DEFAULT_MAXIMUM_COMMANDERS:            int   = 10
DEFAULT_SST_BASE_TIME_FACTOR:          float = 7.0
DEFAULT_COMMANDER_KLINGON_RATIO:       float = 0.0625
DEFAULT_COMMANDER_RESOURCE_MULTIPLIER: int   = 4
DEFAULT_LONE_COMMANDER_PROBABILITY:    float = 0.25

# SST2K schedules supernovas with exponentialRandom(0.5 * intime).  Because
# DEFAULT_GAME_LENGTH_FACTOR scales PyTrek's initialGameTime by 10x, the 0.5
# multiplier still yields roughly 2-3 supernovas in a typical Short game.
# Issue #148: this multiplier is now player-configurable; revisit the default
# (e.g. 1.0 for less frequent supernovas) after playtesting.
DEFAULT_SUPER_NOVA_INTERVAL_MULTIPLIER: float = 0.5
