"""
Brush style families for the painterly-normal processor.

A style is just a small set of numeric knobs consumed by
:mod:`pn_tool.core.processor`.  Keeping styles as parameter sets (instead of
hand-authored assets) means the library can grow to 25-30 presets later without
touching the processing code, and it ports directly into a Substance Designer
graph if/when a native SBSAR version is built.
"""

STYLE_ORDER = [
    "Oil",
    "Dry Brush",
    "Ink",
    "Chalk",
    "Soft Wash",
    "Stipple",
    "Oil + Chalk",
    "Ink + Wash",
]

# Fields:
#   radius       high-pass radius as a fraction of the image's short edge
#   elongation   anisotropic blur ratio across the stroke direction
#   detail_gain  multiplier applied to the extracted detail
#   breakup      dry-brush gap threshold (fraction of the 99th percentile)
#   grain        fine value noise amount
#   contrast     extra S-curve contrast on the height field
#   stipple      dot coverage (0 = off)
_STYLES = {
    "Oil": dict(
        radius=0.014, elongation=4.0, detail_gain=1.00,
        breakup=0.00, grain=0.06, contrast=1.05, stipple=0.0,
    ),
    "Dry Brush": dict(
        radius=0.010, elongation=3.0, detail_gain=1.10,
        breakup=0.30, grain=0.18, contrast=1.10, stipple=0.0,
    ),
    "Ink": dict(
        radius=0.007, elongation=2.0, detail_gain=1.30,
        breakup=0.10, grain=0.02, contrast=1.35, stipple=0.0,
    ),
    "Chalk": dict(
        radius=0.012, elongation=1.4, detail_gain=1.00,
        breakup=0.20, grain=0.35, contrast=1.00, stipple=0.0,
    ),
    "Soft Wash": dict(
        radius=0.024, elongation=3.0, detail_gain=0.70,
        breakup=0.00, grain=0.03, contrast=0.90, stipple=0.0,
    ),
    "Stipple": dict(
        radius=0.008, elongation=1.0, detail_gain=1.05,
        breakup=0.00, grain=0.05, contrast=1.05, stipple=0.45,
    ),
}

_MIXED = {
    "Oil + Chalk": ("Oil", "Chalk", 0.5),
    "Ink + Wash": ("Ink", "Soft Wash", 0.5),
}


def resolve_style(name):
    """Return a complete style dict for *name* (falls back to Oil)."""
    if name in _STYLES:
        return dict(_STYLES[name])

    mixed = _MIXED.get(name)
    if mixed:
        first, second, blend = mixed
        a, b = _STYLES[first], _STYLES[second]
        return {key: a[key] * (1.0 - blend) + b[key] * blend for key in a}

    return dict(_STYLES["Oil"])
