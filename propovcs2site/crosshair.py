"""A player's crosshair: its share code read into CS2's commands, its picture
(an inline SVG) and its style for the crosshairs page's filter."""

from __future__ import annotations

import math
import re

# cl_crosshaircolor 0-4: CS2's presets; 5: cl_crosshaircolor_r/g/b.
PRESETS = {0: (255, 0, 0), 1: (0, 255, 0), 2: (255, 255, 0), 3: (0, 0, 255), 4: (0, 255, 255)}
DEFAULTS = {"cl_crosshairsize": 5.0, "cl_crosshairthickness": 0.5, "cl_crosshairgap": 1.0,
            "cl_crosshaircolor": 1.0, "cl_crosshairdot": 0.0, "cl_crosshair_t": 0.0,
            "cl_crosshair_drawoutline": 0.0, "cl_crosshair_outlinethickness": 1.0}


# A share code of CS2's 2026 crosshairs: "CS" and 44 characters, 32 bytes in base 57
# (the last character counts most). Worked out on 17/12/2026 from the codes that
# cybershoke.net shows next to their commands (58 of 58 alike):
#  0 sum of the rest   2-3 screen height   4 style (low 4 bits), 0x40 dot
#  5-8 colour RGBA   9-12 outline RGBA   13 thickness (low 6 bits), outline (high 2)
#  14-15 gap   16 length   17 spread limit   18-21 (from the lowest bit, 7 bits each)
#  split distance, inner split alpha (%), outer (% from 30), ratio (%)
CODE = re.compile(r"CS[A-HJ-Za-fhijkm-z2-9]{44}")
LETTERS = "ABCDEFGHJKLMNOPQRSTUVWXYZabcdefhijkmnopqrstuvwxyz23456789"
UNKNOWN = 0xB0  # bits of byte 4 never seen set (the T style must be one of them)


def _raw(code: str) -> bytes:
    """The code's 32 bytes; b"" for one that decode() does not read."""
    if not CODE.fullmatch(code or ""):
        return b""
    number = 0
    for letter in reversed(code[2:]):
        number = number * 57 + LETTERS.index(letter)
    if number.bit_length() > 256:
        return b""
    raw = number.to_bytes(32, "big")
    if sum(raw[1:]) & 0xFF != raw[0] or raw[1] != 1 or raw[4] & UNKNOWN:
        return b""
    return raw


def at_height(code: str, height: str) -> str:
    """The same crosshair for a `height` pixels high screen: cybershoke.net writes
    1080 in every code (69 of 69, 29/12/2026) whatever the player plays at, and
    the game scales by it. With the demo's height, its codes of an unchanged
    crosshair are the demo's to the letter (24 of 24)."""
    raw = bytearray(_raw(code))
    if not raw or not str(height).isdigit():
        return code
    raw[2:4] = int(height).to_bytes(2, "little")
    raw[0] = sum(raw[1:]) & 0xFF
    number, letters = int.from_bytes(raw, "big"), ""
    for _ in range(44):
        number, letter = divmod(number, 57)
        letters += LETTERS[letter]
    return "CS" + letters


def look(code: str) -> str | tuple:
    """What is seen of the crosshair, to tell a new one from the same one written
    again: not the screen height, nor a static one's (style 4) movement."""
    values = decode(code)
    if not values:
        return code
    still = values["cl_crosshairstyle"] == "4"
    return tuple(sorted((k, v) for k, v in values.items() if k != "cl_crosshair_screen_height"
                        and not (still and "_dynamic_" in k)))


def newest(demo: tuple[str, float], shoke: tuple[str, float]) -> tuple[str, str, float]:
    """(code, source, when) of the player's crosshair now, from their last demo's
    and cybershoke.net's (code, when): the newer one. A cybershoke code that
    cannot be read never takes a demo's place."""
    if not demo[0]:
        return (shoke[0], "cybershoke", shoke[1]) if shoke[0] else ("", "", 0.0)
    height = decode(demo[0]).get("cl_crosshair_screen_height", "")
    if (shoke[1] > demo[1] and height and decode(shoke[0])
            and look(shoke[0]) != look(demo[0])):
        return at_height(shoke[0], height), "cybershoke", shoke[1]
    return demo[0], "demo", demo[1]


def decode(code: str) -> dict[str, str]:
    """The code's commands; {} for an old or broken code, or one with something
    not known here: never a guess."""
    raw = _raw(code)
    if not raw:
        return {}
    split = int.from_bytes(raw[18:22], "little")
    values = {"cl_crosshairstyle": raw[4] & 0x0F, "cl_crosshairdot": raw[4] >> 6 & 1,
              "cl_crosshair_drawoutline": raw[13] >> 6, "cl_crosshair_length": raw[16],
              "cl_crosshair_thickness": raw[13] & 0x3F,
              "cl_crosshair_gap": int.from_bytes(raw[14:16], "little", signed=True),
              "cl_crosshaircolor": 5,
              **{f"cl_crosshaircolor_{c}": raw[5 + i] for i, c in enumerate("rgba")},
              **{f"cl_crosshairoutline_{c}": raw[9 + i] for i, c in enumerate("rgba")},
              "cl_crosshair_dynamic_spread_limit": raw[17],
              "cl_crosshair_dynamic_splitdist": split & 0x7F,
              "cl_crosshair_dynamic_splitalpha_innermod": (split >> 7 & 0x7F) / 100,
              "cl_crosshair_dynamic_splitalpha_outermod": (30 + (split >> 14 & 0x7F)) / 100,
              "cl_crosshair_dynamic_maxdist_splitratio": (split >> 21 & 0x7F) / 100,
              "cl_crosshair_screen_height": int.from_bytes(raw[2:4], "little")}
    return {key: f"{value:g}" for key, value in values.items()}


def _num(cvars: dict[str, str], key: str) -> float:
    try:
        value = float(str(cvars.get(key, "")).strip())
    except ValueError:
        return DEFAULTS.get(key, 0.0)
    return value if math.isfinite(value) else DEFAULTS.get(key, 0.0)  # "nan" and "inf" pass VALUE


def _colour(cvars: dict[str, str]) -> str:
    preset = int(_num(cvars, "cl_crosshaircolor"))
    if preset == 5:
        rgb = tuple(max(0, min(255, int(_num(cvars, f"cl_crosshaircolor_{c}")))) for c in "rgb")
    else:
        rgb = PRESETS.get(preset, PRESETS[1])
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def _paint(colour: str, alpha: str | None) -> str:
    """A shape's fill; see-through like the player's (0-255), when it is."""
    try:
        part = max(0.0, min(1.0, float(alpha) / 255))
    except (TypeError, ValueError):
        part = 1.0
    return f' fill="{colour}"' + (f' fill-opacity="{part:.2f}"' if part < 0.995 else "")


def crosshair_svg(cvars: dict[str, str], size: int = 64, zoom: float = 48) -> str:
    """The crosshair centred in a `size` x `size` box; CS2's defaults for what
    is missing, everything kept inside the box. `zoom`: the box is that many
    units wide (smaller: closer; small tiles need it to show a pro's tiny one)."""
    unit = size / zoom  # 48: zoomed out (12/11/2026: the owner found 1/32 too close)
    c = size / 2
    thick = max(1.0, _num(cvars, "cl_crosshairthickness") * unit * 2)
    length = max(0.0, min(_num(cvars, "cl_crosshairsize") * unit * 2, c - 1))
    gap = max(0.0, min((_num(cvars, "cl_crosshairgap") + 4) * unit / 2, c - length - 1))
    paint = _paint(_colour(cvars), cvars.get("cl_crosshaircolor_a"))
    arms = []
    if length > 0:
        half = thick / 2
        arms = [(c + gap, c - half, length, thick), (c - gap - length, c - half, length, thick),
                (c - half, c + gap, thick, length)]
        if _num(cvars, "cl_crosshair_t") < 1:
            arms.append((c - half, c - gap - length, thick, length))
    if _num(cvars, "cl_crosshairdot") >= 1:
        arms.append((c - thick / 2, c - thick / 2, thick, thick))  # square in the game too
    edges, outline = [], _num(cvars, "cl_crosshair_drawoutline")
    if outline >= 1:  # under the arms: 1 all around them, 2 only above and on the left
        edge = max(0.5, _num(cvars, "cl_crosshair_outlinethickness") * unit)
        far = edge if outline < 2 else 0.0
        edges = [(x - edge, y - edge, w + edge + far, h + edge + far) for x, y, w, h in arms]
    dark = _paint("#{:02x}{:02x}{:02x}".format(*(
        max(0, min(255, int(_num(cvars, f"cl_crosshairoutline_{k}")))) for k in "rgb")),
        cvars.get("cl_crosshairoutline_a"))
    shapes = [f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"{fill}/>'
              for rects, fill in ((edges, dark), (arms, paint)) for x, y, w, h in rects]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}" role="img">{"".join(shapes)}</svg>')


def crosshair_dark(cvars: dict[str, str]) -> bool:
    """A black crosshair with no light outline: it needs a paler tile to be seen."""
    colours = [_colour(cvars)]
    if _num(cvars, "cl_crosshair_drawoutline") >= 1:
        colours.append("#{:02x}{:02x}{:02x}".format(*(
            max(0, min(255, int(_num(cvars, f"cl_crosshairoutline_{k}")))) for k in "rgb")))
    return all(int(c[i:i + 2], 16) < 60 for c in colours for i in (1, 3, 5))


def crosshair_style(cvars: dict[str, str]) -> str:
    """"dot", "small", "classic" or "large" (CS2's default size, 5, is large)."""
    size = _num(cvars, "cl_crosshairsize") if "cl_crosshairsize" in cvars else 5.0
    if _num(cvars, "cl_crosshairdot") >= 1 and size <= 0.5:
        return "dot"
    if size <= 2:
        return "small"
    if size >= 4:
        return "large"
    return "classic"
