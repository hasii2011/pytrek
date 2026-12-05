
CONSOLE_SECTION_HEIGHT:       int = 190

COMMAND_INPUT_HEIGHT:   int = 20
COMMAND_SECTION_HEIGHT: int = COMMAND_INPUT_HEIGHT * 2
COMMAND_SECTION_WIDTH:  int = 200


SCREEN_WIDTH:     int = 800
SCREEN_HEIGHT:    int = 640 + CONSOLE_SECTION_HEIGHT + COMMAND_SECTION_HEIGHT

QUADRANT_GRID_WIDTH:  int = 640
QUADRANT_GRID_HEIGHT: int = 640

STATUS_VIEW_WIDTH: int = SCREEN_WIDTH - QUADRANT_GRID_WIDTH

QUADRANT_PIXEL_HEIGHT: int = 64
QUADRANT_PIXEL_WIDTH:  int = 64

QUADRANT_Y_ADJUSTMENT: int = CONSOLE_SECTION_HEIGHT + COMMAND_SECTION_HEIGHT

QUADRANT_ROWS:    int = 10
QUADRANT_COLUMNS: int = 10

GALAXY_ROWS:    int = 10
GALAXY_COLUMNS: int = 10

MINIMUM_COORDINATE: int = 0     # These should match the galaxy/quadrant size
MAXIMUM_COORDINATE: int = 9     # Currently, assumed that are the same size

STANDARD_SPRITE_WIDTH:  int = 32
STANDARD_SPRITE_HEIGHT: int = 32

HALF_QUADRANT_PIXEL_WIDTH:  int = QUADRANT_PIXEL_WIDTH // 2
HALF_QUADRANT_PIXEL_HEIGHT: int = QUADRANT_PIXEL_HEIGHT // 2

APPLICATION_NAME:        str = 'pytrek'
THE_GREAT_MAC_PLATFORM:  str = 'darwin'
GAME_SETTINGS_FILE_NAME: str = f'{APPLICATION_NAME}.ini'
BACKUP_SUFFIX:           str = '.bak'

MIN_SECTOR_X_COORDINATE: int = 0
MAX_SECTOR_X_COORDINATE: int = QUADRANT_COLUMNS - 1
MIN_SECTOR_Y_COORDINATE: int = 0
MAX_SECTOR_Y_COORDINATE: int = QUADRANT_ROWS - 1

MIN_QUADRANT_X_COORDINATE: int = 0
MAX_QUADRANT_X_COORDINATE: int = GALAXY_COLUMNS - 1
MIN_QUADRANT_Y_COORDINATE: int = 0
MAX_QUADRANT_Y_COORDINATE: int = GALAXY_ROWS - 1

FIXED_WIDTH_FONT_NAME:     str = 'UniverseCondensed'
FIXED_WIDTH_FONT_FILENAME: str = f'{FIXED_WIDTH_FONT_NAME}.ttf'

MINIMUM_WARP_FACTOR: int = 1   # Below 1.0 is considered impulse speed
MAXIMUM_WARP_FACTOR: int = 10  # The theoretical max warp speed

MINIMUM_SAFE_WARP_FACTOR:    int = 6    # Travel faster than this and you may damage warp engines
MAXIMUM_DAMAGED_WARP_FACTOR: int = 4    # When warp engines exceed CRITICAL_WARP_ENGINE_DAMAGE this is the max warp factor

CRITICAL_WARP_ENGINE_DAMAGE: float = 10.0


MILLISECONDS: float = 1000.0       # milliseconds in a second, duh !!

SUPER_NOVA_INDICATOR: str = '1000'

# SST2K MAXKLQUAD: caps Klingon-empire ships per quadrant at 9 so 3-digit KBS
# sensor codes stay single-digit and never collide with SUPER_NOVA_INDICATOR ('1000')
MAX_KLINGONS_PER_QUADRANT: int = 9

# SST2K MAXCMDR: upper bound on total Klingon Commanders generated in a game
MAX_COMMANDERS: int = 10

# Extra weight (4 * remainingCommanders) Commanders exert on Federation resource drain (remres)
COMMANDER_RESOURCE_MULTIPLIER: int = 4

# Guard stardate value when the last enemy is destroyed so recomputeRemainingGameTime() avoids divide-by-zero
DEPLETED_ENEMIES_REMAINING_TIME: float = 99.0

# Canonical SST2K base time multiplier (intime = 7.0 * game.length) used strictly for initial Klingon counts
SST_BASE_TIME_FACTOR: float = 7.0
