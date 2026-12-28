"""Cross-platform source hygiene and CI boundary checks; no Linux build needed."""
import pathlib
import hashlib
import json
import re
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parents[1]
errors = []
references=json.loads((root/'design/reference/originals.json').read_text(encoding='utf-8'))['files'] if (root/'design/reference/originals.json').exists() else {}
reference_paths={'design/reference/'+name for name in references}
wallpapers = json.loads((root / 'themes/collections/sha256.json').read_bytes())
assert set(wallpapers) == {f'themes/collections/{family}-{mode}.png'
                           for family in ('lumen', 'shizuku') for mode in ('light', 'dark')}
tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
assert set(wallpapers).issubset(tracked)
for name in filter(None, tracked):
    path = root / name
    data = path.read_bytes()
    if name in wallpapers:
        if not data.startswith(b'\x89PNG\r\n\x1a\n') or hashlib.sha256(data).hexdigest() != wallpapers[name]:
            errors.append(f'{name}: wallpaper differs from manifest')
    elif name in reference_paths:
        expected=references[path.name]
        magic=b'\xff\xd8' if expected['format']=='JPEG' else b'\x89PNG\r\n\x1a\n'
        if not data.startswith(magic) or hashlib.sha256(data).hexdigest()!=expected['sha256']:
            errors.append(f'{name}: user original bytes must match reference manifest')
    elif path.suffix.lower() not in {".ttf", ".otf"} and (data.startswith(b"\xef\xbb\xbf") or b"\r\n" in data):
        errors.append(f"{name}: use UTF-8 without BOM and LF")
    if path.suffix.lower() in {".iso", ".img", ".qcow2", ".vdi", ".vmdk"}:
        errors.append(f"{name}: build images must not be tracked")
    if path.suffix in {".yml", ".yaml"}:
        text = data.decode()
        for action in re.findall(r"uses:\s*([^\s#]+)", text):
            # Local reusable workflow resolves to the caller's exact commit.
            if action in {'./.github/workflows/iso.yml', './.github/workflows/apt-repo.yml'} and (root / action).is_file():
                continue
            if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", action):
                errors.append(f"{name}: action must be pinned to a commit: {action}")
        if "runs-on: ubuntu-24.04" not in text:
            errors.append(f"{name}: require standard Ubuntu 24.04 runner")
if errors:
    print("\n".join(errors), file=sys.stderr)
    raise SystemExit(1)
print("PASS: tracked source encoding, artifact exclusions and pinned Ubuntu CI")
