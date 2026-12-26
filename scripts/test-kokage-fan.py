"""No root, real systemd, or real sensor access required."""
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / 'config/includes.chroot'
fan = types.ModuleType('kokage_fan')
src = ROOT / 'usr/sbin/kokage-fan'
exec(compile(src.read_text(), str(src), 'exec'), vars(fan))


class FanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fan.SYS = Path(tmp.name)
        fan.PROFILE = fan.SYS / 'profile'
        fan.STATE = fan.SYS / 'state'
        self.dmi = fan.SYS / 'class/dmi/id'
        self.hw = fan.SYS / 'class/hwmon/hwmon3'
        self.smc = fan.SYS / 'devices/platform/applesmc.768'
        for folder in (self.dmi, self.hw, self.smc):
            folder.mkdir(parents=True)
        (self.dmi / 'sys_vendor').write_text('Apple Inc.')
        (self.dmi / 'product_name').write_text('MacBookPro12,1')
        (self.hw / 'name').write_text('coretemp')
        self.temp = self.hw / 'temp1_input'
        self.temp.write_text('45000')
        for k, v in dict(min=1299, max=6199, input=1350, manual=0).items():
            (self.smc / ('fan1_' + k)).write_text(str(v))
        self.floor = self.smc / 'fan1_min'

    def test_curves(self):
        for mode in fan.CURVES:
            values = [fan.target(mode, x / 10, 1700, 6199) for x in range(1, 1101)]
            self.assertEqual(sorted(values), values)
            self.assertEqual((values[0], values[-1]), (1700, 6199))
        self.assertEqual(fan.target('balanced', 80, 1299, 6199), 4800)

    def test_reject_other_macs_and_pcs(self):
        for model in ('MacBookPro11,1', 'MacBookAir7,2', 'ThinkPad'):
            (self.dmi / 'product_name').write_text(model)
            with self.assertRaises(RuntimeError):
                fan.Controller('cool')
        self.assertEqual(fan.read(self.floor), '1299')

    def test_manual_and_multifan(self):
        manual = self.smc / 'fan1_manual'
        manual.write_text('1')
        with self.assertRaises(RuntimeError):
            fan.Controller('balanced')
        self.assertEqual(fan.read(manual), '1')
        manual.write_text('0')
        (self.smc / 'fan2_input').touch()
        with self.assertRaises(RuntimeError):
            fan.Controller('balanced')

    def test_hottest_core_and_fall_delay(self):
        second = self.hw / 'temp2_input'
        second.write_text('92000')
        c = fan.Controller('quiet')
        c.step()
        self.assertEqual(c.current, 6199)
        (self.smc / 'fan1_input').write_text('6100')
        second.write_text('30000')
        for _ in range(3):
            c.step()
        self.assertEqual(c.current, 6199)
        c.step()
        self.assertEqual(c.current, 5899)
        fan.restore()
        self.assertEqual(fan.read(self.floor), '1299')

    def test_bad_sensor(self):
        for value in ('', 'bad', '0', '200000', '-1000'):
            self.temp.write_text(value)
            with self.assertRaises((ValueError, RuntimeError)):
                fan.Controller('cool').step()
        self.assertFalse(fan.STATE.exists())

    def test_foreign_owner(self):
        c = fan.Controller('balanced')
        c.step()
        self.floor.write_text('2800')
        with self.assertRaises(RuntimeError):
            c.step()
        fan.restore()
        self.assertEqual(fan.read(self.floor), '2800')

    def test_no_fan_response(self):
        self.temp.write_text('81000')
        c = fan.Controller('balanced')
        with self.assertRaisesRegex(RuntimeError, '응답'):
            for _ in range(7):
                c.step()
        fan.restore()
        self.assertEqual(fan.read(self.floor), '1299')

    def test_kill_recovery(self):
        for value in ('3000', '4100'):
            self.floor.write_text(value)
            fan.save(fan.STATE, '1299 3000 4100')
            fan.restore()
            fan.restore()
            self.assertEqual(fan.read(self.floor), '1299')

    def test_sensor_disappears_while_running(self):
        fan.save(fan.PROFILE, 'cool')
        with patch.object(fan, 'check_other'), patch.dict(fan.os.environ, NOTIFY_SOCKET='mock'), \
             patch.object(fan, 'notify', side_effect=lambda _: self.temp.unlink()), \
             patch.object(fan.Event, 'wait', return_value=False), patch.object(fan.signal, 'signal'):
            with self.assertRaises(FileNotFoundError):
                fan.run()
        self.assertEqual(fan.read(self.floor), '1299')
        self.assertFalse(fan.STATE.exists())

    def test_auto_and_activation_failure(self):
        with patch.object(fan, 'systemctl', return_value=True) as ctl, patch.object(fan, 'check_other'):
            fan.configure('balanced')
            self.assertEqual(fan.read(fan.PROFILE), 'balanced')
            fan.configure('auto')
            self.assertFalse(fan.PROFILE.exists())
            ctl.assert_called_with('disable', '--now')
            ctl.side_effect = [True, RuntimeError(), True]
            with self.assertRaises(RuntimeError):
                fan.configure('quiet')
            self.assertFalse(fan.PROFILE.exists())


if __name__ == '__main__':
    unittest.main()
