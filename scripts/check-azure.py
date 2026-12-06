"""Verify required palette contrast, vector safety and config apply/restore."""
import configparser
import importlib.util
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1] / 'config/includes.chroot'
palettes = json.loads((root / 'usr/share/kokage/azure/palettes.json').read_text(encoding='utf-8'))


def luminance(hexadecimal):
    channels = [int(hexadecimal[index:index+2], 16)/255 for index in (1, 3, 5)]
    values = [value/12.92 if value <= .04045 else ((value+.055)/1.055)**2.4 for value in channels]
    return sum(value*weight for value, weight in zip(values, (.2126, .7152, .0722)))


def contrast(first, second):
    a, b = sorted((luminance(first), luminance(second)))
    return (b+.05)/(a+.05)


for name, palette in palettes.items():
    for text in ('text', 'muted'):
        for background in ('window', 'surface', 'selection'):
            assert contrast(palette[text], palette[background]) >= 4.5, (name, text, background)
    for background in ('window', 'surface'):
        assert contrast(palette['link'], palette[background]) >= 4.5
        assert contrast(palette['focus'], palette[background]) >= 3
for path in root.rglob('*.svg'):
    ET.parse(path)
    text = path.read_text(encoding='utf-8')
    assert '<script' not in text and 'href="http' not in text and '<image' not in text
spec = importlib.util.spec_from_file_location('azure', root / 'usr/lib/kokage/azure.py')
azure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(azure)
azure.SHARE = root / 'usr/share/kokage/azure'
with tempfile.TemporaryDirectory() as temporary:
    home = Path(temporary)
    ob = home / '.config/openbox/rc.xml'
    ob.parent.mkdir(parents=True)
    ob.write_text('<openbox_config xmlns="http://openbox.org/3.4/rc"><theme><name>Original</name></theme><keyboard><keybind key="W-e"/></keyboard></openbox_config>')
    panel = home / '.config/lxqt/panel.conf'
    panel.parent.mkdir()
    panel.write_text('panels=panel1\n[panel1]\nposition=Bottom\n')
    original = {str(path.relative_to(home)): path.read_bytes() for path in home.rglob('*') if path.is_file()}
    with patch.dict('os.environ', {'DISPLAY': ''}):
        azure.apply('light', home)
        config = configparser.ConfigParser()
        config.read(home / '.config/lxqt/lxqt.conf')
        assert config['Palette']['window_color'] == '#F3F7FC'
        assert 'keybind' in ob.read_text()
        azure.restore(home)
    for relative, data in original.items():
        assert (home / relative).read_bytes() == data
    assert not (home / '.config/gtk-3.0/settings.ini').exists()
print('PASS: Light/Dark contrast, safe vectors, Qt root INI, preserved bindings and exact restore')
