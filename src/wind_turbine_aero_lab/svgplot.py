"""Minimal dependency-free SVG line charts.

Produces standalone SVG strings (no JavaScript, no external assets) for
the Cp-lambda curve, the power curve, and radial load distributions.
Charts are deterministic: the same data always yields the same SVG.
"""

import html
import math

_COLORS = ("#1D2A32", "#20A145", "#B3541E", "#3A6EA5", "#7A4E9E")


def _nice_ticks(lo: float, hi: float, target: int = 6):
    """Round axis ticks covering [lo, hi]."""
    if hi <= lo:
        hi = lo + 1.0
    span = hi - lo
    step0 = span / target
    mag = 10.0 ** math.floor(math.log10(step0))
    step = min((1, 2, 2.5, 5, 10), key=lambda m: abs(m * mag - step0)) * mag
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while v <= hi + 1e-9 and len(ticks) < 40:
        ticks.append(round(v, 10))
        v += step
    return ticks, step


def line_chart(series, title: str, x_label: str, y_label: str,
               width: int = 720, height: int = 420,
               x_min=None, x_max=None, y_min=None, y_max=None,
               hlines=()) -> str:
    """Render an SVG line chart.

    ``series`` is a list of (label, [(x, y), ...]). ``hlines`` is a list
    of (y, label) horizontal reference lines (e.g. the Betz limit).
    """
    xs = [x for _, pts in series for x, _ in pts]
    ys = [y for _, pts in series for _, y in pts]
    if not xs:
        raise ValueError("no data to plot")
    x0 = min(xs) if x_min is None else x_min
    x1 = max(xs) if x_max is None else x_max
    y0 = min(0.0, min(ys)) if y_min is None else y_min
    y1 = max(ys) if y_max is None else y_max
    for hy, _ in hlines:
        y1 = max(y1, hy)
    if y1 <= y0:
        y1 = y0 + 1.0
    pad_y = 0.05 * (y1 - y0)
    y1 += pad_y

    ml, mr, mt, mb = 70, 20, 44, 56
    pw, ph = width - ml - mr, height - mt - mb

    def sx(x):
        return ml + (x - x0) / (x1 - x0) * pw

    def sy(y):
        return mt + ph - (y - y0) / (y1 - y0) * ph

    xticks, _ = _nice_ticks(x0, x1)
    yticks, _ = _nice_ticks(y0, y1)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
           f'height="{height}" viewBox="0 0 {width} {height}">']
    out.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>')
    out.append(f'<text x="{width/2:.0f}" y="24" text-anchor="middle" '
               f'font-family="sans-serif" font-size="15" font-weight="bold" '
               f'fill="#1D2A32">{html.escape(title)}</text>')
    for t in yticks:
        y = sy(t)
        out.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" '
                   f'stroke="#e3e8eb" stroke-width="1"/>')
        out.append(f'<text x="{ml-6}" y="{y+4:.1f}" text-anchor="end" '
                   f'font-family="sans-serif" font-size="11" fill="#444444">'
                   f'{t:g}</text>')
    for t in xticks:
        x = sx(t)
        out.append(f'<text x="{x:.1f}" y="{mt+ph+18}" text-anchor="middle" '
                   f'font-family="sans-serif" font-size="11" fill="#444444">'
                   f'{t:g}</text>')
    out.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" '
               f'fill="none" stroke="#1D2A32" stroke-width="1.2"/>')
    for hy, label in hlines:
        y = sy(hy)
        out.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" '
                   f'stroke="#B3541E" stroke-width="1.2" stroke-dasharray="6,4"/>')
        out.append(f'<text x="{ml+pw-4}" y="{y-5:.1f}" text-anchor="end" '
                   f'font-family="sans-serif" font-size="11" fill="#B3541E">'
                   f'{html.escape(label)}</text>')
    for i, (label, pts) in enumerate(series):
        color = _COLORS[i % len(_COLORS)]
        points = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in pts)
        out.append(f'<polyline points="{points}" fill="none" '
                   f'stroke="{color}" stroke-width="2"/>')
        ly = mt + 14 + i * 16
        out.append(f'<line x1="{ml+10}" y1="{ly}" x2="{ml+34}" y2="{ly}" '
                   f'stroke="{color}" stroke-width="2"/>')
        out.append(f'<text x="{ml+40}" y="{ly+4}" font-family="sans-serif" '
                   f'font-size="11" fill="#1D2A32">{html.escape(label)}</text>')
    out.append(f'<text x="{ml+pw/2:.0f}" y="{height-10}" text-anchor="middle" '
               f'font-family="sans-serif" font-size="12" fill="#1D2A32">'
               f'{html.escape(x_label)}</text>')
    out.append(f'<text x="16" y="{mt+ph/2:.0f}" text-anchor="middle" '
               f'font-family="sans-serif" font-size="12" fill="#1D2A32" '
               f'transform="rotate(-90 16 {mt+ph/2:.0f})">'
               f'{html.escape(y_label)}</text>')
    out.append("</svg>")
    return "\n".join(out)
