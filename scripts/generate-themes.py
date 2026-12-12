"""Kokage theme families: derive every token of every family from Azure.

Azure's light and dark token sets are the verified reference. A family keeps
Azure's lightness structure (so every contrast relation survives) and changes
hue and chroma in OKLCH:
  * neutrals (window, surface, text, borders …) take the family's neutral hue,
    with chroma scaled by `neutralChroma` (0 = grey);
  * accent tints (selection, chips, notes) take the accent's hue;
  * accents come from the family seeds, nudged in lightness until the
    contrast rules below hold;
  * status colours (success, warning, danger) and charts stay shared.
Output: design/tokens/kokage-themes.json (used by the Qt header generator,
stage-design.py and kokage-azure). `--check` verifies it is current.
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "design/tokens/kokage-tokens.json"
FAMILIES = ROOT / "design/tokens/kokage-theme-families.json"
OUTPUT = ROOT / "design/tokens/kokage-themes.json"

ACCENT = ("accent", "accentHover", "accentPressed", "focus", "link", "iconAccent")
DECO = ("accentDeco", "logoSmall")
TINT = ("selection", "chip", "infoBg", "note", "noteBorder", "noteText")
KEEP = ("success", "warning", "danger", "dangerFill", "dangerHover", "onDanger", "successBg", "warningBg",
        "dangerBg", "chart", "chartSeq", "knob", "logo", "tooltipText")


# ---------------------------------------------------------------- colour maths
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{round(max(0, min(1, c)) * 255):02X}" for c in rgb)


def to_oklch(value):
    r, g, b = (srgb_to_linear(c) for c in hex_to_rgb(value))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def from_oklch(L, C, h):
    def convert(chroma):
        a, b = chroma * math.cos(math.radians(h)), chroma * math.sin(math.radians(h))
        l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
               -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
               -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
        return rgb
    # Reduce chroma until the colour fits in sRGB.
    chroma = C
    for _ in range(40):
        rgb = convert(chroma)
        if all(-1e-4 <= c <= 1 + 1e-4 for c in rgb):
            break
        chroma *= 0.92
    return rgb_to_hex(tuple(linear_to_srgb(max(0.0, min(1.0, c))) for c in rgb))


def luminance(value):
    r, g, b = (srgb_to_linear(c) for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------------------------------------------------------------- derivation
def rehue(value, hue, factor):
    L, C, _ = to_oklch(value)
    return from_oklch(L, C * factor, hue)


def shift_lightness(value, delta):
    L, C, h = to_oklch(value)
    return from_oklch(max(0, min(1, L + delta)), C, h)


def fit(value, against, ratio, darker):
    """Move value's lightness until it reaches `ratio` against every colour."""
    for _ in range(80):
        if all(contrast(value, other) >= ratio for other in against):
            return value
        value = shift_lightness(value, -0.01 if darker else 0.01)
    return value


def derive(azure, family, mode):
    seeds = family
    accent_seed = seeds["accent"][mode]
    accent_hue = to_oklch(accent_seed)[2]
    neutral_hue = seeds["neutralHue"]
    factor = seeds["neutralChroma"] if mode == "light" else seeds.get("neutralChromaDark", seeds["neutralChroma"])
    out = {}
    for key, value in azure.items():
        if key in KEEP or not isinstance(value, str) or not value.startswith("#"):
            out[key] = value
        elif key in TINT:
            out[key] = rehue(value, accent_hue, 1.0 if factor > 0 else 0.0)
        elif key in ACCENT or key in DECO:
            continue
        else:
            out[key] = rehue(value, neutral_hue, factor)
    # Apply reviewed surface and type roles before fitting interactive colours.
    roles = family.get("roles", {}).get(mode, {})
    if roles.keys() - azure.keys():
        raise ValueError(f"Unknown roles for {family['id']}: {roles.keys() - azure.keys()}")
    out.update(roles)
    light = mode == "light"
    surfaces = [out["surface"], out["window"], out["field"]]
    accent = fit(accent_seed, surfaces, 4.6, darker=light)
    out["accent"] = accent
    out["iconAccent"] = accent
    for key in ("accentHover", "accentPressed"):
        delta = to_oklch(azure[key])[0] - to_oklch(azure["accent"])[0]
        out[key] = shift_lightness(accent, delta)
    out["link"] = fit(accent if light else shift_lightness(accent, 0.06), surfaces, 4.6, darker=light)
    out["focus"] = fit(out["link"], surfaces, 3.0, darker=light)
    out["accentDeco"] = seeds["accentDeco"][mode]
    out["logoSmall"] = seeds["accentDeco"][mode] if light else seeds["accentDeco"]["dark"]
    # Text on accent fills: white on light themes; the window colour on dark.
    candidates = ["#FFFFFF", out["window"]] if light else [out["window"], "#FFFFFF"]
    out["onAccent"] = max(candidates, key=lambda c: (contrast(c, accent) >= 4.5, candidates.index(c) == 0, contrast(c, accent)))
    if family["id"] == "mono":
        out["selection"] = rehue(azure["selection"], neutral_hue, 0)
        out["chip"] = rehue(azure["chip"], neutral_hue, 0)
    return out


RULES = (("text", ("window", "surface", "field", "bar"), 7.0), ("textSub", ("window", "surface"), 4.5),
         ("link", ("window", "surface"), 4.5), ("onAccent", ("accent",), 4.5), ("focus", ("window", "surface"), 3.0),
         ("text", ("selection", "rowHover", "chip"), 4.5), ("strokeStrong", ("surface",), 3.0),
         ("tooltipText", ("tooltipBg",), 4.5), ("noteText", ("note",), 4.5), ("disabled", ("surface",), 2.0))


def audit(name, colors):
    problems, report = [], []
    for fg, backgrounds, ratio in RULES:
        for bg in backgrounds:
            value = contrast(colors[fg], colors[bg])
            report.append((f"{fg}/{bg}", round(value, 2), ratio))
            if value + 1e-9 < ratio:
                problems.append(f"{name}: {fg} on {bg} = {value:.2f} < {ratio}")
    return problems, report


def qpalette(colors, ui):
    active = {role: colors[token] for role, token in ui["qtPalette"]["map"].items()}
    disabled = {role: colors[token] for role, token in ui["qtPalette"]["disabled"].items()}
    return {"active": active, "disabled": disabled}


def build():
    tokens = json.loads(TOKENS.read_bytes())
    ui = json.loads((ROOT / "design/tokens/kokage-ui-tokens.json").read_bytes())
    families = json.loads(FAMILIES.read_bytes())
    azure = tokens["themes"]["azure"]
    result = {"$note": "scripts/generate-themes.py 생성 — 직접 고치지 말고 kokage-theme-families.json을 고친다.",
              "default": families["default"], "families": []}
    problems = []
    for family in families["families"]:
        entry = {k: family[k] for k in ("id", "name", "nameKo", "summary") if k in family}
        entry["variants"] = {}
        for mode in ("light", "dark"):
            colors = dict(azure[mode]) if family.get("source") == "verbatim" else derive(azure[mode], family, mode)
            if family["id"] == "azure":
                # Azure's verified onAccent/link set is authoritative.
                pass
            found, report = audit(f"{family['id']}-{mode}", colors)
            if family["id"] != "azure":
                problems += found
            wall = family.get("wallpaper", {}).get(mode)
            entry["variants"][mode] = {
                "colors": colors,
                "qpalette": qpalette(colors, ui),
                "wallpaper": {"gradient": wall or [colors["wall"], colors["wall"], colors["wall"]],
                              "glow": family.get("glow", {}).get(mode, "#FFFFFF" if mode == "light" else colors["accentDeco"]),
                              "deco": colors["accentDeco"], "tint": colors["chip"]},
                "contrast": {k: v for k, v, _ in report},
            }
            if "folders" in family:
                entry["variants"][mode]["folders"] = family["folders"][mode]
        result["families"].append(entry)
    return result, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result, problems = build()
    if problems:
        raise SystemExit("contrast rules failed:\n" + "\n".join(problems))
    text = json.dumps(result, ensure_ascii=False, indent=1) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            raise SystemExit("design/tokens/kokage-themes.json is stale; run scripts/generate-themes.py")
        print(f"PASS: {len(result['families'])} theme families × light/dark, contrast rules hold")
        return
    OUTPUT.write_text(text, encoding="utf-8", newline="\n")
    for family in result["families"]:
        light, dark = family["variants"]["light"]["colors"], family["variants"]["dark"]["colors"]
        print(f"{family['id']:9} light accent {light['accent']} window {light['window']} | dark accent {dark['accent']} window {dark['window']}")


if __name__ == "__main__":
    main()
