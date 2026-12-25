"""Reviewer's tests of the look of the limits table (HLFR-00031)."""

import re
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt


@requires_qt
class LimitsTableLookTest(unittest.TestCase):
    """Show one row of limits in the envelope filter creation window."""

    def setUp(self) -> None:
        """Open the window with one configuration and one variable.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        import main
        self.app = main.App()
        self.app.main_window.may_close = None
        self.app.main_window.show()
        self.addCleanup(self.app.main_window.close)
        self.app.open_envelope_window()
        self.window = self.app.envelope_window
        self.window.ask_unsaved_filter = mock.Mock(return_value="discard")
        self.addCleanup(self.window.close)
        envelope_filter = self.window.controller.envelope_filter
        envelope_filter.set_configuration_variables(["flap"])
        envelope_filter.set_breakpoints("flap", [0.0])
        envelope_filter.set_envelope_variables(["Alt"])
        self.window.controller.refresh()
        self.application.processEvents()

    @covers("LLFR-00175")
    def test_the_space_before_the_tick_box(self) -> None:
        """At least 16 pixels separate the box and the tick box.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QStyle, QStyleOptionButton
        table = self.window.limits_table
        limit_box = table.cellWidget(0, 2)
        tick_box = table.cellWidget(0, 3)
        option = QStyleOptionButton()
        tick_box.initStyleOption(option)
        indicator = tick_box.style().subElementRect(
            QStyle.SubElement.SE_CheckBoxIndicator, option, tick_box)
        space_i = (tick_box.x() + indicator.left()
                   - limit_box.geometry().right() - 1)
        self.assertGreaterEqual(space_i, 16)

    @covers("LLFR-00157")
    def test_the_letters_of_the_header(self) -> None:
        """They are bold and 1 pixel smaller than the panel titles.

        Inputs: none.
        Outputs: none.
        """
        from view import theme

        def font_of(selector_str: str) -> tuple:
            """Read the font of a rule of the style sheet.

            Inputs:
                selector_str: the selector of the rule.
            Outputs: the size in pixels and the weight.
            """
            rule_str = re.search(
                re.escape(selector_str) + r" \{([^}]*)\}",
                theme.style_sheet()).group(1)
            return tuple(int(re.search(pattern_str, rule_str).group(1))
                         for pattern_str in (r"font-size: (\d+)px",
                                             r"font-weight: (\d+)"))

        size_i, weight_i = font_of(
            "QTableWidget#limits_table QHeaderView::section")
        self.assertEqual(size_i, font_of("QLabel#panel_title")[0] - 1)
        self.assertGreaterEqual(weight_i, 600)


if __name__ == "__main__":
    unittest.main()
