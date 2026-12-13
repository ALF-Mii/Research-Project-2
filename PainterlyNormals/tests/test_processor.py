"""Standalone checks for the painterly-normal processor.

Run with an interpreter that has NumPy + Pillow:
    python PainterlyNormals/tests/test_processor.py
"""

from __future__ import annotations

import os
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_DIR = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN_DIR)

from pn_tool.core import processor  # noqa: E402


def _synthetic_albedo(size=512):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    image = np.zeros((size, size, 3), dtype=np.float32)
    image[..., 0] = 0.25 + 0.10 * (x / size)
    image[..., 1] = 0.20 + 0.10 * (y / size)
    image[..., 2] = 0.30

    # Bright diagonal strokes, like painted albedo detail.
    for offset in range(-size, size, 48):
        band = np.abs((x - y) - offset) < 6
        image[band] = (0.85, 0.80, 0.72)

    return (np.clip(image, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def _write(path, array, mode="RGB"):
    Image.fromarray(array, mode).save(path)


def main():
    workdir = tempfile.mkdtemp(prefix="pn_test_")
    albedo_path = os.path.join(workdir, "albedo.png")
    normal_path = os.path.join(workdir, "base_normal.png")

    _write(albedo_path, _synthetic_albedo())
    flat = np.zeros((512, 512, 3), dtype=np.uint8)
    flat[..., 1] = 128
    flat[..., 2] = 255
    _write(normal_path, flat)

    common = {
        "albedo": albedo_path,
        "normal": normal_path,
        "style": "Oil",
        "value_sensitivity": 1.0,
        "detail_scale": 1.0,
        "angle": 0.0,
        "stroke_scale": 1.0,
        "breakup": 0.0,
        "strength": 1.0,
        "blend": 1.0,
        "debug_height": True,
    }

    outputs = {}
    for style in ("Oil", "Dry Brush", "Ink", "Chalk", "Soft Wash", "Stipple", "Oil + Chalk"):
        out = os.path.join(workdir, "out_{}.png".format(style.replace(" ", "_")))
        result = processor.process(dict(common, style=style, out=out))
        assert result["ok"], result
        assert os.path.isfile(out), out
        data = np.asarray(Image.open(out).convert("RGB"))
        assert data.shape == (512, 512, 3), data.shape
        spread = int(data[..., 0].max()) - int(data[..., 0].min())
        assert spread > 2, "{} produced a flat normal".format(style)
        outputs[style] = out
        print(
            "ok {:11s} {:.3f}s  x-range={}".format(
                style, result["seconds"], spread
            )
        )

    # DirectX must flip the green channel relative to OpenGL.
    gl_out = os.path.join(workdir, "gl.png")
    dx_out = os.path.join(workdir, "dx.png")
    processor.process(dict(common, out=gl_out, directx=False))
    processor.process(dict(common, out=dx_out, directx=True))
    gl = np.asarray(Image.open(gl_out).convert("RGB")).astype(np.int16)
    dx = np.asarray(Image.open(dx_out).convert("RGB")).astype(np.int16)
    assert np.array_equal(gl[..., 0], dx[..., 0]), "red channel changed"
    assert np.array_equal(gl[..., 2], dx[..., 2]), "blue channel changed"
    assert np.max(np.abs(gl[..., 1] - dx[..., 1])) > 10, "green was not flipped"
    print("ok DirectX green flip")

    height_preview = gl_out + "_height.png"
    assert os.path.isfile(height_preview), height_preview
    print("ok height preview")

    print("All processor checks passed:", workdir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
