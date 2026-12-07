"""
Create a basic Editor Utility Widget for Dec 1 milestone.
Run inside Unreal Editor Python.
"""
import unreal

ROOT = "/Game/RP2"
NAME = "EUW_ToonLightTool"
PATH = f"{ROOT}/{NAME}"


def main():
    if unreal.EditorAssetLibrary.does_asset_exist(PATH):
        unreal.log("RP2: EUW exists, deleting to rebuild: " + PATH)
        try:
            unreal.EditorAssetLibrary.delete_asset(PATH)
        except Exception as e:
            unreal.log_warning("RP2: delete failed: " + str(e))

    factory = unreal.EditorUtilityWidgetBlueprintFactory()
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name=NAME,
        package_path=ROOT,
        asset_class=unreal.EditorUtilityWidgetBlueprint,
        factory=factory,
    )
    if not bp:
        unreal.log_error("RP2: Failed to create EUW blueprint")
        return

    try:
        tree = bp.widget_tree
        canvas = tree.construct_widget(unreal.CanvasPanel)
        tree.root_widget = canvas

        text = tree.construct_widget(unreal.TextBlock)
        try:
            text.set_text(unreal.Text("Light Intensity"))
        except Exception:
            text.set_editor_property("text", "Light Intensity")
        canvas.add_child_to_canvas(text)

        slider = tree.construct_widget(unreal.Slider)
        slider.set_editor_property("min_value", 0.0)
        slider.set_editor_property("max_value", 2.0)
        slider.set_editor_property("value", 1.0)
        slot = canvas.add_child_to_canvas(slider)
        try:
            slot.set_position(unreal.Vector2D(0.0, 30.0))
            slot.set_size(unreal.Vector2D(400.0, 40.0))
        except Exception:
            pass

        unreal.log("RP2: Basic widget tree created (slider + label).")
    except Exception as e:
        unreal.log_warning("RP2: EUW asset created but widget tree setup failed: " + str(e))
        import traceback
        unreal.log_warning(traceback.format_exc())

    try:
        unreal.EditorAssetLibrary.save_loaded_asset(bp)
    except Exception:
        unreal.EditorAssetLibrary.save_asset(PATH)
    unreal.log("RP2: EUW created: " + PATH)


if __name__ == "__main__":
    main()
