"""
Substance Painter integration for the painterly-normal tool.

This module is only imported inside Painter.  It performs the round trip:

    export Base Color + current Normal  ->  processor subprocess  ->  import PNG
    ->  create/update a Normal-only fill layer with a paintable mask.

The heavy image math lives in ``core/processor.py`` and runs in an external
interpreter so Painter's bundled Python does not need NumPy or Pillow.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time

import substance_painter as sp
from substance_painter import colormanagement, export, layerstack, resource, textureset

from . import config

LAYER_NAME = "PN Painterly Normals"
GROUP_NAME = "PN Tool"
EXPORT_PRESET = "PN Tool Maps"


class PNError(RuntimeError):
    """A user-facing error for the dock log."""


def _log(logger, message):
    if logger is not None:
        try:
            logger(message)
        except Exception:
            pass
    try:
        import substance_painter.logging as logging

        logging.log(logging.INFO, logging.PYTHON_CHANNEL, "[PN Tool] " + str(message))
    except Exception:
        pass


def _texture_set_name(stack):
    try:
        return stack.material().name
    except Exception:
        return stack.name()


def _check_stack(stack):
    channels = stack.all_channels()
    required = {
        "BaseColor": textureset.ChannelType.BaseColor,
        "Normal": textureset.ChannelType.Normal,
    }
    missing = [name for name, kind in required.items() if kind not in channels]
    if missing:
        raise PNError(
            "This Texture Set is missing the {} channel(s). "
            "Add them in Texture Set Settings and re-bake if needed.".format(
                ", ".join(missing)
            )
        )


def _map_definition(map_name, map_type, filename):
    return {
        "channels": [
            {
                "destChannel": channel,
                "srcChannel": channel,
                "srcMapName": map_name,
                "srcMapType": map_type,
                "srcPath": "",
            }
            for channel in ("R", "G", "B")
        ],
        "fileName": filename,
        "parameters": {
            "bitDepth": "8",
            "dithering": False,
            "fileFormat": "png",
        },
    }


def _export_configuration(export_path, texture_set_name):
    maps = [
        _map_definition("basecolor", "documentMap", "$textureSet_PN_basecolor"),
        _map_definition("Normal_OpenGL", "virtualMap", "$textureSet_PN_normal_base"),
    ]
    return {
        "exportShaderParams": False,
        "exportPath": export_path,
        "defaultExportPreset": EXPORT_PRESET,
        "exportPresets": [{"name": EXPORT_PRESET, "maps": maps}],
        "exportList": [{"rootPath": texture_set_name}],
        "exportParameters": [{"parameters": {"paddingAlgorithm": "infinite"}}],
    }


def _clear_directory(path):
    if os.path.isdir(path):
        for entry in os.listdir(path):
            full = os.path.join(path, entry)
            try:
                if os.path.isdir(full):
                    shutil.rmtree(full)
                else:
                    os.remove(full)
            except OSError:
                pass
    else:
        os.makedirs(path, exist_ok=True)


def prepare(params, logger=None):
    """Export inputs and locate a processor interpreter.

    Returns a bundle dict consumed by :func:`process_only` and :func:`apply`.
    """
    if not sp.project.is_open():
        raise PNError("Open a Substance Painter project first.")

    stack = textureset.get_active_stack()
    _check_stack(stack)
    texture_set_name = _texture_set_name(stack)

    cache = config.cache_dir()
    export_dir = os.path.join(cache, "export")
    _clear_directory(export_dir)

    _log(logger, "Exporting Base Color + Normal from '{}' ...".format(texture_set_name))
    started = time.perf_counter()

    # Hide our own layer while exporting so re-applying does not feed the
    # previously generated painterly normal back into the blend.
    existing = _find_existing_layer(stack)
    restore_visibility = None
    if existing is not None:
        try:
            restore_visibility = existing.is_visible()
            existing.set_visible(False)
        except Exception:
            restore_visibility = None

    try:
        result = export.export_project_textures(
            _export_configuration(export_dir, texture_set_name)
        )
    except Exception as error:
        raise PNError("Export failed: {}".format(error))
    finally:
        if existing is not None and restore_visibility is not None:
            try:
                existing.set_visible(restore_visibility)
            except Exception:
                pass

    written = []
    for files in result.textures.values():
        written.extend(files)

    base_path = next(
        (path for path in written if "PN_basecolor" in os.path.basename(path)), None
    )
    normal_path = next(
        (path for path in written if "PN_normal_base" in os.path.basename(path)), None
    )
    if not base_path or not normal_path:
        raise PNError(
            "Export did not produce the expected maps. Got: {}".format(
                ", ".join(os.path.basename(path) for path in written) or "nothing"
            )
        )

    _log(
        logger,
        "Exported in {:.2f}s: {} + {}".format(
            time.perf_counter() - started,
            os.path.basename(base_path),
            os.path.basename(normal_path),
        ),
    )

    python_path = config.find_interpreter(params)
    if not python_path:
        raise PNError(
            "No Python interpreter with NumPy and Pillow was found.\n"
            "Install them (python -m pip install numpy pillow) or set the "
            "interpreter path in the PN Tool settings."
        )

    out_path = os.path.join(cache, "PN_painterly_normal.png")
    return {
        "albedo": base_path,
        "normal": normal_path,
        "out": out_path,
        "python": python_path,
        "texture_set": texture_set_name,
        "export_seconds": round(time.perf_counter() - started, 3),
    }


def process_only(bundle, params):
    """Run the processor subprocess.  Safe to call from a worker thread.

    Deliberately avoids UI/logging callbacks: this runs off the Qt main thread.
    """
    params_path = os.path.join(config.cache_dir(), "PN_params.json")
    result_path = os.path.join(config.cache_dir(), "PN_result.json")

    payload = {
        "albedo": bundle["albedo"],
        "normal": bundle["normal"],
        "out": bundle["out"],
        "style": params.get("style", "Oil"),
        "value_sensitivity": float(params.get("value_sensitivity", 1.0)),
        "detail_scale": float(params.get("detail_scale", 1.0)),
        "angle": float(params.get("angle", 0.0)),
        "stroke_scale": float(params.get("stroke_scale", 1.0)),
        "breakup": float(params.get("breakup", 0.0)),
        "strength": float(params.get("strength", 1.0)),
        "blend": float(params.get("blend", 1.0)),
        "directx": bool(params.get("directx", False)),
        "seam_fix": bool(params.get("seam_fix", True)),
        "debug_height": bool(params.get("debug_height", False)),
    }
    with open(params_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)

    run_script = os.path.join(os.path.dirname(__file__), "core", "run.py")
    try:
        completed = subprocess.run(
            [bundle["python"], run_script, params_path, result_path],
            capture_output=True,
            text=True,
            timeout=900,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise PNError("Could not run the processor: {}".format(error))

    result = {}
    if os.path.isfile(result_path):
        try:
            with open(result_path, "r", encoding="utf-8") as handle:
                result = json.load(handle)
        except ValueError:
            result = {}

    if not result.get("ok"):
        detail = result.get("error") or completed.stderr or completed.stdout
        raise PNError("Processor failed: {}".format(detail).strip())

    return result


def _import_texture(path, logger=None):
    try:
        imported = resource.import_project_resource(
            path, resource.Usage.TEXTURE, name=LAYER_NAME, group=GROUP_NAME
        )
    except Exception as error:
        _log(logger, "Import with default name failed ({}); retrying unique name.".format(error))
        unique = "{} {}".format(LAYER_NAME, time.strftime("%H%M%S"))
        imported = resource.import_project_resource(
            path, resource.Usage.TEXTURE, name=unique, group=GROUP_NAME
        )
    return imported.identifier()


def _find_existing_layer(stack):
    try:
        nodes = layerstack.get_root_layer_nodes(stack)
    except Exception:
        return None
    for node in nodes:
        try:
            if node.get_name() == LAYER_NAME and isinstance(node, layerstack.FillLayerNode):
                return node
        except Exception:
            continue
    return None


def _set_source(layer, resource_id):
    try:
        return layer.set_source(textureset.ChannelType.Normal, resource_id)
    except Exception:
        return layer.set_source(None, resource_id)


def _set_opacity(layer, value):
    for channel in (textureset.ChannelType.Normal, None):
        try:
            layer.set_opacity(value, channel)
            return True
        except Exception:
            continue
    return False


def apply(bundle, result, params, logger=None):
    """Import the generated map and create/update the Normal fill layer."""
    if not sp.project.is_open():
        raise PNError("The project was closed before the result could be applied.")

    out_path = bundle["out"]
    if not os.path.isfile(out_path):
        raise PNError("Processor did not write {}".format(out_path))

    stack = textureset.get_active_stack()
    _check_stack(stack)

    resource_id = _import_texture(out_path, logger)

    layer = _find_existing_layer(stack)
    created = layer is None
    if created:
        position = layerstack.InsertPosition.from_textureset_stack(stack)
        layer = layerstack.insert_fill(position)
        layer.set_name(LAYER_NAME)

    layer.active_channels = {textureset.ChannelType.Normal}
    source = _set_source(layer, resource_id)

    directx = bool(params.get("directx", False))
    colour_space = (
        colormanagement.NormalColorSpace.NormalXYZLeft
        if directx
        else colormanagement.NormalColorSpace.NormalXYZRight
    )
    try:
        source.set_color_space(colour_space)
    except Exception as error:
        _log(logger, "Could not set normal colour space: {}".format(error))

    _set_opacity(layer, float(params.get("opacity", 1.0)))

    if params.get("add_mask", True):
        try:
            if not layer.has_mask():
                layer.add_mask(layerstack.MaskBackground.White)
        except Exception as error:
            _log(logger, "Could not add layer mask: {}".format(error))

    try:
        layer.set_visible(True)
    except Exception:
        pass

    try:
        layerstack.set_selected_nodes([layer])
    except Exception:
        pass

    _log(
        logger,
        "{} '{}' on '{}' ({:.2f}s processor, {}x{})".format(
            "Created" if created else "Updated",
            LAYER_NAME,
            bundle["texture_set"],
            float(result.get("seconds", 0.0)),
            result.get("width", "?"),
            result.get("height", "?"),
        ),
    )
    return {
        "created": created,
        "layer": LAYER_NAME,
        "texture_set": bundle["texture_set"],
        "output": out_path,
        "width": result.get("width"),
        "height": result.get("height"),
        "processor_seconds": result.get("seconds"),
    }
