"""Repeated interactions must not leave a history of animations on a widget."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtWidgets

from preview import build_settings_preview
from rizum_ui import components, TextActionButton
from rizum_ui.animation import fade_in


class AnimationLifetimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_replaced_animations_are_released(self):
        controls = [
            (components.make_compact_stepper(), lambda w: w._animate_part("plus", 0.85, 0.7, 80)),
            (components.CompactStepperButtons(), lambda w: w._animate_part("minus", 0.85, 0.7, 80)),
            (components.make_dock_action_button("Open", "folder.svg"), lambda w: w._animate_scale(0.92, 120)),
            (components.make_icon_button("folder.svg"), lambda w: w._animate_icon(0.85, 0.7, 80)),
            (components.make_combo_input(), lambda w: w._set_arrow_open(True)),
            (components.CompactChevronDown(), lambda w: w.setOpen(True)),
            (components.make_progress_panel(), lambda w: w.setProgress(50)),
            (components.make_segmented_control(["A", "B"]), lambda w: w._animate_slider()),
            (components.make_collapsible_group("Group"), lambda w: w.toggle()),
            (components.make_drag_tree_item("Layer"), components.animate_drag_tree_item_added),
            (TextActionButton("Reset"), lambda w: w._animate("hover", 1.0, 100)),
            (QtWidgets.QWidget(), fade_in),
            (build_settings_preview(QtWidgets), lambda w: w._rizum_padding_toggle.toggle()),
        ]
        for widget, interact in controls:
            self.addCleanup(widget.deleteLater)
            with self.subTest(control=type(widget).__name__):
                interact(widget)
                count = len(widget.findChildren(QtCore.QAbstractAnimation))
                self.assertGreater(count, 0)
                for _ in range(4):
                    interact(widget)
                self.app.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
                self.assertLessEqual(len(widget.findChildren(QtCore.QAbstractAnimation)), count)

    def test_finished_folds_release_their_animation_groups(self):
        group = components.make_collapsible_group("Group")
        self.addCleanup(group.deleteLater)
        for _ in range(3):
            group.toggle()
            animation = group._rizum_collapse_animation
            animation.setCurrentTime(animation.duration())
        self.app.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        self.assertEqual(group.findChildren(QtCore.QParallelAnimationGroup), [])
