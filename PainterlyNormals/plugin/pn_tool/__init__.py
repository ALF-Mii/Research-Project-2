"""
PN Tool - painterly normals for Substance 3D Painter.

Drop this package into:
    Documents/Adobe/Adobe Substance 3D Painter/python/plugins/pn_tool

and enable it from the Python/Plugins menu.  A "PN Tool" menu and a small
toolbar button open the dock.
"""

from __future__ import annotations

_menu = None
_action = None
_button = None


def start_plugin():
    """Called by Substance Painter when the plugin is loaded."""
    global _menu, _action, _button

    import substance_painter as sp
    from PySide6 import QtGui, QtWidgets

    from . import config, dock

    prefs = config.load_prefs()

    _menu = QtWidgets.QMenu("PN Tool")
    _menu.setObjectName("PNToolMenu")
    _action = QtGui.QAction("Open Painterly Normals", _menu)
    _action.triggered.connect(dock.show_dock)
    _menu.addAction(_action)
    sp.ui.add_menu(_menu)

    _button = QtWidgets.QToolButton()
    _button.setText("PN")
    _button.setToolTip("PN Tool - Painterly Normals")
    _button.setObjectName("PNToolToolbarButton")
    _button.clicked.connect(dock.show_dock)
    sp.ui.add_plugins_toolbar_widget(_button)

    if prefs.get("open_on_start", True):
        try:
            dock.show_dock()
        except Exception:
            pass


def close_plugin():
    """Called by Substance Painter when the plugin is unloaded."""
    global _menu, _action, _button

    import substance_painter as sp

    from . import dock

    try:
        dock.close_dock()
    except Exception:
        pass

    for element in (_menu, _button):
        if element is None:
            continue
        try:
            sp.ui.delete_ui_element(element)
        except Exception:
            pass

    _menu = None
    _action = None
    _button = None
