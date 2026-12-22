"""0-input Custom Plot Recipes showcase (`CustomPlotsDemo`) for NEO JASP Python SDK.

Demonstrates all three core custom-plot patterns without closures or heavy plotting deps:
  1. Resizable SVG recipe (`demo_path_diagram`) with plain JSON `args` + custom UI `params`.
  2. Resizable PNG recipe (`demo_density_heatmap`) with an Arrow IPC `data` sidecar (`points`)
     that re-renders crisp pixels on resize and 300-DPI export.
  3. Non-resizable SVG recipe (`demo_fixed_badge`) opting out of default resize controls.
"""

from __future__ import annotations

import html
import math
from typing import Any

import numpy as np
import polars as pl
from pydantic import Field

import jasp


class CustomPlotsDemoOptions(jasp.OptionsModel):
    n_points: int = Field(default=600, ge=50, le=20_000)
    correlation: float = Field(default=0.65, ge=-0.95, le=0.95)
    seed: int = 42
    show_path_diagram: bool = True
    show_density_heatmap: bool = True
    show_fixed_badge: bool = True


# ── 1. Resizable SVG Recipe (plain JSON args + custom UI params) ─────────────


@jasp.plot_recipe(
    "demo_path_diagram",
    format="svg",
    resizable=True,
    params=[
        jasp.plot_param(
            "layout",
            "Layout",
            choices=[("horizontal", "Mediation (Triangle)"), ("tree", "Top-Down Tree"), ("circle", "Circular")],
            default="horizontal",
        ),
        jasp.plot_param("show_weights", "Show path coefficients", default=True),
        jasp.plot_param("accent_color", "Accent color", default="#1D4ED8", color=True),
    ],
)
def draw_demo_path_diagram(
    args: dict[str, Any],
    data: dict[str, pl.DataFrame],
    ctx: jasp.PlotRenderContext,
) -> str:
    w = max(240, int(ctx.width))
    h = max(160, int(ctx.height))
    bg = ctx.background
    fg = ctx.foreground
    muted = "#94A3B8" if ctx.is_dark else "#475569"
    node_fill = "#1E293B" if ctx.is_dark else "#F8FAFC"
    accent = str(ctx.params.get("accent_color") or "#1D4ED8")
    layout = str(ctx.params.get("layout") or "horizontal")
    show_weights = bool(ctx.params.get("show_weights", True))

    a_coef = float(args.get("a_coef", 0.55))
    b_coef = float(args.get("b_coef", 0.62))
    c_coef = float(args.get("c_coef", 0.24))
    n_pts = int(args.get("n_points", 600))

    if layout == "tree":
        pos = {
            "X": (w * 0.50, h * 0.22),
            "M": (w * 0.28, h * 0.62),
            "Y": (w * 0.72, h * 0.62),
        }
    elif layout == "circle":
        cx, cy = w * 0.50, h * 0.52
        rad = min(w, h) * 0.30
        pos = {
            "X": (cx + rad * math.cos(math.radians(210)), cy + rad * math.sin(math.radians(210))),
            "M": (cx + rad * math.cos(math.radians(90)), cy - rad * math.sin(math.radians(90))),
            "Y": (cx + rad * math.cos(math.radians(-30)), cy + rad * math.sin(math.radians(-30))),
        }
    else:
        pos = {
            "X": (w * 0.20, h * 0.68),
            "M": (w * 0.50, h * 0.26),
            "Y": (w * 0.80, h * 0.68),
        }

    box_w, box_h = min(116.0, w * 0.24), min(44.0, h * 0.18)
    edges = [
        ("X", "M", f"a = {a_coef:.2f}", -12.0),
        ("M", "Y", f"b = {b_coef:.2f}", -12.0),
        ("X", "Y", f"c' = {c_coef:.2f}", 18.0),
    ]
    labels = {"X": "Predictor (X)", "M": "Mediator (M)", "Y": "Outcome (Y)"}

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<defs>",
        f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{accent}"/>',
        "</marker>",
        "</defs>",
        f'<rect width="{w}" height="{h}" fill="{bg}"/>',
        f'<text x="{w / 2:.1f}" y="22" text-anchor="middle" font-family="sans-serif" font-size="12" fill="{muted}">'
        f'Mediation Path Recipe (N = {n_pts}, layout = {html.escape(layout)})</text>',
    ]

    for src, dst, coef_txt, label_dy in edges:
        x1, y1 = pos[src]
        x2, y2 = pos[dst]
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1.0
        pad = max(box_w, box_h) * 0.56
        sx = x1 + dx / dist * pad
        sy = y1 + dy / dist * pad
        ex = x2 - dx / dist * pad
        ey = y2 - dy / dist * pad
        parts.append(
            f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" '
            f'stroke="{accent}" stroke-width="2.2" marker-end="url(#arrow)"/>'
        )
        if show_weights:
            mx, my = (sx + ex) / 2.0, (sy + ey) / 2.0 + label_dy
            parts.append(
                f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="12" font-weight="600" fill="{fg}">'
                f"{html.escape(coef_txt)}</text>"
            )

    for key, (cx, cy) in pos.items():
        rx = cx - box_w / 2.0
        ry = cy - box_h / 2.0
        parts.append(
            f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{box_w:.1f}" height="{box_h:.1f}" rx="8" '
            f'fill="{node_fill}" stroke="{accent}" stroke-width="2"/>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{cy + 4:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="12" font-weight="600" fill="{fg}">'
            f"{html.escape(labels[key])}</text>"
        )

    parts.append("</svg>")
    return "\n".join(parts)


# ── 2. Resizable PNG Recipe (Arrow data sidecar + crisp DPI-aware raster) ────


def _colormap_lut(palette: str) -> np.ndarray:
    """Return a (256, 3) uint8 RGB lookup table for smooth bivariate density shading."""
    t = np.linspace(0.0, 1.0, 256)
    if palette == "plasma":
        stops = np.array(
            [
                [13, 8, 135],
                [126, 3, 168],
                [204, 71, 120],
                [248, 149, 64],
                [240, 249, 33],
            ],
            dtype=np.float64,
        )
    elif palette == "blues":
        stops = np.array(
            [
                [247, 251, 255],
                [198, 219, 239],
                [107, 174, 214],
                [33, 113, 181],
                [8, 48, 107],
            ],
            dtype=np.float64,
        )
    else:  # viridis
        stops = np.array(
            [
                [68, 1, 84],
                [59, 82, 139],
                [33, 145, 140],
                [94, 201, 98],
                [253, 231, 37],
            ],
            dtype=np.float64,
        )
    xp = np.linspace(0.0, 1.0, len(stops))
    rgb = np.stack([np.interp(t, xp, stops[:, c]) for c in range(3)], axis=-1)
    return np.clip(np.round(rgb), 0, 255).astype(np.uint8)


@jasp.plot_recipe(
    "demo_density_heatmap",
    format="png",
    resizable=True,
    params=[
        jasp.plot_param("palette", "Color palette", choices=["viridis", "plasma", "blues"], default="viridis"),
        jasp.plot_param("bandwidth", "KDE bandwidth", default=0.45, min=0.15, max=1.20, step=0.05),
        jasp.plot_param("show_points", "Overlay points", default=True),
    ],
)
def draw_demo_density_heatmap(
    args: dict[str, Any],
    data: dict[str, pl.DataFrame],
    ctx: jasp.PlotRenderContext,
) -> bytes:
    pts = data["points"]
    x = pts.get_column("x").to_numpy().astype(np.float64)
    y = pts.get_column("y").to_numpy().astype(np.float64)

    pw = max(64, ctx.pixel_width)
    ph = max(64, ctx.pixel_height)
    pad = max(12, int(round(min(pw, ph) * 0.08)))
    plot_w = max(32, pw - 2 * pad)
    plot_h = max(32, ph - 2 * pad)

    x_min, x_max = float(args.get("x_min", -3.5)), float(args.get("x_max", 3.5))
    y_min, y_max = float(args.get("y_min", -3.5)), float(args.get("y_max", 3.5))
    bw = max(0.10, float(ctx.params.get("bandwidth", 0.45)))
    palette = str(ctx.params.get("palette") or "viridis")
    show_points = bool(ctx.params.get("show_points", True))

    # Fast separable 2D histogram + Gaussian convolution in pixel space (crisp at 300 DPI!).
    hist, _, _ = np.histogram2d(
        x,
        y,
        bins=[plot_w, plot_h],
        range=[[x_min, x_max], [y_min, y_max]],
    )
    grid = hist.T[::-1, :]  # (plot_h, plot_w), y increasing upward

    sig_x = max(1.0, bw / (x_max - x_min) * plot_w)
    sig_y = max(1.0, bw / (y_max - y_min) * plot_h)

    def _gauss_1d(arr: np.ndarray, sigma: float, axis: int) -> np.ndarray:
        rad = max(1, min(int(math.ceil(3.0 * sigma)), 96))
        kx = np.arange(-rad, rad + 1, dtype=np.float64)
        kern = np.exp(-0.5 * (kx / sigma) ** 2)
        kern /= kern.sum()
        padded = np.pad(arr, [(rad, rad) if a == axis else (0, 0) for a in range(2)], mode="edge")
        return np.apply_along_axis(lambda v: np.convolve(v, kern, mode="valid"), axis, padded)

    density = _gauss_1d(_gauss_1d(grid, sig_x, axis=1), sig_y, axis=0)
    dmax = float(density.max())
    norm = (density / dmax) if dmax > 0.0 else density
    idx = np.clip(np.round(norm * 255.0), 0, 255).astype(np.int32)
    lut = _colormap_lut(palette)

    bg_rgb = np.array([17, 24, 39], dtype=np.uint8) if ctx.is_dark else np.array([255, 255, 255], dtype=np.uint8)
    border_rgb = np.array([148, 163, 184], dtype=np.uint8) if ctx.is_dark else np.array([51, 65, 85], dtype=np.uint8)

    rgba = np.empty((ph, pw, 4), dtype=np.uint8)
    rgba[..., :3] = bg_rgb
    rgba[..., 3] = 255
    rgba[pad : pad + plot_h, pad : pad + plot_w, :3] = lut[idx]

    # Draw crisp 1-2px axis frame scaled with DPI.
    b = max(1, int(round(ctx.dpi / 96.0)))
    rgba[pad - b : pad, pad - b : pad + plot_w + b, :3] = border_rgb
    rgba[pad + plot_h : pad + plot_h + b, pad - b : pad + plot_w + b, :3] = border_rgb
    rgba[pad - b : pad + plot_h + b, pad - b : pad, :3] = border_rgb
    rgba[pad - b : pad + plot_h + b, pad + plot_w : pad + plot_w + b, :3] = border_rgb

    if show_points:
        dot_r = max(1, int(round(1.5 * ctx.dpi / 96.0)))
        px_coords = np.round((x - x_min) / (x_max - x_min) * (plot_w - 1)).astype(np.int32)
        py_coords = np.round((y_max - y) / (y_max - y_min) * (plot_h - 1)).astype(np.int32)
        dot_rgb = np.array([15, 23, 42], dtype=np.uint8) if palette == "blues" else np.array([255, 255, 255], dtype=np.uint8)
        for px, py in zip(px_coords, py_coords):
            if 0 <= px < plot_w and 0 <= py < plot_h:
                y0 = max(pad, pad + py - dot_r)
                y1 = min(pad + plot_h, pad + py + dot_r + 1)
                x0 = max(pad, pad + px - dot_r)
                x1 = min(pad + plot_w, pad + px + dot_r + 1)
                rgba[y0:y1, x0:x1, :3] = dot_rgb

    return jasp.rgba_array_to_png(rgba, dpi=ctx.dpi)


# ── 3. Non-Resizable SVG Recipe (opting out of resize UI) ────────────────────


@jasp.plot_recipe("demo_fixed_badge", format="svg", resizable=False)
def draw_demo_fixed_badge(
    args: dict[str, Any],
    data: dict[str, pl.DataFrame],
    ctx: jasp.PlotRenderContext,
) -> str:
    w, h = int(ctx.width), int(ctx.height)
    r_val = float(args.get("r", 0.0))
    n_pts = int(args.get("n_points", 0))
    bg = "#1E293B" if ctx.is_dark else "#EFF6FF"
    stroke = "#3B82F6"
    fg = ctx.foreground
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f'<rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="12" fill="{bg}" stroke="{stroke}" stroke-width="2"/>'
        f'<text x="20" y="34" font-family="sans-serif" font-size="13" font-weight="700" fill="{stroke}">'
        f"Fixed-Size Custom Recipe (resizable = False)</text>"
        f'<text x="20" y="58" font-family="sans-serif" font-size="12" fill="{fg}">'
        f"Sample r = {r_val:.3f} across N = {n_pts} simulated points</text>"
        f"</svg>"
    )


# ── 0-Input Demo Analysis ────────────────────────────────────────────────────


@jasp.analysis("CustomPlotsDemo")
def custom_plots_demo(opts: CustomPlotsDemoOptions) -> jasp.Report:
    report = jasp.Report()
    rng = np.random.default_rng(int(opts.seed))
    n = int(opts.n_points)
    rho = float(opts.correlation)

    x = rng.normal(0.0, 1.0, size=n)
    y = rho * x + math.sqrt(max(0.0, 1.0 - rho * rho)) * rng.normal(0.0, 1.0, size=n)
    sample_r = float(np.corrcoef(x, y)[0, 1])

    pts_df = pl.DataFrame({"x": x, "y": y})

    report.table(
        "recipe_summary",
        title="Custom Plot Recipes Summary",
        columns=[
            jasp.TableColumn(key="plot", label="Plot", type="string"),
            jasp.TableColumn(key="format", label="Format", type="string"),
            jasp.TableColumn(key="data_transport", label="Data Transport", type="string"),
            jasp.TableColumn(key="resizable", label="Resizable", type="string"),
        ],
        rows=[
            {"plot": "Path Diagram", "format": "svg", "data_transport": "JSON args", "resizable": "Yes"},
            {"plot": "Bivariate Density Heatmap", "format": "png", "data_transport": "JSON args + Arrow sidecar", "resizable": "Yes"},
            {"plot": "Fixed Summary Badge", "format": "svg", "data_transport": "JSON args", "resizable": "No (opt-out)"},
        ],
        footnotes=[{"id": "sim_note", "text": f"Simulated N = {n} points (target rho = {rho:.2f}, sample r = {sample_r:.3f})."}],
    )

    if opts.show_path_diagram:
        report.custom_plot(
            "path_diagram",
            "Mediation Path Diagram (SVG Recipe)",
            recipe="demo_path_diagram",
            args={
                "a_coef": round(0.55 + 0.15 * rho, 3),
                "b_coef": round(0.50 + 0.20 * rho, 3),
                "c_coef": round(sample_r * 0.4, 3),
                "n_points": n,
            },
            caption="Resizable SVG recipe with declarative layout, weight, and accent-color parameters.",
            width=480,
            height=280,
        )

    if opts.show_density_heatmap:
        report.custom_plot(
            "density_heatmap",
            "Bivariate Density Heatmap (PNG + Arrow Recipe)",
            recipe="demo_density_heatmap",
            args={"x_min": -3.5, "x_max": 3.5, "y_min": -3.5, "y_max": 3.5},
            data={"points": pts_df},
            caption="Resizable PNG recipe reading an Arrow sidecar; re-renders crisply on resize and 300-DPI export.",
            width=440,
            height=340,
        )

    if opts.show_fixed_badge:
        report.custom_plot(
            "fixed_badge",
            "Fixed-Size Summary Badge (Non-Resizable)",
            recipe="demo_fixed_badge",
            args={"r": sample_r, "n_points": n},
            width=380,
            height=80,
        )

    return report
