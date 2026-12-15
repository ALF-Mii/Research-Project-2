"""PySide6 dock widget for the PN Tool plugin (native Painter stack)."""

from __future__ import annotations

import math
import traceback

from PySide6 import QtCore, QtGui, QtWidgets

import substance_painter as sp

from . import bridge, config, native
from .core.styles import STYLE_ORDER


class AngleDial(QtWidgets.QWidget):
    """Circular slider for the Light generator's horizontal angle."""

    valueChanged = QtCore.Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 90.0
        self.setObjectName("PNToolAngleDial")
        self.setToolTip("Drag around the dial to set the light direction (0-360 deg).")
        self.setMouseTracking(True)
        self.setFixedSize(150, 150)

    def value(self):
        return self._value

    def setValue(self, value):
        value = float(value) % 360.0
        if abs(value - self._value) < 1e-6:
            return
        self._value = value
        self.update()
        self.valueChanged.emit(value)

    def paintEvent(self, event):  # noqa: N802 - Qt API
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        rect = QtCore.QRectF(self.rect()).adjusted(5, 5, -5, -5)
        center = rect.center()
        radius = min(rect.width(), rect.height()) / 2.0

        palette = self.palette()
        background = palette.color(QtGui.QPalette.Window)
        outline = palette.color(QtGui.QPalette.Mid)
        accent = palette.color(QtGui.QPalette.Highlight)

        painter.setPen(QtGui.QPen(outline, 1.5))
        painter.setBrush(QtGui.QBrush(background))
        painter.drawEllipse(rect)

        for degrees in range(0, 360, 45):
            radians = math.radians(degrees)
            outer = QtCore.QPointF(
                center.x() + radius * math.cos(radians),
                center.y() - radius * math.sin(radians),
            )
            inner_radius = radius * (0.86 if degrees % 90 == 0 else 0.92)
            inner = QtCore.QPointF(
                center.x() + inner_radius * math.cos(radians),
                center.y() - inner_radius * math.sin(radians),
            )
            painter.drawLine(inner, outer)

        radians = math.radians(self._value)
        tip = QtCore.QPointF(
            center.x() + radius * 0.72 * math.cos(radians),
            center.y() - radius * 0.72 * math.sin(radians),
        )
        painter.setPen(QtGui.QPen(accent, 4))
        painter.drawLine(center, tip)
        painter.setBrush(QtGui.QBrush(accent))
        painter.setPen(QtCore.Qt.NoPen)
        painter.drawEllipse(center, 5, 5)

        text = "{:.0f} deg".format(self._value)
        painter.setPen(palette.color(QtGui.QPalette.WindowText))
        painter.drawText(
            QtCore.QRectF(
                center.x() - radius,
                center.y() + radius * 0.35,
                radius * 2,
                radius * 0.5,
            ),
            QtCore.Qt.AlignCenter,
            text,
        )

    def _set_from_position(self, position):
        center = self.rect().center()
        dx = position.x() - center.x()
        dy = center.y() - position.y()
        self.setValue(math.degrees(math.atan2(dy, dx)) % 360.0)

    def mousePressEvent(self, event):  # noqa: N802 - Qt API
        if event.button() == QtCore.Qt.LeftButton:
            self._set_from_position(event.position())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # noqa: N802 - Qt API
        if event.buttons() & QtCore.Qt.LeftButton:
            self._set_from_position(event.position())
        super().mouseMoveEvent(event)

    def wheelEvent(self, event):  # noqa: N802 - Qt API
        step = 5.0 if event.angleDelta().y() > 0 else -5.0
        self.setValue(self._value + step)


class _ProcessThread(QtCore.QThread):
    done = QtCore.Signal(object)
    failed = QtCore.Signal(str)

    def __init__(self, bundle, params):
        super().__init__()
        self._bundle = bundle
        self._params = params

    def run(self):  # noqa: D401 - Qt entry point
        try:
            result = bridge.process_only(self._bundle, self._params)
        except Exception as error:  # pragma: no cover - surfaced in the UI
            self.failed.emit(str(error))
            return
        self.done.emit(result)


class PNDockWidget(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("PNToolDock")
        self.setWindowTitle("PN Tool")

        self._prefs = config.load_prefs()
        self._busy = False
        self._thread = None
        self._bundle = None
        self._pending_params = None
        self._build_ui()
        self.apply_settings(self._prefs)
        self._refresh_resolution()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header = QtWidgets.QLabel(
            "Native: Light + Blur Slope stack.  Legacy: converts Base Color value "
            "to a normal (white = raised/pink, black = recessed/blue)."
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        self.resolution_label = QtWidgets.QLabel("Texture Set: -")
        self.resolution_label.setStyleSheet("color: palette(mid);")
        layout.addWidget(self.resolution_label)

        mode_row = QtWidgets.QFormLayout()
        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItem("Legacy (Base Color -> Normal)", "legacy")
        self.mode_combo.addItem("Native (Light + Blur Slope) [experimental]", "native")
        mode_row.addRow("Mode", self.mode_combo)
        layout.addLayout(mode_row)

        # ---- native controls ----
        self.native_widget = QtWidgets.QWidget()
        native_layout = QtWidgets.QVBoxLayout(self.native_widget)
        native_layout.setContentsMargins(0, 0, 0, 0)
        native_layout.setSpacing(8)

        light_group = QtWidgets.QGroupBox("Light direction")
        light_layout = QtWidgets.QHBoxLayout(light_group)
        self.angle_dial = AngleDial()
        light_layout.addWidget(self.angle_dial)
        light_form = QtWidgets.QFormLayout()
        self.angle_spin = self._spin(0.0, 360.0, 1.0, 90.0)
        self.angle_spin.setSuffix(" deg")
        self.angle_spin.setWrapping(True)
        light_form.addRow("Horizontal", self.angle_spin)
        self.elevation_spin = self._spin(0.0, 360.0, 1.0, 90.0)
        self.elevation_spin.setSuffix(" deg")
        light_form.addRow("Vertical", self.elevation_spin)
        self.glossiness_spin = self._spin(0.0, 0.999, 0.01, 0.5)
        light_form.addRow("Highlight gloss", self.glossiness_spin)
        self.level_spin = self._spin(0.0, 1.0, 0.01, 0.0)
        light_form.addRow("Highlight level", self.level_spin)
        self.attenuation_spin = self._spin(0.0, 1.0, 0.01, 0.57)
        light_form.addRow("Attenuation", self.attenuation_spin)
        self.invert_check = QtWidgets.QCheckBox("Invert light")
        light_form.addRow("", self.invert_check)
        light_layout.addLayout(light_form, 1)
        native_layout.addWidget(light_group)

        blur_group = QtWidgets.QGroupBox("Blur Slope")
        blur_form = QtWidgets.QFormLayout(blur_group)
        self.blur_intensity_spin = self._spin(0.0, 1.0, 0.01, 0.6)
        blur_form.addRow("Intensity", self.blur_intensity_spin)
        self.blur_divider_combo = QtWidgets.QComboBox()
        for value in (1, 10, 100, 1000):
            self.blur_divider_combo.addItem(str(value), value)
        blur_form.addRow("Intensity divider", self.blur_divider_combo)
        self.blur_mode_combo = QtWidgets.QComboBox()
        self.blur_mode_combo.addItem("Blur", 1)
        self.blur_mode_combo.addItem("Min", 2)
        self.blur_mode_combo.addItem("Max", 3)
        blur_form.addRow("Blending mode", self.blur_mode_combo)
        self.blur_quality_spin = self._spin(0.0, 1.0, 0.01, 1.0)
        blur_form.addRow("Quality", self.blur_quality_spin)
        self.blur_source_combo = QtWidgets.QComboBox()
        self.blur_source_combo.addItem("Default Noise", 0)
        self.blur_source_combo.addItem("Previous Input", 1)
        self.blur_source_combo.addItem("Custom Noise", 2)
        blur_form.addRow("Source type", self.blur_source_combo)
        self.blur_noise_blur_spin = self._spin(0.0, 20.0, 0.1, 0.0)
        blur_form.addRow("Noise blur", self.blur_noise_blur_spin)
        self.blur_noise_level_spin = self._spin(0.0, 1.0, 0.01, 0.5)
        blur_form.addRow("Noise level", self.blur_noise_level_spin)
        self.blur_noise_contrast_spin = self._spin(0.0, 1.0, 0.01, 0.0)
        blur_form.addRow("Noise contrast", self.blur_noise_contrast_spin)
        self.blur_noise_scale_spin = self._spin(0.01, 16.0, 0.1, 1.0)
        blur_form.addRow("Noise scale", self.blur_noise_scale_spin)
        native_layout.addWidget(blur_group)
        layout.addWidget(self.native_widget)

        # ---- legacy controls ----
        self.legacy_widget = QtWidgets.QWidget()
        legacy_layout = QtWidgets.QVBoxLayout(self.legacy_widget)
        legacy_layout.setContentsMargins(0, 0, 0, 0)
        legacy_layout.setSpacing(8)
        legacy_group = QtWidgets.QGroupBox("Legacy (value -> normal)")
        legacy_form = QtWidgets.QFormLayout(legacy_group)
        self.legacy_style_combo = QtWidgets.QComboBox()
        for style in STYLE_ORDER:
            self.legacy_style_combo.addItem(style)
        legacy_form.addRow("Brush style", self.legacy_style_combo)
        self.legacy_strength_spin = self._spin(0.0, 5.0, 0.1, 1.5)
        legacy_form.addRow("Normal intensity", self.legacy_strength_spin)
        self.legacy_detail_spin = self._spin(0.1, 8.0, 0.1, 1.0)
        legacy_form.addRow("Detail scale", self.legacy_detail_spin)
        self.legacy_angle_spin = self._spin(0.0, 360.0, 1.0, 0.0)
        self.legacy_angle_spin.setSuffix(" deg")
        legacy_form.addRow("Direction", self.legacy_angle_spin)
        self.legacy_blend_spin = self._spin(0.0, 1.0, 0.05, 1.0)
        legacy_form.addRow("Blend with base", self.legacy_blend_spin)
        self.legacy_directx_check = QtWidgets.QCheckBox("DirectX normal map")
        legacy_form.addRow("", self.legacy_directx_check)
        legacy_layout.addWidget(legacy_group)
        self.legacy_widget.setVisible(False)
        layout.addWidget(self.legacy_widget)

        layer_group = QtWidgets.QGroupBox("Layer")
        layer_form = QtWidgets.QFormLayout(layer_group)
        self.opacity_spin = self._spin(0.0, 1.0, 0.05, 1.0)
        layer_form.addRow("Opacity", self.opacity_spin)
        self.mask_check = QtWidgets.QCheckBox("Add paintable layer mask")
        layer_form.addRow("", self.mask_check)
        layout.addWidget(layer_group)

        buttons = QtWidgets.QHBoxLayout()
        self.apply_button = QtWidgets.QPushButton("Apply")
        self.apply_button.setMinimumHeight(32)
        self.apply_button.clicked.connect(self._on_apply)
        self.manual_button = QtWidgets.QPushButton("Manual Setup")
        self.manual_button.setToolTip("Create a paint layer + Height to Normal filter for real-time manual stroke painting.")
        self.manual_button.clicked.connect(self._on_manual_setup)
        reset_button = QtWidgets.QPushButton("Reset")
        reset_button.clicked.connect(self._on_reset)
        buttons.addWidget(self.apply_button, 2)
        buttons.addWidget(self.manual_button)
        buttons.addWidget(reset_button)
        layout.addLayout(buttons)

        self.log_view = QtWidgets.QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(500)
        self.log_view.setMinimumHeight(110)
        layout.addWidget(self.log_view, 1)

        self.angle_spin.valueChanged.connect(self.angle_dial.setValue)
        self.angle_dial.valueChanged.connect(self._on_dial_changed)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)

    def _spin(self, minimum, maximum, step, value):
        box = QtWidgets.QDoubleSpinBox()
        box.setRange(minimum, maximum)
        box.setSingleStep(step)
        box.setDecimals(3 if step < 0.1 else 2)
        box.setValue(value)
        box.setKeyboardTracking(False)
        return box

    # --------------------------------------------------------------- prefs
    def _on_mode_changed(self):
        mode = self.mode_combo.currentData()
        self.native_widget.setVisible(mode == "native")
        self.legacy_widget.setVisible(mode == "legacy")

    def _on_dial_changed(self, value):
        if abs(self.angle_spin.value() - value) > 0.5:
            self.angle_spin.setValue(value)

    @staticmethod
    def _set_combo(combo, value):
        index = combo.findData(int(value))
        if index >= 0:
            combo.setCurrentIndex(index)

    def apply_settings(self, settings):
        mode = settings.get("mode", "legacy")
        index = self.mode_combo.findData(mode)
        if index >= 0:
            self.mode_combo.setCurrentIndex(index)
        self.angle_dial.setValue(float(settings.get("light_angle", 90.0)))
        self.angle_spin.setValue(float(settings.get("light_angle", 90.0)))
        self.elevation_spin.setValue(float(settings.get("light_elevation", 90.0)))
        self.glossiness_spin.setValue(float(settings.get("light_glossiness", 0.5)))
        self.level_spin.setValue(float(settings.get("light_level", 0.0)))
        self.attenuation_spin.setValue(float(settings.get("light_attenuation", 0.57)))
        self.invert_check.setChecked(bool(settings.get("light_invert", 1)))
        self.blur_intensity_spin.setValue(float(settings.get("blur_intensity", 0.6)))
        self._set_combo(self.blur_divider_combo, settings.get("blur_divider", 1))
        self._set_combo(self.blur_mode_combo, settings.get("blur_mode", 1))
        self.blur_quality_spin.setValue(float(settings.get("blur_quality", 1.0)))
        self._set_combo(self.blur_source_combo, settings.get("blur_source_type", 0))
        self.blur_noise_blur_spin.setValue(float(settings.get("blur_noise_blur", 0.0)))
        self.blur_noise_level_spin.setValue(float(settings.get("blur_noise_level", 0.5)))
        self.blur_noise_contrast_spin.setValue(float(settings.get("blur_noise_contrast", 0.0)))
        self.blur_noise_scale_spin.setValue(float(settings.get("blur_noise_scale", 1.0)))
        self.opacity_spin.setValue(float(settings.get("opacity", 1.0)))
        self.mask_check.setChecked(bool(settings.get("add_mask", True)))
        # legacy
        legacy_style = settings.get("legacy_style", "Oil")
        i = self.legacy_style_combo.findText(legacy_style)
        if i >= 0:
            self.legacy_style_combo.setCurrentIndex(i)
        self.legacy_strength_spin.setValue(float(settings.get("legacy_strength", 1.5)))
        self.legacy_detail_spin.setValue(float(settings.get("legacy_detail_scale", 1.0)))
        self.legacy_angle_spin.setValue(float(settings.get("legacy_angle", 0.0)))
        self.legacy_blend_spin.setValue(float(settings.get("legacy_blend", 1.0)))
        self.legacy_directx_check.setChecked(bool(settings.get("legacy_directx", False)))
        self._on_mode_changed()

    def collect_settings(self):
        """User-facing values saved to ``prefs.json``."""
        return {
            "mode": self.mode_combo.currentData(),
            "light_angle": self.angle_dial.value(),
            "light_elevation": self.elevation_spin.value(),
            "light_glossiness": self.glossiness_spin.value(),
            "light_level": self.level_spin.value(),
            "light_attenuation": self.attenuation_spin.value(),
            "light_invert": int(self.invert_check.isChecked()),
            "blur_intensity": self.blur_intensity_spin.value(),
            "blur_divider": int(self.blur_divider_combo.currentData()),
            "blur_mode": int(self.blur_mode_combo.currentData()),
            "blur_quality": self.blur_quality_spin.value(),
            "blur_source_type": int(self.blur_source_combo.currentData()),
            "blur_noise_blur": self.blur_noise_blur_spin.value(),
            "blur_noise_level": self.blur_noise_level_spin.value(),
            "blur_noise_contrast": self.blur_noise_contrast_spin.value(),
            "blur_noise_scale": self.blur_noise_scale_spin.value(),
            "opacity": self.opacity_spin.value(),
            "add_mask": self.mask_check.isChecked(),
            "legacy_style": self.legacy_style_combo.currentText(),
            "legacy_strength": self.legacy_strength_spin.value(),
            "legacy_detail_scale": self.legacy_detail_spin.value(),
            "legacy_angle": self.legacy_angle_spin.value(),
            "legacy_blend": self.legacy_blend_spin.value(),
            "legacy_directx": self.legacy_directx_check.isChecked(),
        }

    def collect_params(self):
        """Flattened values consumed by ``native.apply``."""
        params = self.collect_settings()
        params["horizontal_angle"] = params["light_angle"] / 360.0
        params["vertical_angle"] = params["light_elevation"] / 360.0
        params["invert"] = params["light_invert"]
        return params

    def collect_legacy_params(self):
        s = self.collect_settings()
        return {
            "style": s["legacy_style"],
            "value_sensitivity": 1.0,
            "detail_scale": s["legacy_detail_scale"],
            "angle": s["legacy_angle"],
            "stroke_scale": 1.0,
            "breakup": 0.0,
            "strength": s["legacy_strength"],
            "blend": s["legacy_blend"],
            "opacity": s["opacity"],
            "directx": s["legacy_directx"],
            "seam_fix": True,
            "add_mask": s["add_mask"],
            "debug_height": False,
        }

    def _save_prefs(self):
        try:
            self._prefs = config.save_prefs(self.collect_settings())
        except OSError as error:
            self.log("Could not save preferences: {}".format(error))

    # ------------------------------------------------------------- actions
    def _on_reset(self):
        self.apply_settings(config.DEFAULTS)
        self.log("Settings reset to defaults.")

    def _on_apply(self):
        if self._busy:
            return
        if not sp.project.is_open():
            QtWidgets.QMessageBox.warning(self, "PN Tool", "No project is open.")
            return
        self._save_prefs()
        mode = self.mode_combo.currentData()
        if mode == "legacy":
            self._apply_legacy()
        else:
            self._apply_native()

    def _apply_native(self):
        params = self.collect_params()
        self._set_busy(True)
        self.log("--- Apply (native stack) ---")
        try:
            native.apply(params, self.log)
            self.log("Done. Paint the layer mask with black to erase/localize.")
        except Exception as error:
            self._show_error(error)
        finally:
            self._set_busy(False)

    def _apply_legacy(self):
        params = self.collect_legacy_params()
        self._set_busy(True)
        self.log("--- Apply (legacy Base Color -> Normal) ---")
        try:
            bundle = bridge.prepare(params, self.log)
        except Exception as error:
            self._set_busy(False)
            self._show_error(error)
            return
        self._bundle = bundle
        self._pending_params = params
        self.log("Processing maps (external Python)...")
        self._thread = _ProcessThread(bundle, params)
        self._thread.done.connect(self._on_legacy_done)
        self._thread.failed.connect(self._on_legacy_failed)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_legacy_done(self, result):
        try:
            bridge.apply(self._bundle, result, self._pending_params, self.log)
            self.log("Done. Paint the layer mask with black to erase/localize.")
        except Exception as error:
            self._show_error(error)
        finally:
            self._thread = None
            self._set_busy(False)

    def _on_legacy_failed(self, message):
        self._thread = None
        self._set_busy(False)
        self._show_error(message)

    def _on_manual_setup(self):
        if not sp.project.is_open():
            QtWidgets.QMessageBox.warning(self, "PN Tool", "No project is open.")
            return
        self._save_prefs()
        params = self.collect_params()
        params["manual_intensity"] = 5.0
        self._set_busy(True)
        self.log("--- Create Manual Setup ---")
        try:
            native.create_manual_setup(params, self.log)
            self.log("Manual setup ready. Paint black/white strokes on the paint layer.")
        except Exception as error:
            self._show_error(error)
        finally:
            self._set_busy(False)

    def _set_busy(self, busy):
        self._busy = busy
        self.apply_button.setEnabled(not busy)
        self.manual_button.setEnabled(not busy)
        self.apply_button.setText("Working..." if busy else "Apply")
        if busy:
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
            QtWidgets.QApplication.processEvents()
        else:
            QtWidgets.QApplication.restoreOverrideCursor()

    def _show_error(self, error):
        self.log("ERROR: {}".format(error))
        detail = traceback.format_exc()
        if detail and "NoneType: None" not in detail:
            self.log(detail)
        QtWidgets.QMessageBox.warning(self, "PN Tool", str(error))

    # -------------------------------------------------------------- misc
    def _refresh_resolution(self):
        try:
            if not sp.project.is_open():
                self.resolution_label.setText("Texture Set: no project open")
                return
            stack = sp.textureset.get_active_stack()
            name = stack.material().name
            resolution = stack.material().get_resolution()
            self.resolution_label.setText(
                "Texture Set: {}  |  {} x {} px".format(
                    name, resolution.width, resolution.height
                )
            )
        except Exception:
            self.resolution_label.setText("Texture Set: -")

    def log(self, message):
        self.log_view.appendPlainText(str(message))
        bar = self.log_view.verticalScrollBar()
        bar.setValue(bar.maximum())

    def closeEvent(self, event):  # noqa: N802 - Qt API
        self._save_prefs()
        super().closeEvent(event)


def show_dock():
    """Create (or focus) the dock widget."""
    global _DOCK, _WIDGET
    if _WIDGET is None or _DOCK is None:
        _WIDGET = PNDockWidget()
        _WIDGET.log(
            "PN Tool ready. Select a Texture Set and press Apply to build the "
            "Light + Blur Slope stack."
        )
        _DOCK = sp.ui.add_dock_widget(_WIDGET)
    _WIDGET._refresh_resolution()
    _DOCK.show()
    _DOCK.raise_()
    return _DOCK


def close_dock():
    global _DOCK, _WIDGET
    if _DOCK is not None:
        try:
            sp.ui.delete_ui_element(_DOCK)
        except Exception:
            pass
    _DOCK = None
    _WIDGET = None


_DOCK = None
_WIDGET = None
