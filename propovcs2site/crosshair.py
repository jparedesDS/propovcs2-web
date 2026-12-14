"""A picture of a player's crosshair drawn from their cvars (an inline SVG),
and its style for the crosshairs page's filter."""

from __future__ import annotations

import math

# cl_crosshaircolor 0-4: CS2's presets; 5: cl_crosshaircolor_r/g/b.
PRESETS = {0: (255, 0, 0), 1: (0, 255, 0), 2: (255, 255, 0), 3: (0, 0, 255), 4: (0, 255, 255)}
DEFAULTS = {"cl_crosshairsize": 5.0, "cl_crosshairthickness": 0.5, "cl_crosshairgap": 1.0,
            "cl_crosshaircolor": 1.0, "cl_crosshairdot": 0.0, "cl_crosshair_t": 0.0,
            "cl_crosshair_drawoutline": 0.0, "cl_crosshair_outlinethickness": 1.0}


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


def crosshair_svg(cvars: dict[str, str], size: int = 64, zoom: float = 48) -> str:
    """The crosshair centred in a `size` x `size` box; CS2's defaults for what
    is missing, everything kept inside the box. `zoom`: the box is that many
    units wide (smaller: closer; small tiles need it to show a pro's tiny one)."""
    unit = size / zoom  # 48: zoomed out (12/11/2026: the owner found 1/32 too close)
    c = size / 2
    thick = max(1.0, _num(cvars, "cl_crosshairthickness") * unit * 2)
    length = max(0.0, min(_num(cvars, "cl_crosshairsize") * unit * 2, c - 1))
    gap = max(0.0, min((_num(cvars, "cl_crosshairgap") + 4) * unit / 2, c - length - 1))
    colour = _colour(cvars)
    outline = ""
    if _num(cvars, "cl_crosshair_drawoutline") >= 1:
        width = max(0.5, _num(cvars, "cl_crosshair_outlinethickness") * unit)
        outline = f' stroke="#000" stroke-width="{width:.2f}"'
    arms = []
    if length > 0:
        half = thick / 2
        arms = [(c + gap, c - half, length, thick), (c - gap - length, c - half, length, thick),
                (c - half, c + gap, thick, length)]
        if _num(cvars, "cl_crosshair_t") < 1:
            arms.append((c - half, c - gap - length, thick, length))
    shapes = [f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{colour}"'
              f'{outline}/>' for x, y, w, h in arms]
    if _num(cvars, "cl_crosshairdot") >= 1:
        shapes.append(f'<circle cx="{c:.2f}" cy="{c:.2f}" r="{thick / 2:.2f}" fill="{colour}"'
                      f'{outline}/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}" role="img">{"".join(shapes)}</svg>')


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
