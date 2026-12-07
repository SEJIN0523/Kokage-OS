"""글자를 SVG 윤곽선 경로로 바꾸는 도구 (글자 로고 · 입력기 아이콘용).

fontTools만 쓴다. 결과물은 그림(로고 · 아이콘)이며 글꼴 파일을 배포하지 않는다.
글꼴 파일은 저장소에 넣지 않고 FONT_DIR(기본 ~/kokage-fonts 또는 환경 변수 KOKAGE_FONT_DIR)에서 찾는다.
  MPLUSRounded1c-ExtraBold.ttf    google/fonts ofl/mplusrounded1c (OFL 1.1)
  NotoSansKR-800.ttf, -500.ttf     google/fonts ofl/notosanskr NotoSansKR[wght].ttf 를 wght 고정 인스턴스로 (OFL 1.1)
  Pretendard-600.ttf               PretendardVariable.ttf wght=600 인스턴스 (OFL 1.1)
"""
import os
import pathlib

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONT_DIR = pathlib.Path(os.environ.get("KOKAGE_FONT_DIR", pathlib.Path.home() / "kokage-fonts"))
_fonts = {}


def available(name):
    return (FONT_DIR / name).exists()


def _font(name):
    if name not in _fonts:
        _fonts[name] = TTFont(str(FONT_DIR / name))
    return _fonts[name]


def text_path(font_name, s, size, x=0.0, baseline=0.0, tracking=0.0):
    """문자열 s를 크기 size(px)로, 기준선 (x, baseline)에서 시작하는 하나의 SVG path d로.
    tracking은 em 단위 자간. (d, 너비) 반환."""
    f = _font(font_name)
    upm = f["head"].unitsPerEm
    scale = size / upm
    cmap = f.getBestCmap()
    gs = f.getGlyphSet()
    hmtx = f["hmtx"]
    pen = SVGPathPen(gs)
    cx = x
    for i, ch in enumerate(s):
        gname = cmap.get(ord(ch))
        if gname is None:
            raise ValueError(f"{font_name}에 '{ch}' 글리프 없음")
        tp = TransformPen(pen, (scale, 0, 0, -scale, cx, baseline))
        gs[gname].draw(tp)
        cx += hmtx[gname][0] * scale
        if i < len(s) - 1:
            cx += tracking * size
    return pen.getCommands(), cx - x


def cap_height(font_name, size):
    f = _font(font_name)
    os2 = f["OS/2"]
    ch = getattr(os2, "sCapHeight", 0) or f["head"].unitsPerEm * 0.7
    return ch * size / f["head"].unitsPerEm


def x_height(font_name, size):
    f = _font(font_name)
    os2 = f["OS/2"]
    xh = getattr(os2, "sxHeight", 0) or f["head"].unitsPerEm * 0.5
    return xh * size / f["head"].unitsPerEm
