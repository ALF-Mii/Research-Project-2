"""
Dec 1 milestone bootstrap for ToonLightTool (UE 5.8).
Run inside Unreal Editor Python (with Editor Scripting Utilities enabled).

Creates:
- /Game/RP2/MPC_ToonLight (Material Parameter Collection)
- /Game/RP2/M_ToonLight (Unlit toon material driven by MPC)

Usage (UE Python console):
  exec(open(r"C:/Users/alfre/Documents/UnrealPainterlyLighting/Tools/build_dec1_slice.py").read())
"""

import unreal

ROOT = "/Game/RP2"
MPC_PATH = f"{ROOT}/MPC_ToonLight"
MAT_PATH = f"{ROOT}/M_ToonLight"


def ensure_dir(path: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def _set_scalar_param(mpc, name, default_value):
    # Preferred UE5 API
    if hasattr(mpc, "set_scalar_parameter_default_value"):
        mpc.set_scalar_parameter_default_value(name, float(default_value))
        return
    # Fallback: edit struct array
    params = list(mpc.get_editor_property("scalar_parameters"))
    found = False
    for p in params:
        try:
            pname = str(p.get_editor_property("parameter_name"))
        except Exception:
            pname = str(p.get_editor_property("parameter_info").get_editor_property("parameter_name"))
        if pname == name or pname == str(name):
            p.set_editor_property("default_value", float(default_value))
            found = True
            break
    if not found:
        param = unreal.CollectionScalarParameter()
        try:
            param.set_editor_property("parameter_name", unreal.Name(name))
        except Exception:
            pass
        param.set_editor_property("default_value", float(default_value))
        params.append(param)
    mpc.set_editor_property("scalar_parameters", params)


def _set_vector_param(mpc, name, default_value):
    if hasattr(mpc, "set_vector_parameter_default_value"):
        mpc.set_vector_parameter_default_value(name, default_value)
        return
    params = list(mpc.get_editor_property("vector_parameters"))
    found = False
    for p in params:
        try:
            pname = str(p.get_editor_property("parameter_name"))
        except Exception:
            pname = str(p.get_editor_property("parameter_info").get_editor_property("parameter_name"))
        if pname == name or pname == str(name):
            p.set_editor_property("default_value", default_value)
            found = True
            break
    if not found:
        param = unreal.CollectionVectorParameter()
        try:
            param.set_editor_property("parameter_name", unreal.Name(name))
        except Exception:
            pass
        param.set_editor_property("default_value", default_value)
        params.append(param)
    mpc.set_editor_property("vector_parameters", params)


def create_mpc():
    if unreal.EditorAssetLibrary.does_asset_exist(MPC_PATH):
        mpc = unreal.load_asset(MPC_PATH)
        unreal.log("RP2: MPC exists, ensuring parameters: " + MPC_PATH)
    else:
        factory = unreal.MaterialParameterCollectionFactoryNew()
        mpc = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name="MPC_ToonLight",
            package_path=ROOT,
            asset_class=unreal.MaterialParameterCollection,
            factory=factory,
        )
        unreal.log("RP2: Created MPC asset: " + MPC_PATH)

    _set_scalar_param(mpc, "LightIntensity", 1.0)
    _set_scalar_param(mpc, "ToonSteps", 3.0)
    _set_vector_param(mpc, "LightDirection", unreal.LinearColor(0.5, -0.7, 0.5, 1.0))
    _set_vector_param(mpc, "LightColor", unreal.LinearColor(1.0, 0.95, 0.85, 1.0))
    _set_vector_param(mpc, "ShadowColor", unreal.LinearColor(0.15, 0.18, 0.35, 1.0))

    unreal.EditorAssetLibrary.save_loaded_asset(mpc)
    unreal.log("RP2: MPC ready: " + MPC_PATH)
    return mpc


def _expr_class(*names):
    for name in names:
        cls = getattr(unreal, name, None)
        if cls is not None:
            return cls
    raise AttributeError("None of these Unreal expression classes exist: " + ", ".join(names))


def create_toon_material(mpc):
    mat = None
    if unreal.EditorAssetLibrary.does_asset_exist(MAT_PATH):
        unreal.log("RP2: Material exists, deleting to rebuild cleanly: " + MAT_PATH)
        try:
            if unreal.EditorAssetLibrary.delete_asset(MAT_PATH):
                unreal.log("RP2: Deleted old material.")
            else:
                unreal.log_warning("RP2: delete_asset returned False; will reuse existing asset.")
        except Exception as e:
            unreal.log_warning("RP2: delete failed, will reuse existing asset: " + str(e))

    if unreal.EditorAssetLibrary.does_asset_exist(MAT_PATH):
        mat = unreal.load_asset(MAT_PATH)
        unreal.log("RP2: Reusing existing material asset.")
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name="M_ToonLight",
            package_path=ROOT,
            asset_class=unreal.Material,
            factory=factory,
        )
        unreal.log("RP2: Created new material asset.")

    # Unlit
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)

    # Nodes
    light_dir_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -900, -200)
    light_dir_node.set_editor_property("collection", mpc)
    light_dir_node.set_editor_property("parameter_name", "LightDirection")

    light_color_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -900, 100)
    light_color_node.set_editor_property("collection", mpc)
    light_color_node.set_editor_property("parameter_name", "LightColor")

    shadow_color_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -900, 300)
    shadow_color_node.set_editor_property("collection", mpc)
    shadow_color_node.set_editor_property("parameter_name", "ShadowColor")

    intensity_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -900, 0)
    intensity_node.set_editor_property("collection", mpc)
    intensity_node.set_editor_property("parameter_name", "LightIntensity")

    steps_node = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -900, 500)
    steps_node.set_editor_property("collection", mpc)
    steps_node.set_editor_property("parameter_name", "ToonSteps")

    # World normal
    normal_cls = _expr_class("MaterialExpressionPixelNormalWS", "MaterialExpressionVertexNormalWS", "MaterialExpressionWorldNormal")
    normal_node = unreal.MaterialEditingLibrary.create_material_expression(mat, normal_cls, -900, -450)

    # Normalize light direction
    normalize_ld = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionNormalize, -650, -200)

    # Dot(normal, lightDir)
    dot = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -450, -300)

    # Saturate (clamp 0-1)
    saturate = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionSaturate, -250, -300)

    # Multiply by steps
    mul_steps = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionMultiply, -50, -300)

    # Floor for banding
    floor = unreal.MaterialEditingLibrary.create_material_expression(mat, _expr_class("MaterialExpressionFloor", "MaterialExpressionRound"), 150, -300)

    # Divide by steps
    div_steps = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionDivide, 350, -300)

    # Multiply by LightColor and intensity
    mul_color = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionMultiply, 550, -100)
    mul_intensity = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionMultiply, 750, -100)

    # Lerp between shadow and lit color using toon band
    lerp = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 950, 0)

    # Connections
    unreal.MaterialEditingLibrary.connect_material_expressions(light_dir_node, "", normalize_ld, "")
    unreal.MaterialEditingLibrary.connect_material_expressions(normal_node, "", dot, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(normalize_ld, "", dot, "B")
    unreal.MaterialEditingLibrary.connect_material_expressions(dot, "", saturate, "")
    unreal.MaterialEditingLibrary.connect_material_expressions(saturate, "", mul_steps, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(steps_node, "R", mul_steps, "B")
    unreal.MaterialEditingLibrary.connect_material_expressions(mul_steps, "", floor, "")
    unreal.MaterialEditingLibrary.connect_material_expressions(floor, "", div_steps, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(steps_node, "R", div_steps, "B")
    unreal.MaterialEditingLibrary.connect_material_expressions(light_color_node, "", mul_color, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(div_steps, "", mul_color, "B")
    unreal.MaterialEditingLibrary.connect_material_expressions(mul_color, "", mul_intensity, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(intensity_node, "R", mul_intensity, "B")
    unreal.MaterialEditingLibrary.connect_material_expressions(shadow_color_node, "", lerp, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(mul_intensity, "", lerp, "B")
    unreal.MaterialEditingLibrary.connect_material_expressions(div_steps, "", lerp, "Alpha")

    # Output to emissive (unlit)
    unreal.MaterialEditingLibrary.connect_material_property(lerp, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    unreal.MaterialEditingLibrary.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    unreal.log("RP2: Created material: " + MAT_PATH)
    return mat


def main():
    ensure_dir(ROOT)
    mpc = create_mpc()
    mat = create_toon_material(mpc)
    unreal.log("RP2: Dec 1 backend assets ready.")
    unreal.log("RP2: MPC=" + MPC_PATH)
    unreal.log("RP2: MAT=" + MAT_PATH)


if __name__ == "__main__":
    main()
