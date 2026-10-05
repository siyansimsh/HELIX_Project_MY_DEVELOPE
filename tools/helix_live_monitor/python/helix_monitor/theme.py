"""Display-only light palette shared by Qt controls and PyQtGraph panels."""
from pyqtgraph.Qt import QtGui, QtWidgets
import pyqtgraph as pg

PAPER = "#ffffff"
BACKGROUND = "#f3f6fa"
INK = "#243247"
MUTED = "#526174"
BORDER = "#cbd5e1"
BLUE = "#0369a1"
TEAL = "#087f78"
AMBER = "#986000"
PURPLE = "#7042b5"


def apply_light_theme():
    app = QtWidgets.QApplication.instance()
    app.setStyle("Fusion")
    palette = QtGui.QPalette()
    roles = QtGui.QPalette.ColorRole
    for role, color in {
        roles.Window: BACKGROUND, roles.WindowText: INK,
        roles.Base: PAPER, roles.AlternateBase: BACKGROUND,
        roles.Text: INK, roles.Button: PAPER, roles.ButtonText: INK,
        roles.ToolTipBase: PAPER, roles.ToolTipText: INK,
        roles.Highlight: BLUE, roles.HighlightedText: PAPER,
        roles.PlaceholderText: MUTED,
    }.items():
        palette.setColor(role, QtGui.QColor(color))
    app.setPalette(palette)
    pg.setConfigOptions(antialias=False, background=PAPER, foreground=INK)


WINDOW_STYLE = f"""
QMainWindow, QStatusBar {{ background: {BACKGROUND}; color: {INK}; }}
QLabel, QCheckBox {{ color: {INK}; }}
QSpinBox, QComboBox, QTextBrowser {{
    background: {PAPER}; color: {INK}; border: 1px solid {BORDER};
    border-radius: 3px; padding: 4px;
}}
QTextBrowser {{ selection-background-color: {BLUE}; selection-color: {PAPER}; }}
QSplitter::handle {{ background: {BORDER}; }}
QToolTip {{ background: {PAPER}; color: {INK}; border: 1px solid {BORDER}; }}
"""


def banner_style(state):
    if state == "COMPLETE":
        foreground, background = "#166044", "#eaf6ef"
    elif state in ("PARTIAL", "NO DATA", "ERROR"):
        foreground, background = "#865300", "#fff4df"
    else:
        foreground, background = BLUE, "#eaf2fa"
    return (f"font-size: 18px; font-weight: bold; color: {foreground}; "
            f"background: {background}; padding: 7px; border-radius: 4px")


def style_axis(axis):
    axis.setPen(pg.mkPen(MUTED))
    axis.setTextPen(pg.mkPen(INK))
    axis.setTickPen(pg.mkPen(BORDER))
    axis.setStyle(tickFont=QtGui.QFont("Sans Serif", 9))
    axis.enableAutoSIPrefix(False)


def style_plot(plot, grid=False):
    plot.getViewBox().setBackgroundColor(PAPER)
    plot.getViewBox().setBorder(pg.mkPen(BORDER))
    for side in ("bottom", "left"):
        style_axis(plot.getAxis(side))
    if grid:
        plot.showGrid(x=True, y=True, alpha=0.12)
