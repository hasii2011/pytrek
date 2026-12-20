
from pytrek.gui.Common import PyTrekColor

DEFAULT_DIM_RGB_VALUE: PyTrekColor = PyTrekColor(r=20, g=40, b=75, alpha=160)

# Canonical SST2K uses intime = 7.0 * game.length (7, 14, 28 stardates),
# matching Computer.GALACTIC_TRAVEL_FACTOR = 1.0 (1.0 distance unit per quadrant).
DEFAULT_GAME_LENGTH_FACTOR: float = 7.0

# SST2K enemy-generation, Commander placement, and Federation resource-drain defaults
DEFAULT_MAXIMUM_COMMANDERS:            int   = 10
DEFAULT_SST_BASE_TIME_FACTOR:          float = 7.0
DEFAULT_COMMANDER_KLINGON_RATIO:       float = 0.0625
DEFAULT_COMMANDER_RESOURCE_MULTIPLIER: int   = 4
DEFAULT_LONE_COMMANDER_PROBABILITY:    float = 0.25

# SST2K schedules supernovas with exponentialRandom(0.5 * intime).
# This multiplier is now player-configurable; revisit the default
# (e.g. 1.0 for less frequent supernovas) after playtesting.
DEFAULT_SUPER_NOVA_INTERVAL_MULTIPLIER: float = 1.0

# Long-range transporter beam probability defaults:
#   probability = baseProbability * (decayPerQuadrant ** distance)
#   0 quadrants (same quadrant): 90.0%, ~3.15 quadrants: 50.0%
DEFAULT_TRANSPORTER_BASE_PROBABILITY:   float = 0.9
DEFAULT_TRANSPORTER_DECAY_PER_QUADRANT: float = 0.83
