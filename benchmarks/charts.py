"""Pure-Python SVG chart and diagram generator for Case Study No. 12."""

from __future__ import annotations

import html
import math
from typing import Dict, List, Sequence, Tuple

PALETTE: Dict[str, str] = {
    "full_dp": "#c0392b",
    "length_filter_dp": "#d97706",
    "banded_dp": "#2563eb",
    "bucket_banded_dp": "#059669",
    "bucket_banded_osa": "#7c3aed",
}

LABELS: Dict[str, str] = {
    "full_dp": "Full DP (Baseline)",
    "length_filter_dp": "Length Filter + Full DP",
    "banded_dp": "Banded DP (Flat Scan)",
    "bucket_banded_dp": "Length Buckets + Banded DP",
    "bucket_banded_osa": "Length Buckets + Banded OSA",
}


def _svg_header(width: int, height: int, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{html.escape(title)}" '
        'style="font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif; '
        'background: #ffffff;">\n'
        f"<title>{html.escape(title)}</title>\n"
    )


def _format_num(val: float) -> str:
    if val >= 1000:
        return f"{val:,.0f}"
    if val >= 10:
        return f"{val:.1f}"
    if val >= 1:
        return f"{val:.2f}"
    return f"{val:.3f}"


def render_line_chart(
    *,
    title: str,
    subtitle: str,
    x_label: str,
    y_label: str,
    x_values: Sequence[float],
    series: Dict[str, Sequence[float]],
    log_x: bool = False,
    log_y: bool = False,
    width: int = 860,
    height: int = 480,
) -> str:
    """Render a multi-series labelled SVG line chart."""
    ml, mr, mt, mb = 84, 230, 72, 68
    pw = width - ml - mr
    ph = height - mt - mb

    def tx(x: float) -> float:
        return math.log10(x) if log_x else x

    def ty(y: float) -> float:
        return math.log10(max(y, 1e-6)) if log_y else y

    all_y = [v for vals in series.values() for v in vals]
    x_min_t, x_max_t = min(tx(x) for x in x_values), max(tx(x) for x in x_values)
    if x_max_t == x_min_t:
        x_max_t = x_min_t + 1.0

    y_min_raw = min(all_y)
    y_max_raw = max(all_y)
    if log_y:
        y_min_t = math.floor(ty(y_min_raw))
        y_max_t = math.ceil(ty(y_max_raw))
        if y_max_t == y_min_t:
            y_max_t += 1
    else:
        y_min_t = 0.0
        y_max_t = y_max_raw * 1.12 if y_max_raw > 0 else 1.0

    def map_x(x: float) -> float:
        return ml + (tx(x) - x_min_t) / (x_max_t - x_min_t) * pw

    def map_y(y: float) -> float:
        return mt + ph - (ty(y) - y_min_t) / (y_max_t - y_min_t) * ph

    out: List[str] = [_svg_header(width, height, title)]
    out.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff" rx="8"/>')
    out.append(
        f'<text x="{ml}" y="28" font-size="17" font-weight="700" fill="#0f172a">{html.escape(title)}</text>'
    )
    out.append(
        f'<text x="{ml}" y="48" font-size="12" fill="#475569">{html.escape(subtitle)}</text>'
    )

    # Horizontal gridlines & y-ticks
    if log_y:
        ticks_y = [10 ** p for p in range(int(y_min_t), int(y_max_t) + 1)]
        for yv in ticks_y:
            py = map_y(yv)
            out.append(f'<line x1="{ml}" y1="{py:.1f}" x2="{ml+pw}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
            out.append(
                f'<text x="{ml-10}" y="{py+4:.1f}" text-anchor="end" font-size="11" fill="#334155">{_format_num(yv)}</text>'
            )
    else:
        steps = 5
        for s in range(steps + 1):
            yv = y_min_t + (y_max_t - y_min_t) * s / steps
            py = map_y(yv)
            out.append(f'<line x1="{ml}" y1="{py:.1f}" x2="{ml+pw}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
            out.append(
                f'<text x="{ml-10}" y="{py+4:.1f}" text-anchor="end" font-size="11" fill="#334155">{_format_num(yv)}</text>'
            )

    # Vertical gridlines & x-ticks
    for xv in x_values:
        px = map_x(xv)
        out.append(f'<line x1="{px:.1f}" y1="{mt}" x2="{px:.1f}" y2="{mt+ph}" stroke="#f1f5f9" stroke-width="1"/>')
        lbl = f"{int(xv):,}" if float(xv).is_integer() else f"{xv}"
        out.append(
            f'<text x="{px:.1f}" y="{mt+ph+20}" text-anchor="middle" font-size="11" fill="#334155">{lbl}</text>'
        )

    # Axes
    out.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#334155" stroke-width="1.5"/>')
    out.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#334155" stroke-width="1.5"/>')

    # Axis labels
    out.append(
        f'<text x="{ml + pw/2:.1f}" y="{height - 16}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b">{html.escape(x_label)}</text>'
    )
    out.append(
        f'<text x="20" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b" transform="rotate(-90 20 {mt + ph/2:.1f})">{html.escape(y_label)}</text>'
    )

    # Series lines + markers
    dash_map = {
        "full_dp": "",
        "length_filter_dp": "6,3",
        "banded_dp": "",
        "bucket_banded_dp": "",
        "bucket_banded_osa": "4,3",
    }
    for name, ys in series.items():
        color = PALETTE.get(name, "#334155")
        pts = " ".join(f"{map_x(x):.1f},{map_y(y):.1f}" for x, y in zip(x_values, ys))
        dash = f' stroke-dasharray="{dash_map[name]}"' if dash_map.get(name) else ""
        out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5"{dash} points="{pts}"/>')
        for x, y in zip(x_values, ys):
            out.append(f'<circle cx="{map_x(x):.1f}" cy="{map_y(y):.1f}" r="3.8" fill="{color}" stroke="#ffffff" stroke-width="1"/>')

    # Legend
    lx = ml + pw + 18
    ly = mt + 10
    out.append(f'<rect x="{lx-8}" y="{ly-12}" width="204" height="{len(series)*26 + 22}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    for idx, name in enumerate(series.keys()):
        color = PALETTE.get(name, "#334155")
        cy = ly + 10 + idx * 26
        out.append(f'<line x1="{lx}" y1="{cy}" x2="{lx+20}" y2="{cy}" stroke="{color}" stroke-width="2.5"/>')
        out.append(f'<circle cx="{lx+10}" cy="{cy}" r="3.5" fill="{color}"/>')
        label = LABELS.get(name, name)
        out.append(f'<text x="{lx+28}" y="{cy+4}" font-size="11" fill="#0f172a">{html.escape(label)}</text>')

    out.append("</svg>\n")
    return "\n".join(out)


def render_grouped_bar_chart(
    *,
    title: str,
    subtitle: str,
    y_label: str,
    groups: Sequence[str],
    series: Dict[str, Sequence[float]],
    y_max_override: float | None = None,
    unit_suffix: str = "",
    width: int = 860,
    height: int = 440,
) -> str:
    """Render a labelled grouped SVG bar chart."""
    ml, mr, mt, mb = 78, 210, 72, 74
    pw = width - ml - mr
    ph = height - mt - mb

    all_y = [v for vals in series.values() for v in vals]
    y_max = y_max_override if y_max_override is not None else (max(all_y) * 1.15 if all_y else 1.0)

    def map_y(y: float) -> float:
        return mt + ph - (y / y_max) * ph

    out: List[str] = [_svg_header(width, height, title)]
    out.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff" rx="8"/>')
    out.append(f'<text x="{ml}" y="28" font-size="17" font-weight="700" fill="#0f172a">{html.escape(title)}</text>')
    out.append(f'<text x="{ml}" y="48" font-size="12" fill="#475569">{html.escape(subtitle)}</text>')

    for s in range(6):
        yv = y_max * s / 5
        py = map_y(yv)
        out.append(f'<line x1="{ml}" y1="{py:.1f}" x2="{ml+pw}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ml-10}" y="{py+4:.1f}" text-anchor="end" font-size="11" fill="#334155">{_format_num(yv)}{unit_suffix}</text>')

    out.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#334155" stroke-width="1.5"/>')
    out.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#334155" stroke-width="1.5"/>')
    out.append(
        f'<text x="20" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b" transform="rotate(-90 20 {mt + ph/2:.1f})">{html.escape(y_label)}</text>'
    )

    n_groups = len(groups)
    n_series = len(series)
    group_w = pw / max(1, n_groups)
    bar_w = min(34.0, (group_w * 0.74) / max(1, n_series))
    series_names = list(series.keys())
    fallback_colors = ["#2563eb", "#059669", "#7c3aed", "#d97706", "#c0392b"]

    for gi, g_label in enumerate(groups):
        gx = ml + gi * group_w + (group_w - n_series * bar_w) / 2
        for si, s_name in enumerate(series_names):
            val = series[s_name][gi]
            color = PALETTE.get(s_name, fallback_colors[si % len(fallback_colors)])
            bx = gx + si * bar_w
            by = map_y(val)
            bh = mt + ph - by
            out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w-2:.1f}" height="{max(1.0, bh):.1f}" fill="{color}" rx="2"/>')
            out.append(
                f'<text x="{bx + (bar_w-2)/2:.1f}" y="{by-5:.1f}" text-anchor="middle" font-size="9.5" fill="#1e293b">{_format_num(val)}</text>'
            )
        cx = ml + gi * group_w + group_w / 2
        out.append(
            f'<text x="{cx:.1f}" y="{mt+ph+22}" text-anchor="middle" font-size="11" font-weight="600" fill="#1e293b">{html.escape(g_label)}</text>'
        )

    lx = ml + pw + 16
    ly = mt + 10
    out.append(f'<rect x="{lx-8}" y="{ly-12}" width="188" height="{n_series*26 + 22}" fill="#f8fafc" stroke="#cbd5e1" rx="6"/>')
    for idx, s_name in enumerate(series_names):
        color = PALETTE.get(s_name, fallback_colors[idx % len(fallback_colors)])
        cy = ly + 10 + idx * 26
        out.append(f'<rect x="{lx}" y="{cy-6}" width="14" height="14" fill="{color}" rx="2"/>')
        label = LABELS.get(s_name, s_name)
        out.append(f'<text x="{lx+22}" y="{cy+5}" font-size="11" fill="#0f172a">{html.escape(label)}</text>')

    out.append("</svg>\n")
    return "\n".join(out)


def render_dp_band_diagram(width: int = 820, height: int = 340) -> str:
    """Render an educational diagram comparing Full DP vs Diagonal Banded DP + Early Abort."""
    out: List[str] = [_svg_header(width, height, "Full DP vs Banded DP Matrix Diagram")]
    out.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff" rx="8"/>')
    out.append('<text x="24" y="28" font-size="16" font-weight="700" fill="#0f172a">DP Cell Evaluation Space: Full O(m·n) vs Banded O(k·min(m,n)) with Early Abort (k=2)</text>')

    # Left grid: Full DP (8x8)
    cell = 26
    ox1, oy1 = 54, 72
    out.append('<text x="158" y="58" text-anchor="middle" font-size="13" font-weight="600" fill="#991b1b">Full DP: All 64 Cells Evaluated</text>')
    for i in range(8):
        for j in range(8):
            x, y = ox1 + j * cell, oy1 + i * cell
            out.append(f'<rect x="{x}" y="{y}" width="{cell-2}" height="{cell-2}" fill="#fee2e2" stroke="#f87171" rx="2"/>')

    # Middle grid: Banded DP (8x8, k=2)
    ox2, oy2 = 310, 72
    out.append('<text x="414" y="58" text-anchor="middle" font-size="13" font-weight="600" fill="#1e40af">Banded DP (|i-j| ≤ 2): 34 Cells</text>')
    for i in range(8):
        for j in range(8):
            x, y = ox2 + j * cell, oy2 + i * cell
            in_band = abs(i - j) <= 2
            fill = "#dbeafe" if in_band else "#f8fafc"
            stroke = "#2563eb" if in_band else "#e2e8f0"
            out.append(f'<rect x="{x}" y="{y}" width="{cell-2}" height="{cell-2}" fill="{fill}" stroke="{stroke}" rx="2"/>')

    # Right grid: Banded DP + Early Row Abort at row 4
    ox3, oy3 = 566, 72
    out.append('<text x="670" y="58" text-anchor="middle" font-size="13" font-weight="600" fill="#065f46">Banded + Early Abort (Row 3 min &gt; 2)</text>')
    for i in range(8):
        for j in range(8):
            x, y = ox3 + j * cell, oy3 + i * cell
            in_band = abs(i - j) <= 2
            if i <= 3 and in_band:
                fill = "#d1fae5" if i < 3 else "#fef08a"
                stroke = "#059669" if i < 3 else "#ca8a04"
            else:
                fill = "#f8fafc"
                stroke = "#e2e8f0"
            out.append(f'<rect x="{x}" y="{y}" width="{cell-2}" height="{cell-2}" fill="{fill}" stroke="{stroke}" rx="2"/>')
    out.append(f'<line x1="{ox3-6}" y1="{oy3 + 4*cell - 2}" x2="{ox3 + 8*cell + 4}" y2="{oy3 + 4*cell - 2}" stroke="#dc2626" stroke-width="2" stroke-dasharray="5,3"/>')
    out.append(f'<text x="{ox3 + 4*cell}" y="{oy3 + 8*cell + 22}" text-anchor="middle" font-size="11" font-weight="600" fill="#dc2626">Aborted after 18 cells (rows 4–7 skipped)</text>')

    out.append("</svg>\n")
    return "\n".join(out)
