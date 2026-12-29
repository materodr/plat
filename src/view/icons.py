"""Icons of the buttons, drawn from view.icon_shapes (LLFR-00138).

They are painted at the size that Qt asks for, so they stay sharp on
every screen, as in pitangas_plot.
"""

from PyQt6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import (
    QColor, QIcon, QIconEngine, QPainter, QPainterPath, QPen, QPixmap)

from view import theme
from view.icon_shapes import (
    ICON_GRID_F, ICON_SHAPE_DICT, ICON_STROKE_WIDTH_F, PENCIL_ICON_TUPLE,
    PENCIL_SHAPE_TUPLE, PENCIL_SHIFT_DICT)


def painter_path(command_tuple: tuple) -> QPainterPath:
    """Turn a path of view.icon_shapes into one of Qt (LLFR-00138).

    Inputs:
        command_tuple: the commands of the path.
    Outputs: the path, in the units of the grid.
    """
    path = QPainterPath()
    for letter_str, *value_list in command_tuple:
        if letter_str == "M":
            path.moveTo(*value_list)
        elif letter_str == "L":
            path.lineTo(*value_list)
        elif letter_str == "Q":
            path.quadTo(*value_list)
        elif letter_str == "O":
            path.addEllipse(QPointF(*value_list[:2]), value_list[2],
                            value_list[2])
        elif letter_str == "R":
            path.addRoundedRect(QRectF(*value_list[:4]), value_list[4],
                                value_list[4])
        else:
            path.closeSubpath()
    return path


class IconEngine(QIconEngine):
    """Paint one icon in the color of the state of its button.

    Inputs:
        name_str: a name of ICON_SHAPE_DICT.
        is_dimmed_b: True to look disabled in every state (LLFR-00297).
    """

    def __init__(self, name_str: str, is_dimmed_b: bool = False) -> None:
        """Keep the name of the icon (LLFR-00138).

        Inputs:
            name_str, is_dimmed_b: see the class.
        Outputs: none.
        """
        super().__init__()
        self.name_str = name_str
        self.is_dimmed_b = is_dimmed_b

    def paint(self, painter: QPainter, rect: QRect, mode: QIcon.Mode,
              state: QIcon.State) -> None:
        """Paint the icon (LLFR-00138, LLFR-00141).

        Inputs:
            painter: the painter of Qt.
            rect: the square to fill.
            mode: tells whether the button is disabled.
            state: On while the button is active.
        Outputs: none.
        """
        color_str = theme.TEXT_COLOR_STR
        pencil_color_str = theme.LINK_COLOR_STR
        if self.is_dimmed_b or mode == QIcon.Mode.Disabled:
            color_str = theme.DISABLED_TEXT_COLOR_STR
            pencil_color_str = color_str
        elif state == QIcon.State.On:
            color_str = theme.SURFACE_COLOR_STR
            pencil_color_str = theme.ACTIVE_PENCIL_COLOR_STR
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(QPointF(rect.topLeft()))
        painter.scale(rect.width() / ICON_GRID_F,
                      rect.height() / ICON_GRID_F)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = QPen(
            QColor(color_str), ICON_STROKE_WIDTH_F, Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        for command_tuple in ICON_SHAPE_DICT[self.name_str]:
            painter.drawPath(painter_path(command_tuple))
        # LLFR-00188: the pencil that means to create or edit.
        if self.name_str in PENCIL_ICON_TUPLE:
            pen.setColor(QColor(pencil_color_str))
            painter.setPen(pen)
            painter.translate(*PENCIL_SHIFT_DICT.get(self.name_str,
                                                     (0.0, 0.0)))
            painter.drawPath(painter_path(PENCIL_SHAPE_TUPLE))
        painter.restore()

    def pixmap(self, size: QSize, mode: QIcon.Mode,
               state: QIcon.State) -> QPixmap:
        """Return the icon as an image of one size (LLFR-00138).

        Inputs:
            size: the size in pixels.
            mode, state: see paint.
        Outputs: the image, on a transparent background.
        """
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, pixmap.rect(), mode, state)
        painter.end()
        return pixmap

    def clone(self) -> QIconEngine:
        """Return a copy, which Qt asks for (LLFR-00138).

        Inputs: none.
        Outputs: an engine of the same icon.
        """
        return IconEngine(self.name_str, self.is_dimmed_b)
