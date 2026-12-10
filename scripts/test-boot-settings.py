import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
path = root / 'config/includes.chroot/usr/lib/kokage/boot-settings.py'
spec = importlib.util.spec_from_file_location('boot_settings', path)
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)


class BootTest(unittest.TestCase):
    def test_values(self):
        for args in [('hidden', '1', 'first'), ('menu', '30', 'last')]:
            self.assertIn('GRUB_TIMEOUT_STYLE=' + args[0], boot.policy(*args))
        for args in [('hidden', '0', 'first'), ('hidden', '31', 'last'), ('x;id', '1', 'first'), ('menu', '1', 'x')]:
            with self.assertRaises(ValueError):
                boot.policy(*args)

    def test_transaction(self):
        with tempfile.TemporaryDirectory() as directory:
            d = Path(directory)
            config, grub = d / 'local.cfg', d / 'grub.cfg'
            grub.write_text('original')
            desired = boot.policy('hidden', '1', 'first').encode()
            def good(target):
                target.write_text("menuentry 'Kokage' {\n}\nset timeout_style=hidden\nset timeout=1\n")
            def bad(target):
                target.write_text('broken')
            boot.transaction(config, grub, d, desired, good)
            self.assertEqual(config.read_bytes(), desired)
            new = grub.read_bytes()
            with self.assertRaises(ValueError):
                boot.transaction(config, grub, d, boot.policy('menu', '3', 'last').encode(), bad)
            self.assertEqual(grub.read_bytes(), new)
            self.assertEqual(config.read_bytes(), desired)
            boot.transaction(config, grub, d, None, good, restore=True)
            self.assertFalse(config.exists())

    def test_policy_auth(self):
        policy = ET.parse(root / 'config/includes.chroot/usr/share/polkit-1/actions/org.kokage.boot.policy')
        self.assertEqual([x.text for x in policy.findall('.//defaults/*')], ['auth_admin'] * 3)


if __name__ == '__main__':
    unittest.main()
