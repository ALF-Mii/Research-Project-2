"""
Painterly-normal processor (M1).

Pure NumPy + Pillow so it can run in an ordinary Python interpreter, separate
from Substance Painter.  The plugin exports the active Texture Set's Base Color
and current composite Normal, calls this module through ``run.py`` as a
subprocess, then imports the produced PNG back into the project.

Pipeline:
    sRGB albedo -> linear luminance
    -> high-pass (value detail)
    -> style-shaped directional blur (brush strokes)
    -> breakup / grain / contrast
    -> height field -> Sobel gradients -> tangent-space normal
    -> whiteout blend over the existing normal
    -> optional DirectX green flip -> 8-bit PNG
"""

from __future__ import annotations

import os
import time

import numpy as np
from PIL import Image

try:  # run.py adds core/ to sys.path and imports the module directly
    from styles import resolve_style
except ImportError:  # imported as pn_tool.core.processor
    from .styles import resolve_style

# Rec. 709 luminance weights, applied in linear light.
_LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

# Height-slope to normal-tilt conversion.  Tuned so a 2K map at strength 1
# produces roughly a 30 degree tilt at the 99th percentile.  Scaled by the
# image's short edge in ``process`` to stay resolution independent.
_SLOPE_SCALE_PER_PIXEL = 9.0 / 2048.0


def _load_rgb(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
        return np.asarray(image, dtype=np.float32) / 255.0


def _load_normal(path):
    """Load a tangent-space normal map as unit vectors (OpenGL convention)."""
    encoded = _load_rgb(path)
    normal = encoded * 2.0 - 1.0
    # Treat invalid/zero pixels as flat so they do not inject noise.
    length = np.linalg.norm(normal, axis=2, keepdims=True)
    weak = length < 1e-4
    normal[weak[..., 0]] = (0.0, 0.0, 1.0)
    length = np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-6)
    return normal / length


def _srgb_to_linear(color):
    return np.where(
        color <= 0.04045,
        color / 12.92,
        ((color + 0.055) / 1.055) ** 2.4,
    ).astype(np.float32)


def _fft_blur(array, sigma_along, sigma_across=None, angle_deg=0.0):
    """Gaussian blur in the frequency domain.

    Circular boundaries avoid the hard edge lines a spatial kernel produces at
    the image border, which acts as the first, cheap seam fix.  When
    ``sigma_across`` differs from ``sigma_along`` the blur is anisotropic and
    rotated by ``angle_deg``, which is what turns value detail into strokes.
    """
    height, width = array.shape
    sigma_along = max(float(sigma_along), 0.0)
    if sigma_across is None:
        sigma_across = sigma_along
    sigma_across = max(float(sigma_across), 0.0)
    if sigma_along <= 1e-6 and sigma_across <= 1e-6:
        return array

    fy = np.fft.fftfreq(height).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(width).astype(np.float32)[None, :]

    if abs(sigma_across - sigma_along) > 1e-6:
        theta = np.deg2rad(angle_deg)
        along = fx * np.cos(theta) + fy * np.sin(theta)
        across = -fx * np.sin(theta) + fy * np.cos(theta)
        transfer = np.exp(
            -2.0 * np.pi ** 2
            * ((along * sigma_along) ** 2 + (across * sigma_across) ** 2)
        )
    else:
        transfer = np.exp(
            -2.0 * np.pi ** 2 * (sigma_along ** 2) * (fx * fx + fy * fy)
        )

    spectrum = np.fft.rfft2(array)
    blurred = np.fft.irfft2(spectrum * transfer, s=(height, width))
    return blurred.astype(np.float32)


def _noise(height, width, seed):
    rng = np.random.default_rng(seed)
    return rng.random((height, width), dtype=np.float32)


def _percentile_scale(array):
    return float(np.percentile(np.abs(array), 99.0)) + 1e-6


def _gradients(height, seam_fix):
    """Return ``(grad_x, grad_y)`` for the height field.

    With ``seam_fix`` the field is wrapped by a couple of pixels before
    differentiating and cropped afterwards.  Painter tiles UV shells, so a
    wrapped gradient keeps the normal detail continuous across the texture
    border instead of leaving a hard seam line where ``np.gradient`` would
    otherwise clamp at the edge.
    """
    if not seam_fix:
        grad_y, grad_x = np.gradient(height)
        return grad_x, grad_y

    pad = 2
    padded = np.pad(height, pad, mode="wrap")
    grad_y, grad_x = np.gradient(padded)
    return grad_x[pad:-pad, pad:-pad], grad_y[pad:-pad, pad:-pad]


def process(params):
    """Run the pipeline and write ``params['out']``.  Returns a result dict."""
    started = time.perf_counter()

    albedo = _load_rgb(params["albedo"])
    height_px, width_px, _ = albedo.shape
    short_edge = float(min(height_px, width_px))

    luminance = _srgb_to_linear(albedo) @ _LUMA

    style = resolve_style(params.get("style", "Oil"))
    detail_scale = float(params.get("detail_scale", 1.0))
    angle = float(params.get("angle", 0.0))
    stroke_scale = float(params.get("stroke_scale", 1.0))

    radius = max(1.0, style["radius"] * short_edge * detail_scale)
    low = _fft_blur(luminance, radius)
    detail = luminance - low

    # Shape the detail into elongated strokes.  A long blur along the stroke
    # direction plus a wider blur across it merges edges into brush-like bands.
    sigma_along = max(0.5, radius * 0.45)
    sigma_across = max(0.5, radius * 0.45 * style["elongation"] * stroke_scale)
    detail = _fft_blur(detail, sigma_along, sigma_across, angle)

    detail /= _percentile_scale(detail)
    detail *= style["detail_gain"] * float(params.get("value_sensitivity", 1.0))

    breakup = max(style["breakup"], float(params.get("breakup", 0.0)) * 0.8)
    if breakup > 0.0:
        detail = np.sign(detail) * np.maximum(np.abs(detail) - breakup, 0.0)

    grain = style["grain"]
    if grain > 0.0:
        detail *= 1.0 + grain * (_noise(height_px, width_px, 17) - 0.5) * 2.0

    stipple = style["stipple"]
    if stipple > 0.0:
        dots = _noise(height_px, width_px, 29) < stipple
        detail *= dots.astype(np.float32)

    contrast = style["contrast"]
    if abs(contrast - 1.0) > 1e-3:
        detail = np.tanh(detail * contrast) / np.tanh(contrast)

    detail /= _percentile_scale(detail)
    height = np.clip(detail * float(params.get("strength", 1.0)), -4.0, 4.0)

    grad_x, grad_y = _gradients(height, bool(params.get("seam_fix", True)))

    # Convert the per-pixel height slope into a useful normal tilt.  The
    # gradient of a normalized height field shrinks as resolution grows, so
    # scale by the short edge to keep the effect equally visible at 512 px and
    # 2K (at 2K the scale is ~9, giving a ~30 degree tilt at the 99th
    # percentile for the default strength).
    slope_scale = _SLOPE_SCALE_PER_PIXEL * short_edge
    normal = np.stack(
        [-grad_x * slope_scale, grad_y * slope_scale, np.ones_like(grad_x)],
        axis=2,
    )
    normal /= np.maximum(
        np.linalg.norm(normal, axis=2, keepdims=True), 1e-6
    )

    base_normal_path = params.get("normal")
    blend = float(params.get("blend", 1.0))
    if base_normal_path and blend > 0.0 and os.path.isfile(base_normal_path):
        base = _load_normal(base_normal_path)
        combined = np.stack(
            [
                base[..., 0] + normal[..., 0] * blend,
                base[..., 1] + normal[..., 1] * blend,
                base[..., 2] * normal[..., 2],
            ],
            axis=2,
        )
        normal = combined / np.maximum(
            np.linalg.norm(combined, axis=2, keepdims=True), 1e-6
        )

    if params.get("directx", False):
        normal[..., 1] *= -1.0

    encoded = np.clip(normal * 0.5 + 0.5, 0.0, 1.0)
    output = (encoded * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(output, "RGB").save(params["out"], "PNG")

    if params.get("debug_height"):
        preview = np.clip(height / 8.0 + 0.5, 0.0, 1.0)
        preview = (preview * 255.0 + 0.5).astype(np.uint8)
        Image.fromarray(preview, "L").save(params["out"] + "_height.png", "PNG")

    return {
        "ok": True,
        "width": width_px,
        "height": height_px,
        "style": params.get("style", "Oil"),
        "seconds": round(time.perf_counter() - started, 3),
        "output": params["out"],
    }
