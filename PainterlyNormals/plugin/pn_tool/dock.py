"""PySide6 dock widget for the PN Tool plugin."""

from __future__ import annotations

import os
import subprocess
import traceback

from PySide6 import QtCore, QtGui, QtWidgets

import substance_painter as sp

from . import bridge, config
from .core.styles import STYLE_ORDER

_DOCK = None
_WIDGET = None


class ProcessThread(QtCore.QThread):
    """Runs only the external processor; no Painter API calls here."""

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
        self._thread = None
        self._bundle = None
        self._params = None

        self._build_ui()
        self._load_prefs_into_ui()
        self._refresh_resolution()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header = QtWidgets.QLabel(
            "Turn painted Base Color value into a painterly Normal layer."
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        self.resolution_label = QtWidgets.QLabel("Texture Set: -")
        self.resolution_label.setStyleSheet("color: palette(mid);")
        layout.addWidget(self.resolution_label)

        style_group = QtWidgets.QGroupBox("Style")
        style_form = QtWidgets.QFormLayout(style_group)
        self.style_combo = QtWidgets.QComboBox()
        self.style_combo.addItems(STYLE_ORDER)
        style_form.addRow("Brush style", self.style_combo)
        self.angle_spin = self._angle_spin()
        style_form.addRow("Direction", self.angle_spin)
        self.stroke_scale_spin = self._spin(0.2, 4.0, 0.05, 1.0)
        style_form.addRow("Stroke scale", self.stroke_scale_spin)
        self.detail_scale_spin = self._spin(0.2, 4.0, 0.05, 1.0)
        style_form.addRow("Detail scale", self.detail_scale_spin)
        self.breakup_spin = self._spin(0.0, 1.0, 0.02, 0.0)
        style_form.addRow("Breakup", self.breakup_spin)
        layout.addWidget(style_group)

        response_group = QtWidgets.QGroupBox("Response")
        response_form = QtWidgets.QFormLayout(response_group)
        self.sensitivity_spin = self._spin(0.1, 4.0, 0.05, 1.0)
        response_form.addRow("Value sensitivity", self.sensitivity_spin)
        self.strength_spin = self._spin(0.0, 4.0, 0.05, 1.0)
        response_form.addRow("Normal intensity", self.strength_spin)
        self.blend_spin = self._spin(0.0, 1.0, 0.05, 1.0)
        response_form.addRow("Blend with base", self.blend_spin)
        self.opacity_spin = self._spin(0.0, 1.0, 0.05, 1.0)
        response_form.addRow("Layer opacity", self.opacity_spin)
        layout.addWidget(response_group)

        options_group = QtWidgets.QGroupBox("Options")
        options_layout = QtWidgets.QVBoxLayout(options_group)
        self.directx_check = QtWidgets.QCheckBox("DirectX normal map (flip green)")
        self.mask_check = QtWidgets.QCheckBox("Add paintable layer mask")
        self.debug_check = QtWidgets.QCheckBox("Write height preview next to output")
        options_layout.addWidget(self.directx_check)
        options_layout.addWidget(self.mask_check)
        options_layout.addWidget(self.debug_check)
        layout.addWidget(options_group)

        advanced_group = QtWidgets.QGroupBox("Processor")
        advanced_layout = QtWidgets.QHBoxLayout(advanced_group)
        self.python_edit = QtWidgets.QLineEdit()
        self.python_edit.setPlaceholderText("Auto-detect (needs NumPy + Pillow)")
        browse = QtWidgets.QPushButton("Browse")
        browse.clicked.connect(self._browse_python)
        detect = QtWidgets.QPushButton("Detect")
        detect.clicked.connect(self._detect_python)
        advanced_layout.addWidget(self.python_edit, 1)
        advanced_layout.addWidget(browse)
        advanced_layout.addWidget(detect)
        layout.addWidget(advanced_group)

        buttons = QtWidgets.QHBoxLayout()
        self.apply_button = QtWidgets.QPushButton("Apply")
        self.apply_button.setMinimumHeight(32)
        self.apply_button.clicked.connect(self._on_apply)
        reset_button = QtWidgets.QPushButton("Reset")
        reset_button.clicked.connect(self._on_reset)
        open_cache = QtWidgets.QPushButton("Open Cache")
        open_cache.clicked.connect(self._open_cache)
        buttons.addWidget(self.apply_button, 2)
        buttons.addWidget(reset_button)
        buttons.addWidget(open_cache)
        layout.addLayout(buttons)

        self.log_view = QtWidgets.QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(500)
        self.log_view.setMinimumHeight(120)
        layout.addWidget(self.log_view, 1)

    def _spin(self, minimum, maximum, step, value):
        box = QtWidgets.QDoubleSpinBox()
        box.setRange(minimum, maximum)
        box.setSingleStep(step)
        box.setDecimals(2)
        box.setValue(value)
        box.setKeyboardTracking(False)
        return box

    def _angle_spin(self):
        box = self._spin(0.0, 360.0, 5.0, 0.0)
        box.setSuffix(" deg")
        box.setWrapping(True)
        return box

    # --------------------------------------------------------------- prefs
    def _load_prefs_into_ui(self):
        prefs = self._prefs
        index = self.style_combo.findText(prefs.get("style", "Oil"))
        if index >= 0:
            self.style_combo.setCurrentIndex(index)
        self.angle_spin.setValue(float(prefs.get("angle", 0.0)))
        self.stroke_scale_spin.setValue(float(prefs.get("stroke_scale", 1.0)))
        self.detail_scale_spin.setValue(float(prefs.get("detail_scale", 1.0)))
        self.breakup_spin.setValue(float(prefs.get("breakup", 0.0)))
        self.sensitivity_spin.setValue(float(prefs.get("value_sensitivity", 1.0)))
        self.strength_spin.setValue(float(prefs.get("strength", 1.0)))
        self.blend_spin.setValue(float(prefs.get("blend", 1.0)))
        self.opacity_spin.setValue(float(prefs.get("opacity", 1.0)))
        self.directx_check.setChecked(bool(prefs.get("directx", False)))
        self.mask_check.setChecked(bool(prefs.get("add_mask", True)))
        self.debug_check.setChecked(bool(prefs.get("debug_height", False)))
        self.python_edit.setText(prefs.get("python_path", ""))

    def collect_params(self):
        return {
            "style": self.style_combo.currentText(),
            "angle": self.angle_spin.value(),
            "stroke_scale": self.stroke_scale_spin.value(),
            "detail_scale": self.detail_scale_spin.value(),
            "breakup": self.breakup_spin.value(),
            "value_sensitivity": self.sensitivity_spin.value(),
            "strength": self.strength_spin.value(),
            "blend": self.blend_spin.value(),
            "opacity": self.opacity_spin.value(),
            "directx": self.directx_check.isChecked(),
            "add_mask": self.mask_check.isChecked(),
            "debug_height": self.debug_check.isChecked(),
            "python_path": self.python_edit.text().strip(),
            "seam_fix": True,
        }

    def _save_prefs(self):
        try:
            self._prefs = config.save_prefs(self.collect_params())
        except OSError as error:
            self.log("Could not save preferences: {}".format(error))

    # ------------------------------------------------------------- actions
    def _browse_python(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Python interpreter", "", "Python (python.exe python3)"
        )
        if path:
            self.python_edit.setText(path)

    def _detect_python(self):
        interpreter = config.find_interpreter({"python_path": self.python_edit.text().strip()})
        if interpreter:
            self.python_edit.setText(interpreter)
            self.log("Using interpreter: {}".format(interpreter))
        else:
            self.log(
                "No interpreter with NumPy + Pillow found. "
                "Run: python -m pip install numpy pillow"
            )

    def _open_cache(self):
        path = config.cache_dir()
        try:
            os.startfile(path)  # type: ignore[attr-defined]
        except Exception:
            subprocess.Popen(["explorer", path])

    def _on_reset(self):
        for key, value in config.DEFAULTS.items():
            if key == "style":
                index = self.style_combo.findText(value)
                if index >= 0:
                    self.style_combo.setCurrentIndex(index)
            elif key == "angle":
                self.angle_spin.setValue(float(value))
            elif key == "stroke_scale":
                self.stroke_scale_spin.setValue(float(value))
            elif key == "detail_scale":
                self.detail_scale_spin.setValue(float(value))
            elif key == "breakup":
                self.breakup_spin.setValue(float(value))
            elif key == "value_sensitivity":
                self.sensitivity_spin.setValue(float(value))
            elif key == "strength":
                self.strength_spin.setValue(float(value))
            elif key == "blend":
                self.blend_spin.setValue(float(value))
            elif key == "opacity":
                self.opacity_spin.setValue(float(value))
            elif key == "directx":
                self.directx_check.setChecked(bool(value))
            elif key == "add_mask":
                self.mask_check.setChecked(bool(value))
            elif key == "debug_height":
                self.debug_check.setChecked(bool(value))
        self.log("Settings reset (interpreter left unchanged).")

    def _on_apply(self):
        if self._thread is not None and self._thread.isRunning():
            return
        self._save_prefs()
        params = self.collect_params()
        self._set_busy(True)
        self.log("--- Apply ---")
        try:
            bundle = bridge.prepare(params, self.log)
        except Exception as error:
            self._set_busy(False)
            self._show_error(error)
            return

        self._bundle = bundle
        self._params = params
        self.log("Processor: {}".format(bundle["python"]))
        self._thread = ProcessThread(bundle, params)
        self._thread.done.connect(self._on_processed)
        self._thread.failed.connect(self._on_failed)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _on_thread_finished(self):
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.deleteLater()

    def _on_processed(self, result):
        try:
            bridge.apply(self._bundle, result, self._params, self.log)
            self.log("Done. Paint the layer mask to erase/localize.")
        except Exception as error:
            self._show_error(error)
        finally:
            self._set_busy(False)

    def _on_failed(self, message):
        self._set_busy(False)
        self.log("ERROR: {}".format(message))
        QtWidgets.QMessageBox.warning(self, "PN Tool", message)

    def _set_busy(self, busy):
        self.apply_button.setEnabled(not busy)
        self.apply_button.setText("Working..." if busy else "Apply")
        if busy:
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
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
        _WIDGET.log("PN Tool ready. Select a Texture Set and press Apply.")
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
