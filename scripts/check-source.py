"""Cross-platform source hygiene and CI boundary checks; no Linux build needed."""
import pathlib
import re
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parents[1]
errors = []
tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
for name in filter(None, tracked):
    path = root / name
    data = path.read_bytes()
    if path.suffix.lower() not in {".ttf", ".otf"} and (data.startswith(b"\xef\xbb\xbf") or b"\r\n" in data):
        errors.append(f"{name}: use UTF-8 without BOM and LF")
    if path.suffix.lower() in {".iso", ".img", ".qcow2", ".vdi", ".vmdk"}:
        errors.append(f"{name}: build images must not be tracked")
    if path.suffix in {".yml", ".yaml"}:
        text = data.decode()
        for action in re.findall(r"uses:\s*([^\s#]+)", text):
            # Local reusable workflow resolves to the caller's exact commit.
            if action == './.github/workflows/iso.yml' and (root / '.github/workflows/iso.yml').is_file():
                continue
            if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", action):
                errors.append(f"{name}: action must be pinned to a commit: {action}")
        if "runs-on: ubuntu-24.04" not in text:
            errors.append(f"{name}: require standard Ubuntu 24.04 runner")
if errors:
    print("\n".join(errors), file=sys.stderr)
    raise SystemExit(1)
print("PASS: tracked source encoding, artifact exclusions and pinned Ubuntu CI")
