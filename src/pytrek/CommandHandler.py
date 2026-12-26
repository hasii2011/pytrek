
from typing import cast
from typing import TYPE_CHECKING

from logging import Logger
from logging import getLogger

from json import JSONDecodeError
from json import dumps as jsonDumps
from json import loads as jsonLoads

from pathlib import Path

from arcade import exit as arcadeExit

from pytrek.Constants import CRITICAL_WARP_ENGINE_DAMAGE
from pytrek.Constants import MAXIMUM_DAMAGED_WARP_FACTOR

from pytrek.commandparser.AutomaticMoveData import AutomaticMoveData
from pytrek.commandparser.CommandParser import CommandParser
from pytrek.commandparser.ManualMoveData import ManualMoveData
from pytrek.commandparser.ManualMoveData import ManualMoveType
from pytrek.commandparser.ParsedCommand import ParsedCommand
from pytrek.commandparser.CommandType import CommandType
from pytrek.commandparser.InvalidCommandException import InvalidCommandException

from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceManager import DeviceManager

from pytrek.engine.Computer import Computer
from pytrek.engine.GameEngine import GameEngine
from pytrek.engine.ShipCondition import ShipCondition
from pytrek.engine.futures.EventEngine import EventEngine
from pytrek.engine.futures.FutureEventType import FutureEventType

from pytrek.mediators.EnterpriseMediator import EnterpriseMediator
from pytrek.mediators.GalaxyMediator import GalaxyMediator
from pytrek.mediators.QuadrantMediator import QuadrantMediator

from pytrek.model.FrozenStates import FreezeFileState
from pytrek.model.Galaxy import Galaxy
from pytrek.model.Quadrant import Quadrant
from pytrek.model.Sector import Sector

from pytrek.gui.ConsoleMessageType import ConsoleMessageType
from pytrek.gui.HelpView import HelpView

from pytrek.GameState import GameState

if TYPE_CHECKING:
    from pytrek.PyTrek import PyTrek


class CommandHandler:
    def __init__(self, view: 'PyTrek'):

        self.logger: Logger = getLogger(__name__)

        self._view: 'PyTrek' = view
        self._commandParser:      CommandParser      = CommandParser()
        self._quadrantMediator:   QuadrantMediator   = QuadrantMediator()
        self._gameState:          GameState          = GameState()
        self._gameEngine:         GameEngine         = GameEngine()
        self._computer:           Computer           = Computer()
        self._galaxyMediator:     GalaxyMediator     = GalaxyMediator()
        self._galaxy:             Galaxy             = Galaxy()
        self._deviceManager:      DeviceManager      = DeviceManager()
        self._eventEngine:        EventEngine        = EventEngine()

        self._enterpriseMediator: EnterpriseMediator = cast(EnterpriseMediator, None)   # noqa

    def _setEnterpriseMediator(self, newValue: EnterpriseMediator):
        self._enterpriseMediator = newValue

    enterpriseMediator = property(fget=None, fset=_setEnterpriseMediator, fdel=None)

    def doCommand(self, commandStr: str):

        parsedCommand: ParsedCommand = self._commandParser.parseCommand(commandStr=commandStr)

        quadrant: Quadrant = self._galaxy.currentQuadrant
        match parsedCommand.commandType:
            #     case CommandType.Rest:
            #         parsedCommand = self._parseRestCommand(parsedCommand=parsedCommand)
            case CommandType.Photons:
                if self._isDeviceOperational(DeviceType.PhotonTubes, 'Photon tubes are damaged.'):
                    self._quadrantMediator.fireEnterpriseTorpedoes(quadrant)
                    self._gameEngine.resetOperationTime()
            case CommandType.Phasers:
                if self._isDeviceOperational(DeviceType.Phasers, 'Phasers are damaged.'):
                    self._quadrantMediator.firePhasers(
                        quadrant,
                        phaserPower=float(parsedCommand.phaserAmountToFire),
                        raiseShieldsAfterPhasers=parsedCommand.raiseShieldsAfterPhasers,
                    )
                    self._gameEngine.resetOperationTime()
            case CommandType.Warp:
                self._setWarpFactor(parsedCommand=parsedCommand)
            case CommandType.Move:
                self._doMove(quadrant, parsedCommand)
            case CommandType.Call:
                self._callStarBase(quadrant)
                self._gameEngine.resetOperationTime()
            case CommandType.Chart:
                if self._isDeviceOperational(DeviceType.SubspaceRadio, 'Subspace Radio is damaged; star chart unavailable.'):
                    self._view.galaxySection.enabled = True
                    self._gameEngine.resetOperationTime()
            case CommandType.LongRangeScan:
                if self._isDeviceOperational(DeviceType.LongRangeSensors, 'Long-Range Sensors are damaged.'):
                    self._view.longRangeSensorScanSection.enabled = True
                    self._gameEngine.resetOperationTime()
            case CommandType.Damages:
                self._view.deviceStatusSection.enabled = True
            case CommandType.Help:
                self._displayHelp()
            case CommandType.Dock:
                self._quadrantMediator.dock(quadrant)
                self._gameEngine.resetOperationTime()
            case CommandType.Event:
                self._triggerEvent(parsedCommand.eventToTrigger)
            case CommandType.Freeze:
                self._freezeGame(saveName=parsedCommand.saveFileName)
            case CommandType.Frozen:
                self._frozenGame(saveName=parsedCommand.saveFileName)
            case CommandType.NewGame:
                self._view.gameOverSection.confirmNewGame()
            case CommandType.Quit:
                arcadeExit()
            case _:
                self.logger.error(f'Invalid command: {commandStr}')
                raise InvalidCommandException(message=f'Invalid command: {commandStr}')

    def _isDeviceOperational(self, deviceType: DeviceType, errorMessage: str) -> bool:
        """
        Returns True if deviceType is undamaged; otherwise displays errorMessage and returns False.
        """
        if self._deviceManager.isDamaged(deviceType=deviceType) is True:
            self._view.messageConsoleSection.displayMessage(errorMessage, messageType=ConsoleMessageType.Warning)
            return False
        return True

    def _setWarpFactor(self, parsedCommand: ParsedCommand):

        warpEngineDamage: float = self._deviceManager.getDeviceDamage(deviceType=DeviceType.WarpEngines)
        warpFactor:       int   = parsedCommand.warpFactor

        if warpEngineDamage > CRITICAL_WARP_ENGINE_DAMAGE:
            self._view.messageConsoleSection.displayMessage("Engineer Scott- \"The warp engines are damaged, Sir.\"")
        elif warpEngineDamage > 0.0 and warpFactor > MAXIMUM_DAMAGED_WARP_FACTOR:
            self._view.messageConsoleSection.displayMessage("Engineer Scott- \"Sorry, Captain. Until this damage")
            self._view.messageConsoleSection.displayMessage("  is repaired, I can only give you warp 4.\"")
        else:
            self._gameState.warpFactor = warpFactor
            self._view.messageConsoleSection.displayMessage(f'Warp factor set to: {self._gameState.warpFactor}')

    def _doMove(self, quadrant: Quadrant, parsedCommand: ParsedCommand):
        """

        Args:
            quadrant:
            parsedCommand:

        """

        if parsedCommand.manualMove:
            manualMoveData: ManualMoveData = parsedCommand.manualMoveData
            inSectorMove: bool = False
            if manualMoveData.moveType == ManualMoveType.SectorMove:
                inSectorMove = True

            self._enterpriseMediator.manualMove(quadrant=quadrant, deltaX=manualMoveData.deltaX, deltaY=manualMoveData.deltaY, inSectorMove=inSectorMove)
        else:
            assert parsedCommand.manualMove is False, 'Cannot assume it is automatic'
            #
            # It is automatic;  Are we warping within the quadrant or to another quadrant
            #
            moveData: AutomaticMoveData = parsedCommand.automaticMoveData
            if moveData.sectorMove:
                self._enterpriseMediator.doInQuadrantWarpMove(
                    quadrant=quadrant,
                    enterpriseCoordinates=self._gameState.currentSectorCoordinates,
                    targetCoordinates=moveData.sectorCoordinates
                )
            else:
                self._enterpriseMediator.automaticMove(
                    quadrantCoordinates=moveData.quadrantCoordinates,
                    sectorCoordinates=moveData.sectorCoordinates
                )

    def _callStarBase(self, quadrant: Quadrant):
        """
        Contacts the nearest starbase via subspace radio for an instantaneous,
        starbase-powered long-range transporter rescue.  Increments helpCalls
        for final scoring and either rematerializes adjacent to the nearest
        starbase or flags lostInTransporter on failure.
        """
        if self._gameState.shipCondition == ShipCondition.Docked:
            self._view.messageConsoleSection.displayMessage(
                'Captain, we are already docked at a starbase.',
                messageType=ConsoleMessageType.Warning,
            )
            return

        if self._isDeviceOperational(DeviceType.SubspaceRadio, 'Subspace Radio is damaged; unable to call starbase.') is False:
            return

        nearestBaseQuadrant: Quadrant | None = self._galaxy.findNearestStarBase(origin=quadrant.coordinates)
        if nearestBaseQuadrant is None:
            self._view.messageConsoleSection.displayMessage(
                'Lt. Uhura - "Captain, there are no Federation starbases left to call!"',
                messageType=ConsoleMessageType.Warning,
            )
            return

        distance: float = self._computer.computeGalacticDistance(
            startQuadrantCoordinates=quadrant.coordinates,
            endQuadrantCoordinates=nearestBaseQuadrant.coordinates,
        )
        self._gameState.helpCalls += 1

        reMaterialized: bool = self._gameEngine.attemptLongRangeTransport(distance=distance)
        if reMaterialized is False:
            self._view.messageConsoleSection.displayMessage(
                'Starbase long-range transporter failed to rematerialize the Enterprise!',
                messageType=ConsoleMessageType.Warning,
            )
            self._gameState.lostInTransporter = True
            return

        adjacentSector: Sector | None = nearestBaseQuadrant.findEmptyAdjacentSector(
            centerCoordinates=nearestBaseQuadrant.starBase.gameCoordinates,
        )
        targetSector: Sector
        if adjacentSector is None:
            targetSector = nearestBaseQuadrant.getRandomEmptySector()
        else:
            targetSector = adjacentSector

        self._galaxy.currentQuadrant = nearestBaseQuadrant
        self._gameState.currentQuadrantCoordinates = nearestBaseQuadrant.coordinates
        self._quadrantMediator.enterQuadrant(
            quadrant=nearestBaseQuadrant,
            enterprise=self._gameState.enterprise,
            sectorCoordinates=targetSector.coordinates,
        )
        self._view.messageConsoleSection.displayMessage(
            f'Starbase long-range transporter rescued the Enterprise to quadrant {nearestBaseQuadrant.coordinates} sector {targetSector.coordinates}.'
        )

    def _displayHelp(self):
        """
        We are not using a section for help.  Because in arcade 2.6.17 sections and the GUI
        widgets are incompatible.   3.0.0
        """

        helpView: HelpView = HelpView(completeCallback=self._switchViewBack)
        self._view.window.show_view(helpView)

    def _freezeGame(self, saveName: str = ''):

        savePath: Path = self._gameState.getSaveFileName(saveName=saveName)
        savePath.parent.mkdir(parents=True, exist_ok=True)

        saveData: FreezeFileState = {
            'gameState':  self._gameState.freezeState(),
            'galaxy':     self._galaxy.freezeState(),
            'devices':    self._deviceManager.freezeState(),
            'events':     self._eventEngine.freezeState(),
            'gameEngine': self._gameEngine.freezeState(),
        }
        with savePath.open(mode='w') as fd:
            fd.write(jsonDumps(saveData, indent=4))

        self._view.messageConsoleSection.displayMessage(f'Game frozen to {savePath.name}')

    def _frozenGame(self, saveName: str = ''):

        savePath: Path = self._gameState.getSaveFileName(saveName=saveName)
        if not savePath.exists():
            self._view.messageConsoleSection.displayMessage(f'Frozen game not found: {savePath.name}')
            return

        try:
            with savePath.open(mode='r') as fd:
                saveData: FreezeFileState = cast(FreezeFileState, jsonLoads(fd.read()))
        except (OSError, JSONDecodeError) as e:
            self.logger.error(f'Failed to thaw frozen game {savePath}: {e}')
            self._view.messageConsoleSection.displayMessage(f'Failed to thaw frozen game: {savePath.name}')
            return

        if 'galaxy' not in saveData or 'gameState' not in saveData:
            self._view.messageConsoleSection.displayMessage(f'Invalid frozen game format: {savePath.name}')
            return

        self._gameEngine.thawState(saveData['gameEngine'])
        self._gameState.thawState(saveData['gameState'])
        self._galaxy.thawState(saveData['galaxy'])
        self._deviceManager.thawState(saveData['devices'])
        self._eventEngine.thawState(saveData['events'])

        self._view.galaxySection.enabled              = False
        self._view.longRangeSensorScanSection.enabled = False
        self._view.deviceStatusSection.enabled        = False
        self._view.gameOverSection.enabled            = False

        self._quadrantMediator.enterQuadrant(
            quadrant=self._galaxy.currentQuadrant,
            enterprise=self._gameState.enterprise,
            sectorCoordinates=self._gameState.currentSectorCoordinates
        )
        self._view.messageConsoleSection.displayMessage(f'Game thawed from {savePath.name}')

    def _triggerEvent(self, eventToTrigger: FutureEventType):
        self._eventEngine.debugFireEvent(eventType=eventToTrigger)

    def _switchViewBack(self):
        self._view.window.show_view(self._view)
