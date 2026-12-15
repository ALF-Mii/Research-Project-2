"""Build the painterly-normal effect stack directly in Substance 3D Painter.

The stack matches the native recipe used in the user's project:

    Fill layer (Normal channel only)
      -> Light generator (baked World Space Normal + Position maps)
      -> Blur Slope filter (above the generator, filtering its output)
      -> paintable layer mask

Nothing is exported or re-imported: the normal is computed by Painter itself,
so the result stays live and editable.  The legacy external processor in
``core/`` and the round trip in ``bridge.py`` are kept only as reference.
"""

from __future__ import annotations

import substance_painter as sp
from substance_painter import layerstack, resource, textureset

LAYER_NAME = "PN Painterly Normals"
MANUAL_PAINT_NAME = "PN Manual Paint (B/W strokes)"
MANUAL_NORMAL_NAME = "PN Manual Normals"

LIGHT_QUERIES = (
    "s:starterassets u:generator n:Light",
    "s:starter_assets u:generator n:Light",
    "u:generator n:Light",
    "n:Light",
)
BLUR_QUERIES = (
    "s:starterassets u:filter n:Blur Slope",
    "s:starter_assets u:filter n:Blur Slope",
    "u:filter n:Blur Slope",
    "u:filter n:Slope",
)
HEIGHT_TO_NORMAL_QUERIES = (
    "s:starterassets u:filter n:Height to Normal",
    "s:starter_assets u:filter n:Height to Normal",
    "u:filter n:Height to Normal",
    "n:Height to Normal",
)


class PNError(RuntimeError):
    """A user-facing error for the dock log."""


def _log(log, message):
    if log is not None:
        try:
            log(message)
        except Exception:
            pass


def _find_resource(queries, usage, preferred_names):
    """Find a stock resource by name/usage, tolerating query syntax changes."""
    for query in queries:
        try:
            candidates = resource.search(query)
        except Exception:
            continue
        for candidate in candidates:
            try:
                if (
                    candidate.gui_name() in preferred_names
                    and usage in candidate.usages()
                ):
                    return candidate
            except Exception:
                continue
        for candidate in candidates:
            try:
                if usage in candidate.usages():
                    return candidate
            except Exception:
                continue
    raise PNError(
        "Could not find the stock resource {} (tried: {}).".format(
            ", ".join(preferred_names), ", ".join(queries)
        )
    )


def _find_existing_layers(stack):
    """Return root-level nodes created by this tool."""
    found = []
    try:
        roots = layerstack.get_root_layer_nodes(stack)
    except Exception:
        return found
    for node in roots:
        try:
            if node.get_name() == LAYER_NAME:
                found.append(node)
        except Exception:
            continue
    return found


def _remove_existing(log, stack):
    for node in _find_existing_layers(stack):
        try:
            layerstack.delete_node(node)
            _log(log, "Removed previous '{}' layer.".format(LAYER_NAME))
        except Exception as error:
            _log(log, "Could not remove old layer: {}".format(error))


def _set_parameters(source, values, label, log):
    """Set procedural parameters, reporting unsupported names once."""
    try:
        known = set(source.get_parameters().keys())
    except Exception:
        known = set()
    accepted = {}
    for key, value in values.items():
        if known and key not in known:
            _log(log, "{}: parameter '{}' not found, skipped.".format(label, key))
            continue
        accepted[key] = value
    if not accepted:
        return
    try:
        source.set_parameters(accepted)
    except (TypeError, ValueError) as error:
        # A few stock resources expose integer parameters as bool on some
        # Painter versions.  Retry with ints for booleans.
        _log(log, "{}: retrying parameters as integers ({})".format(label, error))
        source.set_parameters(
            {key: int(value) if isinstance(value, bool) else value for key, value in accepted.items()}
        )


def _bind_mesh_maps(source, stack, log):
    """Point the generator's image inputs at the baked maps of this set."""
    mesh_set = stack.material()
    bindings = (
        ("world_space_normals", textureset.MeshMapUsage.WorldSpaceNormal, "World Space Normal"),
        ("position", textureset.MeshMapUsage.Position, "Position"),
    )
    try:
        inputs = list(source.image_inputs)
    except Exception:
        inputs = []
    _log(log, "Light image inputs: {}".format(inputs))

    # Report which baked maps exist on the Texture Set (helps diagnose flat output).
    available = []
    for name in (
        "AO", "BentNormals", "Curvature", "Height", "ID", "Normal",
        "Opacity", "Position", "Thickness", "WorldSpaceNormal",
    ):
        usage = getattr(textureset.MeshMapUsage, name, None)
        if usage is None:
            continue
        try:
            if mesh_set.get_mesh_map_resource(usage) is not None:
                available.append(name)
        except Exception:
            continue
    _log(log, "Baked mesh maps on '{}': {}".format(mesh_set.name, ", ".join(available) or "(none)"))

    input_set = set(inputs)
    for identifier, usage, label in bindings:
        if input_set and identifier not in input_set:
            _log(log, "Warning: Light input '{}' not exposed (available: {}).".format(identifier, inputs))
            # Still attempt to bind; some Painter versions omit inputs from the list.
        try:
            map_resource = mesh_set.get_mesh_map_resource(usage)
        except Exception:
            map_resource = None
        if map_resource is None:
            _log(log, "Warning: no baked {} map for this Texture Set (Light needs it).".format(label))
            continue
        try:
            source.set_source(identifier, map_resource)
            _log(log, "Bound {} mesh map to Light generator.".format(label))
        except Exception as error:
            _log(log, "Could not bind {} mesh map: {}".format(label, error))


def _set_layer_opacity(layer, opacity):
    normal = textureset.ChannelType.Normal
    try:
        layer.set_opacity(opacity, normal)
    except Exception:
        layer.set_opacity(opacity)


def apply(params, log=None):
    """Create/replace the native painterly-normal stack on the active set.

    ``params`` uses the flattened names produced by ``dock.collect_params``:
    normalised angles, Light/Blur Slope parameter values, opacity and mask flag.
    """
    if not sp.project.is_open():
        raise PNError("No Painter project is open.")

    stack = textureset.get_active_stack()
    light_resource = _find_resource(LIGHT_QUERIES, resource.Usage.GENERATOR, ("Light",))
    blur_resource = _find_resource(
        BLUR_QUERIES, resource.Usage.FILTER, ("Blur Slope",)
    )
    _log(log, "Using Light + Blur Slope starter assets.")

    _remove_existing(log, stack)

    with layerstack.ScopedModification("PN Painterly Normals"):
        position = layerstack.InsertPosition.from_textureset_stack(stack)
        layer = layerstack.insert_fill(position)
        layer.set_name(LAYER_NAME)
        # Limit the fill to the Normal channel so it does not touch Base Color
        # or any other channel of the Texture Set.
        try:
            layer.active_channels = {textureset.ChannelType.Normal}
        except Exception as error:
            _log(log, "Fill layer: could not restrict channels ({}).".format(error))

        # The generator is the content of the fill layer.  Filters are applied
        # to the effects *below* them, so the Blur Slope goes above it.
        generator = layerstack.insert_generator_effect(
            layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content),
            light_resource.identifier(),
        )
        light_source = generator.get_source()
        if light_source is None:
            raise PNError("Light generator did not create a procedural source.")
        _bind_mesh_maps(light_source, stack, log)
        _set_parameters(
            light_source,
            {
                "invert": int(params.get("invert", 1)),
                "Horizontal_Angle": float(params.get("horizontal_angle", 0.25)),
                "Vertical_Angle": float(params.get("vertical_angle", 0.25)),
                "Highlight_Glossiness": float(params.get("light_glossiness", 0.5)),
                "Highlight_Level": float(params.get("light_level", 0.0)),
                "light_attenuation": float(params.get("light_attenuation", 0.57)),
            },
            "Light",
            log,
        )

        blur = layerstack.insert_filter_effect(
            layerstack.InsertPosition.above_node(generator),
            blur_resource.identifier(),
        )
        blur_source = blur.get_source()
        if blur_source is None:
            raise PNError("Blur Slope filter did not create a procedural source.")
        _set_parameters(
            blur_source,
            {
                "intensity": float(params.get("blur_intensity", 0.6)),
                "intensity_divider": int(params.get("blur_divider", 1)),
                "mode_blend": int(params.get("blur_mode", 1)),
                "quality": float(params.get("blur_quality", 1.0)),
                "source_type": int(params.get("blur_source_type", 0)),
                "noise_blur": float(params.get("blur_noise_blur", 0.0)),
                "noise_level": float(params.get("blur_noise_level", 0.5)),
                "noise_contrast": float(params.get("blur_noise_contrast", 0.0)),
                "noise_scale": float(params.get("blur_noise_scale", 1.0)),
            },
            "Blur Slope",
            log,
        )

        # Restrict the effects to the Normal channel as well.
        for node, label in ((generator, "Light"), (blur, "Blur Slope")):
            try:
                node.active_channels = {textureset.ChannelType.Normal}
            except Exception as error:
                _log(log, "{}: could not restrict channels ({}).".format(label, error))

        if params.get("add_mask", True):
            layer.add_mask(layerstack.MaskBackground.White)

        _set_layer_opacity(layer, float(params.get("opacity", 1.0)))

    try:
        layerstack.set_selected_nodes([layer])
    except Exception:
        pass

    _log(log, "Created '{}' with Light -> Blur Slope -> mask.".format(LAYER_NAME))
    # Read the values back so the dock log shows whether they actually applied.
    for source, label, keys in (
        (light_source, "Light", ("invert", "Horizontal_Angle", "Vertical_Angle", "light_attenuation")),
        (blur_source, "Blur Slope", ("intensity", "source_type", "mode_blend", "quality")),
    ):
        try:
            values = source.get_parameters()
            summary = {key: values[key] for key in keys if key in values}
            _log(log, "{} applied: {}".format(label, summary))
        except Exception as error:
            _log(log, "{} read-back failed: {}".format(label, error))
    return layer


def create_manual_setup(params, log=None):
    """Create a real-time manual paint -> normal setup.

    Users paint grayscale strokes on the paint layer; a Height to Normal filter
    converts that into normal detail in real time.
    """
    if not sp.project.is_open():
        raise PNError("No Painter project is open.")

    stack = textureset.get_active_stack()
    h2n_resource = _find_resource(
        HEIGHT_TO_NORMAL_QUERIES, resource.Usage.FILTER, ("Height to Normal", "Height To Normal")
    )
    _log(log, "Using Height to Normal filter: {}".format(h2n_resource.gui_name()))

    # Remove previous manual layers.
    try:
        roots = layerstack.get_root_layer_nodes(stack)
    except Exception:
        roots = []
    for node in roots:
        try:
            if node.get_name() in (MANUAL_PAINT_NAME, MANUAL_NORMAL_NAME):
                layerstack.delete_node(node)
                _log(log, "Removed previous '{}'.".format(node.get_name()))
        except Exception:
            pass

    # Choose a paint channel: prefer Height if the set has it, else BaseColor.
    channels = stack.all_channels()
    paint_channel = textureset.ChannelType.Height if textureset.ChannelType.Height in channels else textureset.ChannelType.BaseColor
    paint_channel_name = "Height" if paint_channel == textureset.ChannelType.Height else "BaseColor"

    with layerstack.ScopedModification("PN Manual Normals"):
        # Paint layer where user paints strokes.
        paint_position = layerstack.InsertPosition.from_textureset_stack(stack)
        paint_layer = layerstack.insert_paint(paint_position)
        paint_layer.set_name(MANUAL_PAINT_NAME)
        try:
            paint_layer.active_channels = {paint_channel}
        except Exception as error:
            _log(log, "Paint layer: could not restrict channels ({}).".format(error))

        # Normal-only fill layer with Height to Normal filter.
        normal_position = layerstack.InsertPosition.above_node(paint_layer)
        normal_layer = layerstack.insert_fill(normal_position)
        normal_layer.set_name(MANUAL_NORMAL_NAME)
        try:
            normal_layer.active_channels = {textureset.ChannelType.Normal}
        except Exception as error:
            _log(log, "Normal layer: could not restrict channels ({}).".format(error))

        h2n = layerstack.insert_filter_effect(
            layerstack.InsertPosition.inside_node(normal_layer, layerstack.NodeStack.Content),
            h2n_resource.identifier(),
        )
        source = h2n.get_source()
        if source is not None:
            try:
                params_available = source.get_parameters()
                _log(log, "Height to Normal params: {}".format(list(params_available.keys())))
            except Exception:
                pass
            # Best-effort common params; unknown ones are skipped.
            _set_parameters(source, {
                "intensity": float(params.get("manual_intensity", 5.0)),
                "normal_format": 0,
            }, "Height to Normal", log)
        try:
            h2n.active_channels = {textureset.ChannelType.Normal}
        except Exception:
            pass

        if params.get("add_mask", True):
            normal_layer.add_mask(layerstack.MaskBackground.White)
        _set_layer_opacity(normal_layer, float(params.get("opacity", 1.0)))

    try:
        layerstack.set_selected_nodes([paint_layer])
    except Exception:
        pass

    _log(log, "Created manual setup.")
    _log(log, "Paint white/black strokes on '{}' ({} channel).".format(MANUAL_PAINT_NAME, paint_channel_name))
    _log(log, "The Height to Normal filter updates the normal in real time.")
    return paint_layer, normal_layer
