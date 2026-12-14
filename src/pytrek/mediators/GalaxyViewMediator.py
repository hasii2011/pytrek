
from typing import List
from typing import Tuple
from typing import NewType

from logging import Logger
from logging import getLogger

from arcade import color
from arcade import Text

from codeallybasic.SingletonV3 import SingletonV3

from pytrek.Constants import GALAXY_COLUMNS
from pytrek.Constants import GALAXY_ROWS
from pytrek.Constants import QUADRANT_GRID_WIDTH
from pytrek.Constants import QUADRANT_Y_ADJUSTMENT
from pytrek.Constants import SCREEN_HEIGHT
from pytrek.Constants import STATUS_VIEW_WIDTH
from pytrek.Constants import SUPER_NOVA_INDICATOR

from pytrek.engine.ArcadePoint import ArcadePoint
from pytrek.engine.Computer import Computer

from pytrek.model.Coordinates import Coordinates
from pytrek.model.Galaxy import Galaxy
from pytrek.model.Quadrant import Quadrant

GALAXY_FONT_SIZE:          int             = 14
GALAXY_GRID_GUTTER:        int             = 32
GALAXY_CELL_SIZE:          int             = (QUADRANT_GRID_WIDTH - GALAXY_GRID_GUTTER) // GALAXY_COLUMNS
HALF_GALAXY_CELL_SIZE:     int             = GALAXY_CELL_SIZE // 2
HALF_GALAXY_GUTTER:        int             = GALAXY_GRID_GUTTER // 2
ANNOTATION_TOP_MARGIN:     int             = 50
ANNOTATION_LINE_HEIGHT:    int             = 22
ANNOTATION_HEADER_LINES:   Tuple[str, ...] = ('Enterprise', 'Quadrant', 'Coordinates')

QUADRANT_SECTORS = NewType('QUADRANT_SECTORS', List[Text])
GALAXY_GRID      = NewType('GALAXY_GRID', List[QUADRANT_SECTORS])


class GalaxyViewMediator(metaclass=SingletonV3):
    """
    This class is responsible for rendering the Galaxy Map overlay.

    It coordinates drawing scanned quadrants in the galaxy grid by mapping
    each quadrant to its corresponding screen coordinates and displaying its contents
    (such as the player's current location, supernova indicators, or scanned stellar objects).

    Design & Performance Optimizations:
    - Pre-allocates an 8x8 grid of cached `arcade.Text` objects during initialization.
    - Pre-allocates cached row/column index labels (0..7) and right-panel location labels.
    - Updates text values dynamically and renders all cached text objects.
    """
    def __init__(self):

        self.logger: Logger = getLogger(__name__)

        self._computer: Computer = Computer()
        self._galaxy:   Galaxy   = Galaxy()

        self._quadrantGrid:         GALAXY_GRID = self._initializeGalaxyTextGrid()
        self._axisLabels:           List[Text]  = self._initializeAxisLabels()
        self._quadrantHeaderLabels: List[Text]  = self._initializeQuadrantHeaderLabels()
        self._currentQuadrantText:  Text        = self._initializeCurrentQuadrantText()

    def draw(self, centerCoordinates: Coordinates):

        self._drawAxisLabels()

        for y in range(1, GALAXY_ROWS + 1):
            for x in range(1, GALAXY_COLUMNS + 1):
                coordinates: Coordinates = Coordinates(x=x, y=y)
                quadrant: Quadrant = self._galaxy.getQuadrant(quadrantCoordinates=coordinates)

                if quadrant.scanned:
                    quadrantContents: Text = self._quadrantGrid[y - 1][x - 1]
                    if centerCoordinates == coordinates:
                        quadrantContents.text = 'E'
                    else:
                        if quadrant.hasSuperNova:
                            contents: str = SUPER_NOVA_INDICATOR
                        else:
                            contents = self._computer.createValueString(klingonCount=quadrant.klingonCount,
                                                                        commanderCount=quadrant.commanderCount,
                                                                        hasStarBase=quadrant.hasStarBase)

                        quadrantContents.text = contents

                    quadrantContents.draw()

        self._drawEnterpriseLocation(centerCoordinates=centerCoordinates)

    def _drawAxisLabels(self):
        """
        Draws the 1..8 column and row labels in the top and left gutters of the Galaxy Chart.
        """
        for axisLabel in self._axisLabels:
            axisLabel.draw()

    def _drawEnterpriseLocation(self, centerCoordinates: Coordinates):
        """
        Draws the Enterprise's current quadrant coordinates in the right panel
        of the Galaxy Chart.
        """
        for label in self._quadrantHeaderLabels:
            label.draw()

        self._currentQuadrantText.text = str(centerCoordinates)
        self._currentQuadrantText.draw()

    def _initializeAxisLabels(self) -> List[Text]:
        """
        One time initialization of cached 1..8 column (top gutter) and row (left gutter) labels.
        """
        axisLabels: List[Text] = []

        columnLabelY: float = float(SCREEN_HEIGHT - HALF_GALAXY_GUTTER)
        for col in range(GALAXY_COLUMNS):
            columnLabelX: float = float(GALAXY_GRID_GUTTER + (col * GALAXY_CELL_SIZE) + HALF_GALAXY_CELL_SIZE)
            axisLabels.append(
                Text(
                    text=str(col + 1),
                    x=columnLabelX,
                    y=columnLabelY,
                    color=color.YELLOW,
                    font_size=GALAXY_FONT_SIZE,
                    anchor_x='center',
                    anchor_y='center'
                )
            )

        rowLabelX: float = float(HALF_GALAXY_GUTTER)
        for row in range(GALAXY_ROWS):
            adjustedRow: int   = (GALAXY_ROWS - row) - 1
            rowLabelY:   float = float(QUADRANT_Y_ADJUSTMENT + (adjustedRow * GALAXY_CELL_SIZE) + HALF_GALAXY_CELL_SIZE)
            axisLabels.append(
                Text(
                    text=str(row + 1),
                    x=rowLabelX,
                    y=rowLabelY,
                    color=color.YELLOW,
                    font_size=GALAXY_FONT_SIZE,
                    anchor_x='center',
                    anchor_y='center'
                )
            )

        return axisLabels

    def _initializeQuadrantHeaderLabels(self) -> List[Text]:
        """
        One time initialization of static header labels for the right-panel
        current quadrant annotation.
        """
        labels: List[Text] = []
        labelX: float = float(QUADRANT_GRID_WIDTH + (STATUS_VIEW_WIDTH / 2))
        startY: float = float(SCREEN_HEIGHT - ANNOTATION_TOP_MARGIN)

        for lineIndex, lineText in enumerate(ANNOTATION_HEADER_LINES):
            labelY: float = startY - (lineIndex * ANNOTATION_LINE_HEIGHT)
            label: Text = Text(
                text=lineText,
                x=labelX,
                y=labelY,
                color=color.WHITE,
                font_size=GALAXY_FONT_SIZE,
                anchor_x='center'
            )
            labels.append(label)

        return labels

    def _initializeCurrentQuadrantText(self) -> Text:
        """
        One time initialization of the dynamic Enterprise quadrant coordinate label.
        """
        labelX: float = float(QUADRANT_GRID_WIDTH + (STATUS_VIEW_WIDTH / 2))
        labelY: float = float(SCREEN_HEIGHT - ANNOTATION_TOP_MARGIN - ((len(ANNOTATION_HEADER_LINES) + 1) * ANNOTATION_LINE_HEIGHT))

        currentQuadrantText: Text = Text(
            text='',
            x=labelX,
            y=labelY,
            color=color.WHITE,
            font_size=GALAXY_FONT_SIZE,
            anchor_x='center'
        )
        return currentQuadrantText

    def _galaxyCellCenter(self, coordinates: Coordinates) -> ArcadePoint:
        """
        Computes the center screen point for a quadrant cell inside the 8x8 Galaxy Chart grid.
        """
        adjustedRow: int   = GALAXY_ROWS - coordinates.y
        cellCenterX: float = float(GALAXY_GRID_GUTTER + ((coordinates.x - 1) * GALAXY_CELL_SIZE) + HALF_GALAXY_CELL_SIZE)
        cellCenterY: float = float(QUADRANT_Y_ADJUSTMENT + (adjustedRow * GALAXY_CELL_SIZE) + HALF_GALAXY_CELL_SIZE)

        return ArcadePoint(x=cellCenterX, y=cellCenterY)

    def _initializeGalaxyTextGrid(self) -> GALAXY_GRID:
        """
        One time initialization of arcade Text objects

        Returns:  The quadrant grid
        """
        quadrantGrid: GALAXY_GRID = GALAXY_GRID([])

        for y in range(1, GALAXY_ROWS + 1):
            row: QUADRANT_SECTORS = QUADRANT_SECTORS([])
            for x in range(1, GALAXY_COLUMNS + 1):
                coordinates: Coordinates = Coordinates(x=x, y=y)
                arcadePoint: ArcadePoint = self._galaxyCellCenter(coordinates=coordinates)

                quadrantContents: Text = Text(
                    text='',
                    x=arcadePoint.x,
                    y=arcadePoint.y,
                    color=color.WHITE,
                    font_size=GALAXY_FONT_SIZE,
                    anchor_x='center',
                    anchor_y='center'
                )
                row.append(quadrantContents)
            quadrantGrid.append(row)

        return quadrantGrid
