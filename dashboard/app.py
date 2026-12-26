"""SentinelX desktop interface with live system readings."""

import logging
import os
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import psutil
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QComboBox, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QPlainTextEdit, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from config.settings import load_settings

LOG_FILE = (Path(os.environ.get("LOCALAPPDATA", Path.home()))
            / "SentinelX" / "logs" / "sentinelx.log")

THEMES = {
    "Dark": {"bg": "#101820", "panel": "#19242f", "text": "#e8eef2",
             "muted": "#8fa3b0", "line": "#2b3a47", "accent": "#2fbfa7"},
    "Light": {"bg": "#f3f6f8", "panel": "#ffffff", "text": "#17232d",
              "muted": "#5b6d79", "line": "#d5dee4", "accent": "#0f8573"},
}

STYLE = """
QWidget {{ background: {bg}; color: {text}; font-family: "Segoe UI"; font-size: 14px; }}
QLabel {{ background: transparent; }}
QFrame#sidebar, QFrame#panel, QFrame#panel QWidget {{ background: {panel}; }}
QFrame#panel {{ border: 1px solid {line}; border-radius: 10px; }}
QLabel#heading {{ font-size: 26px; font-weight: 600; }}
QLabel#value {{ font-size: 34px; font-weight: 600; }}
QLabel#muted {{ color: {muted}; }}
QPushButton {{ border: none; border-radius: 6px; padding: 10px 12px; text-align: left; }}
QPushButton:hover {{ background: {line}; }}
QPushButton:checked {{ background: {accent}; color: {bg}; font-weight: 600; }}
QLineEdit, QComboBox, QPlainTextEdit {{
    background: {panel}; border: 1px solid {line}; border-radius: 6px; padding: 8px; }}
QPushButton:focus, QLineEdit:focus, QComboBox:focus {{ border: 1px solid {accent}; }}
"""


def label(text: str, name: str = "") -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(name)
    return widget


class Graph(QWidget):
    """Line graph of the last 60 readings, each from 0 to 100."""

    def __init__(self):
        super().__init__()
        self.values: deque[float] = deque(maxlen=60)
        self.color = QColor(THEMES["Dark"]["accent"])
        self.setMinimumHeight(110)

    def add(self, value: float):
        self.values.append(value)
        self.update()  # ask Qt to repaint

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height() - 4
        step = width / (self.values.maxlen - 1)
        start = width - step * (len(self.values) - 1)
        points = [QPointF(start + i * step, 2 + height * (1 - v / 100))
                  for i, v in enumerate(self.values)]
        painter.setPen(QPen(self.color, 2))
        painter.drawPolyline(QPolygonF(points))


class Metric(QFrame):
    """A panel showing one live percentage and its history."""

    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        self.value = label("0%", "value")
        self.detail = label("", "muted")
        self.graph = Graph()
        for widget in (label(title), self.value, self.detail, self.graph):
            layout.addWidget(widget)

    def set_reading(self, percent: float, detail: str):
        self.value.setText(f"{percent:.0f}%")
        self.detail.setText(detail)
        self.graph.add(percent)


class MainWindow(QMainWindow):
    """Main SentinelX desktop window."""

    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.started = time.monotonic()
        self.setWindowTitle(self.settings["app_name"])
        self.resize(1200, 760)
        self.setMinimumSize(850, 550)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 24, 14, 18)
        side.addWidget(label("SentinelX", "heading"))
        side.addSpacing(24)

        self.pages = QStackedWidget()
        group = QButtonGroup(self)  # only one button stays checked
        pages = [("Dashboard", self.build_dashboard()),
                 ("Activity log", self.build_log()),
                 ("Settings", self.build_settings()),
                 ("About", self.build_about())]
        for index, (name, page) in enumerate(pages):
            button = QPushButton(name)
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.clicked.connect(
                lambda _, i=index: self.pages.setCurrentIndex(i))
            group.addButton(button)
            side.addWidget(button)
            self.pages.addWidget(page)
        side.addStretch()
        side.addWidget(label(f"Version {self.settings['version']}", "muted"))

        outer.addWidget(sidebar)
        outer.addWidget(self.pages, 1)

        self.apply_theme("Dark")
        psutil.cpu_percent()  # first call only sets the starting point
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.refresh()

    def new_page(self, title: str):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.setSpacing(14)
        layout.addWidget(label(title, "heading"))
        return page, layout

    def build_dashboard(self) -> QWidget:
        page, layout = self.new_page("Dashboard")
        self.clock = label("", "muted")
        layout.addWidget(self.clock)
        grid = QGridLayout()
        self.cpu, self.memory, self.disk = (
            Metric("Processor"), Metric("Memory"), Metric("Disk"))
        for column, metric in enumerate((self.cpu, self.memory, self.disk)):
            grid.addWidget(metric, 0, column)
        layout.addLayout(grid)
        layout.addStretch()
        return page

    def build_log(self) -> QWidget:
        page, layout = self.new_page("Activity log")
        self.search = QLineEdit(placeholderText="Filter log lines")
        self.search.textChanged.connect(self.refresh_log)
        self.log_view = QPlainTextEdit(readOnly=True)
        layout.addWidget(self.search)
        layout.addWidget(self.log_view)
        return page

    def build_settings(self) -> QWidget:
        page, layout = self.new_page("Settings")
        theme = QComboBox()
        theme.addItems(THEMES)
        theme.currentTextChanged.connect(self.apply_theme)
        layout.addWidget(label("Theme"))
        layout.addWidget(theme)
        layout.addStretch()
        return page

    def build_about(self) -> QWidget:
        page, layout = self.new_page("About")
        layout.addWidget(label(
            f"{self.settings['app_name']} {self.settings['version']}\n"
            f"Environment: {self.settings['environment']}\n"
            f"Log file: {LOG_FILE}"))
        layout.addStretch()
        return page

    def apply_theme(self, name: str):
        colors = THEMES[name]
        self.setStyleSheet(STYLE.format(**colors))
        for graph in self.findChildren(Graph):
            graph.color = QColor(colors["accent"])
            graph.update()
        logging.info("%s theme applied", name)

    def refresh(self):
        """Runs every second to update the screen."""
        uptime = int(time.monotonic() - self.started)
        self.clock.setText(
            f"{datetime.now():%d %b %Y, %H:%M:%S}. "
            f"Running for {uptime // 60} min {uptime % 60} s")
        gb = 1024 ** 3
        self.cpu.set_reading(psutil.cpu_percent(),
                             f"{psutil.cpu_count()} logical cores")
        ram = psutil.virtual_memory()
        self.memory.set_reading(
            ram.percent, f"{(ram.total - ram.available) / gb:.1f} of {ram.total / gb:.1f} GB")
        disk = psutil.disk_usage(Path.home().anchor)
        self.disk.set_reading(disk.percent, f"{disk.free / gb:.0f} GB free")
        self.refresh_log()

    def refresh_log(self):
        try:
            with LOG_FILE.open(encoding="utf-8", errors="replace") as file:
                lines = deque(file, maxlen=200)  # newest 200 lines only
        except OSError:
            lines = ["No log file yet."]
        wanted = self.search.text().lower()
        text = "".join(line for line in lines if wanted in line.lower())
        if text != self.log_view.toPlainText():
            self.log_view.setPlainText(text)
            bar = self.log_view.verticalScrollBar()
            bar.setValue(bar.maximum())


def launch_window() -> int:
    if not logging.getLogger().handlers:  # started without main.py
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=LOG_FILE, encoding="utf-8", level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(message)s")
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    logging.info("Desktop window opened")
    return app.exec()


if __name__ == "__main__":
    sys.exit(launch_window())