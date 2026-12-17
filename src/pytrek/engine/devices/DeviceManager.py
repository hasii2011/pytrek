
from typing import Dict

from logging import Logger
from logging import getLogger


from codeallybasic.SingletonV3 import SingletonV3

from pytrek.engine.ShipCondition import ShipCondition

from pytrek.engine.devices.Device import Device
from pytrek.engine.devices.DeviceType import DeviceType
from pytrek.engine.devices.DeviceStatus import DeviceStatus

from pytrek.gui.MessageConsoleProxy import MessageConsoleProxy

from pytrek.model.FrozenStates import DeviceManagerState
from pytrek.model.FrozenStates import DeviceState


class DeviceManager(metaclass=SingletonV3):

    def __init__(self):

        self.logger: Logger = getLogger(__name__)

        self.deviceMap:  Dict[DeviceType, Device] = {}

        for deviceType in DeviceType:

            device: Device = Device(deviceType=deviceType, deviceStatus=DeviceStatus.Up)
            self.deviceMap[deviceType] = device

        self.logger.debug(f"Created {len(self.deviceMap):3} devices")

        self._messageConsole: MessageConsoleProxy = MessageConsoleProxy()

    def fixDevices(self, starDate: float, opTime: float, shipCondition: ShipCondition):
        # noinspection SpellCheckingInspection
        """
        // time taken by current operation
        double fintim = d.date + Time
        datemin = fintim;

        // d.date is current stardate

        xtime = datemin-d.date;

        repair = xtime;

        /* Don't fix Deathray here */
        for (l=1; l<=ndevice; l++)
            if (damage[l] > 0.0 && l != DDRAY)
                damage[l] -= (damage[l]-repair > 0.0 ? repair : damage[l]);

        /* Fix Deathray if docked */
        if (damage[DDRAY] > 0.0 && condit == IHDOCKED)
            damage[DDRAY] -= (damage[l] - xtime > 0.0 ? xtime : damage[DDRAY]);

        /* If radio repaired, update star chart and attack reports */

        """
        self.logger.info(f"Attempting to repair devices")
        finishTime:  float = starDate + opTime
        dateMinimum: float = finishTime
        extraTime:   float = dateMinimum - starDate
        repair:      float = extraTime

        for devType in DeviceType:
            device: Device = self.getDevice(devType)
            if device.deviceType != DeviceType.DeathRay and device.damage > 0.0:
                device.damage = device.damage - repair
                self._reportRepair(device=device, repairUnits=repair)
            elif device.deviceType == DeviceType.DeathRay and shipCondition == ShipCondition.Docked:
                device.damage = device.damage - repair
                self._reportRepair(device=device, repairUnits=repair)

            if device.damage <= 0:
                device.damage = 0
                device.deviceStatus = DeviceStatus.Up

    def getDevice(self, deviceType: DeviceType):

        return self.deviceMap[deviceType]

    def getDeviceStatus(self, deviceType: DeviceType) -> DeviceStatus:
        return self.deviceMap[deviceType].deviceStatus

    def setDeviceStatus(self, deviceType: DeviceType, deviceStatus: DeviceStatus):

        self.logger.debug(f"set status deviceType: {deviceType}, deviceStatus: {deviceStatus}")
        self.deviceMap[deviceType].deviceStatus = deviceStatus

    def getDeviceDamage(self, deviceType: DeviceType) -> float:
        return self.deviceMap[deviceType].damage

    def setDeviceDamage(self, deviceType: DeviceType, damageValue: float):

        self.logger.debug(f'set damage deviceType: {deviceType}, damageValue: {damageValue}')
        device: Device = self.deviceMap[deviceType]
        if damageValue <= 0.0:
            device.damage       = 0.0
            device.deviceStatus = DeviceStatus.Up
        else:
            device.damage       = damageValue
            device.deviceStatus = DeviceStatus.Damaged

    def incrementDeviceDamage(self, deviceType: DeviceType, extraDamage: float):
        """
        Increments the specified device's damage by extraDamage and marks it Damaged.

        Args:
            deviceType:  The ship device to damage
            extraDamage: Positive damage amount to add
        """
        if extraDamage > 0.0:
            device: Device = self.deviceMap[deviceType]
            device.damage       += extraDamage
            device.deviceStatus  = DeviceStatus.Damaged
            self.logger.debug(f'incremented damage deviceType: {deviceType}, extraDamage: {extraDamage}, total: {device.damage}')

    def isDamaged(self, deviceType: DeviceType) -> bool:
        """
        Returns True if the specified device currently has damage > 0.0.
        """
        if self.deviceMap[deviceType].damage > 0.0:
            return True
        return False

    def freezeState(self) -> DeviceManagerState:
        """
        Serializes all device statuses and damage levels to a JSON-compatible dictionary.

        Returns:
            Dictionary mapping each DeviceType name to its status and damage
        """
        devicesData: DeviceManagerState = DeviceManagerState({})
        for deviceType, device in self.deviceMap.items():
            devicesData[deviceType.name] = {
                'deviceStatus': device.deviceStatus.name,
                'damage':       device.damage,
            }
        return devicesData

    def thawState(self, deviceData: DeviceManagerState):
        """
        Restores all device statuses and damage levels in-place from frozen state data.

        Args:
            deviceData: Frozen device dictionary produced by freezeState()
        """
        for deviceType in DeviceType:
            device: Device = self.deviceMap[deviceType]
            if deviceType.name in deviceData:
                entry: DeviceState  = deviceData[deviceType.name]
                device.deviceStatus = DeviceStatus[entry['deviceStatus']]
                device.damage       = float(entry['damage'])
            else:
                device.deviceStatus = DeviceStatus.Up
                device.damage       = 0.0

    def _reportRepair(self, device: Device, repairUnits: float):

        msg: str = f'Device: {device.deviceType.name} repaired, by {repairUnits} units'
        self._messageConsole.displayMessage(msg)
        self.logger.info(msg)

    def __repr__(self):

        myRep = "\n"
        for deviceType, device in self.deviceMap.items():
            devRep = (
                f"deviceType: {deviceType:27} "
                f"deviceStatus: {device.deviceStatus:7} "
                f"damage: {device.damage} \n"
            )
            myRep += devRep
        return myRep
