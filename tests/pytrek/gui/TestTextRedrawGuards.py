from collections import deque
import sys
import types
from unittest import TestCase
from unittest import TestSuite
from unittest import main as unitTestMain
from unittest.mock import MagicMock
from unittest.mock import patch


class _TrackingText:
    """Drop-in stand-in for arcade.Text that counts .text and .color assignments."""

    def __init__(self, text: str = '', color=(255, 255, 255, 255)):
        self._text = text
        self._color = color
        self.textWrites: int = 0
        self.colorWrites: int = 0
        self.drawCalls: int = 0

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self.textWrites += 1

    @property
    def color(self):
        return self._color

    @color.setter
    def color(self, value):
        self._color = value
        self.colorWrites += 1

    def draw(self):
        self.drawCalls += 1

    def resetCounts(self):
        self.textWrites = 0
        self.colorWrites = 0
        self.drawCalls = 0


def _ensure_stub_modules():
    """Install minimal stubs for headless environments without arcade/pyglet."""
    stubs = {}
    if 'arcade' not in sys.modules:
        class _StubModule(types.ModuleType):
            def __getattr__(self, name: str):
                return lambda *args, **kwargs: None

        arcade = _StubModule('arcade')
        arcade.__path__ = []
        arcade.Text = _TrackingText
        arcade.Section = object
        arcade.Sprite = object
        arcade.SpriteList = list
        arcade.Rect = object
        arcade.Texture = object
        arcade.XYWH = lambda **kwargs: kwargs
        arcade.load_texture = lambda *args, **kwargs: object()
        arcade.SpriteSheet = MagicMock
        arcade.Sound = object
        arcade.load_sound = lambda *args, **kwargs: object()
        arcade.color = _StubModule('arcade.color')
        arcade.color.BLUE = (0, 0, 255)
        arcade.color.GREEN = (0, 255, 0)
        arcade.color.RED = (255, 0, 0)
        arcade.color.WHITE = (255, 255, 255)
        arcade.color.YELLOW = (255, 255, 0)
        arcade.color.PALE_GOLD = (230, 190, 138)
        arcade.color.BLACK = (0, 0, 0)
        arcade.color.DARK_ORANGE = (255, 140, 0)
        arcade.color.DARK_SLATE_GRAY = (47, 79, 79)
        arcade.types = _StubModule('arcade.types')
        arcade.types.Color = tuple
        arcade.types.XYWH = lambda **kwargs: kwargs
        arcade.types.Rect = object
        arcade.particles = _StubModule('arcade.particles')
        arcade.particles.Emitter = object
        arcade.particles.FadeParticle = object
        arcade.particles.EmitMaintainCount = object
        arcade.particles.EmitterIntervalWithCount = object
        arcade.particles.EmitterIntervalWithTime = object
        arcade.particles.make_interval_emitter = lambda *args, **kwargs: object()
        stubs['arcade'] = arcade
        stubs['arcade.color'] = arcade.color
        stubs['arcade.types'] = arcade.types
        stubs['arcade.particles'] = arcade.particles
        for mod_name in (
            'arcade.shape_list',
            'arcade.gui',
            'arcade.texture',
            'pyglet',
            'pyglet.media',
        ):
            mod = _StubModule(mod_name)
            mod.Player = object
            stubs[mod_name] = mod
    if 'codeallybasic' not in sys.modules:
        cb = types.ModuleType('codeallybasic')
        cb.__path__ = []
        stubs['codeallybasic'] = cb
        cb_cfg = types.ModuleType('codeallybasic.ConfigurationLocator')
        cb_cfg.ConfigurationLocator = MagicMock()
        stubs['codeallybasic.ConfigurationLocator'] = cb_cfg
        cb_sb = types.ModuleType('codeallybasic.SingletonV3')
        cb_sb.SingletonV3 = type('SingletonV3', (type,), {})
        stubs['codeallybasic.SingletonV3'] = cb_sb
        cb_dyn = types.ModuleType('codeallybasic.DynamicConfiguration')
        cb_dyn.DynamicConfiguration = MagicMock
        cb_dyn.KeyName = lambda x: x
        cb_dyn.SectionName = lambda x: x
        cb_dyn.Sections = dict
        cb_dyn.ValueDescription = lambda *args, **kwargs: types.SimpleNamespace(args=args, kwargs=kwargs)
        cb_dyn.ValueDescriptions = list
        stubs['codeallybasic.DynamicConfiguration'] = cb_dyn
        cb_rm = types.ModuleType('codeallybasic.ResourceManager')
        cb_rm.ResourceManager = MagicMock
        stubs['codeallybasic.ResourceManager'] = cb_rm
        cb_sc = types.ModuleType('codeallybasic.SecureConversions')
        cb_sc.SecureConversions = MagicMock()
        stubs['codeallybasic.SecureConversions'] = cb_sc
    if 'shapely' not in sys.modules:
        shapely = types.ModuleType('shapely')
        shapely.__path__ = []
        shapely_geom = types.ModuleType('shapely.geometry')
        shapely_geom.LineString = object
        shapely_geom.Point = object
        shapely_geom.Polygon = object
        stubs['shapely'] = shapely
        stubs['shapely.geometry'] = shapely_geom
    return stubs


class TestTextRedrawGuards(TestCase):
    """Verify per-frame draw routines skip redundant arcade.Text assignments."""

    def testMessageConsoleGuardsUnchangedSlotsAndScrollHint(self):
        stubs = _ensure_stub_modules()
        with patch.dict(sys.modules, stubs):
            from pytrek.gui.MessageConsoleSection import MAX_HISTORY_LINES
            from pytrek.gui.MessageConsoleSection import MAX_VISIBLE_LINES
            from pytrek.gui.MessageConsoleSection import MessageConsoleSection
            from pytrek.gui.MessageConsoleSection import MessageLine

            section = MessageConsoleSection.__new__(MessageConsoleSection)
            section._statusLines = deque(maxlen=MAX_HISTORY_LINES)
            section._scrollOffset = 0
            section._textObjects = [_TrackingText() for _ in range(MAX_VISIBLE_LINES)]
            section._scrollHint = _TrackingText()
            section.drawDebug = lambda: None

            for idx in range(MAX_VISIBLE_LINES + 2):
                section._statusLines.append(MessageLine(message=f'Msg {idx}', textColor=(255, 255, 255)))
            section._scrollOffset = 2

            # First frame populates slots and scroll hint.
            section.on_draw()
            self.assertEqual(MAX_VISIBLE_LINES, sum(t.textWrites for t in section._textObjects))
            self.assertEqual(1, section._scrollHint.textWrites)

            # Second frame with identical state must not reassign any text or color.
            for t in section._textObjects:
                t.resetCounts()
            section._scrollHint.resetCounts()
            section.on_draw()
            self.assertEqual(0, sum(t.textWrites for t in section._textObjects))
            self.assertEqual(0, sum(t.colorWrites for t in section._textObjects))
            self.assertEqual(0, section._scrollHint.textWrites)

            # Changing scroll offset updates only what changed.
            section._scrollOffset = 1
            section.on_draw()
            self.assertEqual(1, section._scrollHint.textWrites)

            # Empty trailing slots are cleared once and not reassigned on subsequent frames.
            section._statusLines.clear()
            section._scrollOffset = 0
            section.on_draw()
            for t in section._textObjects:
                self.assertEqual('', t.text)
                t.resetCounts()
            section.on_draw()
            self.assertEqual(0, sum(t.textWrites for t in section._textObjects))

    def testStatusConsoleGuardsValuesAndInternals(self):
        stubs = _ensure_stub_modules()
        with patch.dict(sys.modules, stubs):
            from pytrek.engine.ShipCondition import ShipCondition
            from pytrek.engine.futures.FutureEventType import FutureEventType
            from pytrek.gui.StatusConsoleSection import StatusConsoleSection
            from pytrek.model.Coordinates import Coordinates

            section = StatusConsoleSection.__new__(StatusConsoleSection)
            section._statusProperties = [
                'shipCondition',
                'starDate',
                'currentQuadrantCoordinates',
                'currentSectorCoordinates',
                'energy',
                'shieldEnergy',
                'remainingGameTime',
                'remainingKlingons',
                'remainingCommanders',
                'torpedoCount',
            ]
            section._gameSettings = types.SimpleNamespace(consoleShowInternals=True)
            section._gameState = types.SimpleNamespace(
                shipCondition=ShipCondition.Green,
                starDate=2500.0,
                currentQuadrantCoordinates=Coordinates(1, 2),
                currentSectorCoordinates=Coordinates(3, 4),
                energy=3000.0,
                shieldEnergy=500.0,
                remainingGameTime=12.5,
                remainingKlingons=5,
                remainingCommanders=1,
                torpedoCount=10,
                opTime=0.25,
            )
            events = {
                FutureEventType.TRACTOR_BEAM: types.SimpleNamespace(starDate=2510.0),
                FutureEventType.SUPER_NOVA: types.SimpleNamespace(starDate=2520.0),
                FutureEventType.COMMANDER_ATTACKS_BASE: types.SimpleNamespace(starDate=2530.0),
            }
            section._eventEngine = types.SimpleNamespace(getEvent=lambda evt: events[evt])
            section._valueTextObjects = [_TrackingText() for _ in section._statusProperties]
            section._opTimeLabelText = _TrackingText('OpTime:')
            section._opTimeValueText = _TrackingText()
            section._tBeamLabelText = _TrackingText('T Beam:')
            section._tBeamValueText = _TrackingText()
            section._sNovaLabelText = _TrackingText('SNova:')
            section._sNovaValueText = _TrackingText()
            section._cAttackLabelText = _TrackingText('CAttack:')
            section._cAttackValueText = _TrackingText()

            section.drawStatusValues()
            for t in section._valueTextObjects:
                t.resetCounts()
            for t in (
                section._opTimeValueText,
                section._tBeamValueText,
                section._sNovaValueText,
                section._cAttackValueText,
            ):
                t.resetCounts()

            # Repeated frame with unchanged GameState triggers zero writes.
            section.drawStatusValues()
            self.assertEqual(0, sum(t.textWrites for t in section._valueTextObjects))
            self.assertEqual(0, sum(t.colorWrites for t in section._valueTextObjects))
            self.assertEqual(0, section._opTimeValueText.textWrites)
            self.assertEqual(0, section._tBeamValueText.textWrites)
            self.assertEqual(0, section._sNovaValueText.textWrites)
            self.assertEqual(0, section._cAttackValueText.textWrites)

            # Changing energy and opTime updates only those two Text objects.
            section._gameState.energy = 2900.0
            section._gameState.opTime = 0.50
            section.drawStatusValues()
            self.assertEqual(1, sum(t.textWrites for t in section._valueTextObjects))
            self.assertEqual('2900', section._valueTextObjects[4].text)
            self.assertEqual(1, section._opTimeValueText.textWrites)
            self.assertEqual('0.50', section._opTimeValueText.text)

    def testDeviceStatusGuardsUnchangedRows(self):
        stubs = _ensure_stub_modules()
        with patch.dict(sys.modules, stubs):
            from pytrek.engine.devices.DeviceStatus import DeviceStatus
            from pytrek.engine.devices.DeviceType import DeviceType
            from pytrek.gui.DeviceStatusSection import DeviceStatusSection

            section = DeviceStatusSection.__new__(DeviceStatusSection)
            section._lineStartX = 0
            section._lineEndX = 100
            section._footerLineY = 0
            devices = {
                dt: types.SimpleNamespace(damage=0.0, deviceStatus=DeviceStatus.Up)
                for dt in DeviceType
            }
            section._devices = types.SimpleNamespace(getDevice=lambda deviceType: devices[deviceType])
            section._deviceTextRows = {
                dt: types.SimpleNamespace(
                    typeText=_TrackingText(str(dt)),
                    damageText=_TrackingText(),
                    statusText=_TrackingText(),
                )
                for dt in DeviceType
            }

            section._drawDevicesStatus()
            for row in section._deviceTextRows.values():
                row.damageText.resetCounts()
                row.statusText.resetCounts()

            section._drawDevicesStatus()
            self.assertEqual(
                0,
                sum(r.damageText.textWrites + r.statusText.textWrites + r.statusText.colorWrites for r in section._deviceTextRows.values()),
            )

            first_dt = next(iter(DeviceType))
            devices[first_dt].damage = 1.5
            devices[first_dt].deviceStatus = DeviceStatus.Damaged
            section._drawDevicesStatus()
            self.assertEqual(1, section._deviceTextRows[first_dt].damageText.textWrites)
            self.assertEqual(1, section._deviceTextRows[first_dt].statusText.textWrites)
            self.assertEqual(1, section._deviceTextRows[first_dt].statusText.colorWrites)

    def testWarpEffectGuardsUnchangedParticleCount(self):
        stubs = _ensure_stub_modules()
        with patch.dict(sys.modules, stubs):
            from pytrek.gui.WarpEffectSection import WarpEffectSection

            section = WarpEffectSection.__new__(WarpEffectSection)
            section.window = types.SimpleNamespace(width=800, height=600)
            section._emitter = types.SimpleNamespace(
                draw=lambda: None,
                can_reap=lambda: False,
                get_count=lambda: 12,
            )
            section._warpingText = _TrackingText('Warping: ')
            section.drawDebug = lambda: None

            with patch('pytrek.gui.WarpEffectSection.dimBackgroundForView'):
                section.on_draw()
                self.assertEqual(1, section._warpingText.textWrites)
                section._warpingText.resetCounts()

                section.on_draw()
                self.assertEqual(0, section._warpingText.textWrites)

                section._emitter.get_count = lambda: 7
                section.on_draw()
                self.assertEqual(1, section._warpingText.textWrites)
                self.assertEqual('Warping: 7', section._warpingText.text)


def suite() -> TestSuite:
    import unittest

    testSuite: TestSuite = TestSuite()
    testSuite.addTest(unittest.defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestTextRedrawGuards))
    return testSuite


if __name__ == '__main__':
    unitTestMain()
