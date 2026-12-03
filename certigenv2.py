import sys, os, json, re
from pathlib import Path
from datetime import date

import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from PySide6.QtCore import (
    Qt, QPointF, Signal, QMarginsF,
    QVariantAnimation, QEasingCurve, QTimer
)
from PySide6.QtGui import (
    QPixmap,
    QImage,
    QPainter,
    QColor,
    QPen,
    QFont,
    QFontDatabase,
    QPageLayout,
    QPageSize,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QFileDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QListWidget,
    QListWidgetItem,
    QComboBox,
    QLineEdit,
    QSpinBox,
    QColorDialog,
    QMessageBox,
    QFrame,
    QSplitter,
    QProgressBar,
    QCheckBox,
    QInputDialog,
    QGroupBox,
    QDoubleSpinBox,
    QDialog,
    QScrollArea,
    QTabWidget,
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog

APP_NAME = "CertiGen — Premium Black"
DARK = "#111318"
PANEL = "#191D25"
PANEL2 = "#202633"
ACCENT = "#4D8DFF"
TEXT = "#F2F5FA"
MUTED = "#9AA6B8"
BORDER = "#303846"


def projects_directory():
    """Постоянная библиотека проектов в пользовательской папке приложения."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    folder = Path(base) / "CertiGen" / "projects"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def system_font(size=32, bold=False, font_path=None, font_family=None):
    try:
        if font_path and os.path.isfile(font_path):
            return ImageFont.truetype(font_path, size)

        fonts = {
            "Arial": (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
            "Segoe UI": (
                r"C:\Windows\Fonts\segoeui.ttf",
                r"C:\Windows\Fonts\segoeuib.ttf",
            ),
            "Times New Roman": (
                r"C:\Windows\Fonts\times.ttf",
                r"C:\Windows\Fonts\timesbd.ttf",
            ),
            "Georgia": (
                r"C:\Windows\Fonts\georgia.ttf",
                r"C:\Windows\Fonts\georgiab.ttf",
            ),
            "Verdana": (
                r"C:\Windows\Fonts\verdana.ttf",
                r"C:\Windows\Fonts\verdanab.ttf",
            ),
            "Calibri": (
                r"C:\Windows\Fonts\calibri.ttf",
                r"C:\Windows\Fonts\calibrib.ttf",
            ),
            "Comic Sans MS": (
                r"C:\Windows\Fonts\comic.ttf",
                r"C:\Windows\Fonts\comicbd.ttf",
            ),
        }

        if font_family in fonts:
            paths = fonts[font_family]
            path = paths[1] if bold else paths[0]

            if os.path.isfile(path):
                return ImageFont.truetype(path, size)

        candidates = [
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf"
            if bold
            else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]

        for path in candidates:
            if os.path.isfile(path):
                return ImageFont.truetype(path, size)

    except Exception as e:
        print("Ошибка загрузки шрифта:", e)

    return ImageFont.load_default()


def render_pdf_page(path):
    # здесь остаётся твой существующий код
    try:
        import fitz
    except ImportError:
        raise RuntimeError(
            "Для PDF-шаблонов установите PyMuPDF: py -m pip install PyMuPDF"
        )
    doc = fitz.open(path)
    if len(doc) == 0:
        raise RuntimeError("В PDF нет страниц.")
    page = doc.load_page(0)
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    doc.close()
    return img


class CertificateCanvas(QWidget):
    moved = Signal(int, float, float)
    selected = Signal(int)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(520, 390)
        self.image = None
        self.fields = []
        self.active = -1
        self.dragging = False
        self.panning = False
        self.last_pan_pos = None
        self.zoom_factor = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.display_rect = None

    def set_data(self, image, fields):
        self.image = image.copy() if image else None
        self.fields = fields
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#0D1016"))
        if self.image is None:
            p.setPen(QColor(MUTED))
            p.drawText(self.rect(), Qt.AlignCenter, "Загрузите шаблон сертификата")
            return
        iw, ih = self.image.size
        fit_scale = min((self.width() - 40) / iw, (self.height() - 40) / ih)
        scale = fit_scale * self.zoom_factor
        w, h = int(iw * scale), int(ih * scale)
        x = int((self.width() - w) / 2 + self.pan_x)
        y = int((self.height() - h) / 2 + self.pan_y)
        self.display_rect = (x, y, w, h, scale)
        qimg = QImage(
            self.image.tobytes("raw", "RGB"), iw, ih, iw * 3, QImage.Format_RGB888
        ).copy()
        p.drawPixmap(x, y, w, h, QPixmap.fromImage(qimg))
        for i, f in enumerate(self.fields):
            px = x + f.get("x", 0.5) * w
            py = y + f.get("y", 0.55) * h
            p.setPen(QPen(QColor(ACCENT if i == self.active else "#D7E4FF"), 1))
            p.setBrush(QColor(ACCENT if i == self.active else "#29384F"))
            p.drawEllipse(QPointF(px, py), 3.5, 3.5)
            p.setPen(QColor(TEXT))
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.drawText(int(px + 6), int(py - 5), f.get("name", "Поле"))

    def set_zoom(self, factor):
        self.zoom_factor = max(1.0, min(4.0, factor))
        if self.zoom_factor == 1.0:
            self.pan_x = 0.0
            self.pan_y = 0.0
        self.update()

    def zoom_in(self):
        self.set_zoom(self.zoom_factor * 1.2)

    def zoom_out(self):
        self.set_zoom(self.zoom_factor / 1.2)

    def reset_zoom(self):
        self.set_zoom(1.0)

    def wheelEvent(self, e):
        if e.angleDelta().y() > 0:
            self.zoom_in()
        elif e.angleDelta().y() < 0:
            self.zoom_out()
        e.accept()

    def mousePressEvent(self, e):
        if e.button() == Qt.MiddleButton:
            self.panning = True
            self.last_pan_pos = e.position().toPoint()
            self.setCursor(Qt.ClosedHandCursor)
            return
        if not self.display_rect or e.button() != Qt.LeftButton:
            return
        x, y, w, h, scale = self.display_rect
        nearest, dist = -1, 13
        for i, f in enumerate(self.fields):
            px, py = x + f.get("x", 0.5) * w, y + f.get("y", 0.5) * h
            d = ((e.position().x() - px) ** 2 + (e.position().y() - py) ** 2) ** 0.5
            if d < dist:
                nearest, dist = i, d
        if nearest >= 0:
            self.active = nearest
            self.selected.emit(nearest)
            self.dragging = True
            self.update()

    def mouseMoveEvent(self, e):
        if self.panning and self.last_pan_pos is not None:
            pos = e.position().toPoint()
            delta = pos - self.last_pan_pos
            self.pan_x += delta.x()
            self.pan_y += delta.y()
            self.last_pan_pos = pos
            self.update()
            return
        if not self.dragging or not self.display_rect or self.active < 0:
            return
        x, y, w, h, scale = self.display_rect
        nx = max(0, min(1, (e.position().x() - x) / w))
        ny = max(0, min(1, (e.position().y() - y) / h))
        self.moved.emit(self.active, nx, ny)

    def mouseReleaseEvent(self, e):
        self.dragging = False
        if e.button() == Qt.MiddleButton:
            self.panning = False
            self.last_pan_pos = None
            self.setCursor(Qt.ArrowCursor)


class CertiGenWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 820)
        self.template_path = None
        self.template = None
        self.data = None
        self.excel_path = None
        self.print_settings = {
            "mode": "full",
            "paper": "A4",
            "orientation": "portrait",
            "scale": 100,
            "offset_x": 0.0,
            "offset_y": 0.0,
            "margin": 5.0,
        }
        self.fields = [
            {
                "name": "ФИО",
                "source": "__FULL_NAME__",
                "x": 0.5,
                "y": 0.53,
                "size": 42,
                "color": "#172033",
                "bold": True,
                "align": "left",
                "font_path": "",
                "font_family": "Arial",
            },
            {
                "name": "Класс",
                "source": "",
                "x": 0.5,
                "y": 0.64,
                "size": 28,
                "color": "#172033",
                "bold": False,
                "align": "left",
                "font_path": "",
                "font_family": "Arial",
            },
            {
                "name": "Дата",
                "source": "__TODAY__",
                "x": 0.5,
                "y": 0.76,
                "size": 24,
                "color": "#172033",
                "bold": False,
                "align": "left",
                "font_path": "",
                "font_family": "Arial",
            },
        ]
        self.current_index = 0
        self._build_ui()
        self.refresh_fields()
        self.refresh_preview()

    def _build_ui(self):
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{ background:{DARK}; color:{TEXT}; font-family:'Segoe UI'; font-size:10pt; }}
            QFrame#panel {{ background:{PANEL}; border:1px solid {BORDER}; border-radius:12px; }}
            QLabel#muted {{ color:{MUTED}; }}
            QPushButton {{ background:{PANEL2}; color:{TEXT}; border:1px solid {BORDER}; border-radius:8px; padding:9px 13px; }}
            QPushButton:hover {{ border-color:{ACCENT}; background:#263248; }}
            QPushButton#primary {{ background:{ACCENT}; color:white; border:0; font-weight:600; }}
            QPushButton#primary:hover {{ background:#3979EA; }}
            QLineEdit, QComboBox, QSpinBox {{ background:#10141C; border:1px solid {BORDER}; border-radius:7px; padding:7px; color:{TEXT}; }}
            QListWidget {{ background:#10141C; border:1px solid {BORDER}; border-radius:8px; padding:4px; }}
            QListWidget::item {{ padding:9px; border-radius:5px; }}
            QListWidget::item:selected {{ background:#263B5D; }}
            QCheckBox {{ spacing:8px; }}
            QProgressBar {{ border:1px solid {BORDER}; border-radius:6px; background:#10141C; text-align:center; }}
            QProgressBar::chunk {{ background:{ACCENT}; border-radius:5px; }}
        """)
        root = QWidget()
        main = QVBoxLayout(root)
        main.setContentsMargins(18, 16, 18, 16)
        main.setSpacing(14)
        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("CertiGen")
        title.setStyleSheet("font-size:24pt;font-weight:800;letter-spacing:1px;")
        sub = QLabel("PREMIUM BLACK  •  CERTIFICATE STUDIO")
        sub.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(sub)
        header.addLayout(brand)
        header.addStretch()
        main.addLayout(header)

        split = QSplitter(Qt.Horizontal)
        left = QFrame()
        left.setObjectName("panel")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(14, 14, 14, 14)
        ll.addWidget(QLabel("ПРОЕКТ"))
        b = QPushButton("＋  Загрузить шаблон (PNG / JPG / PDF)")
        b.clicked.connect(self.load_template)
        ll.addWidget(b)
        b = QPushButton("▤  Импортировать Excel")
        b.clicked.connect(self.load_excel)
        ll.addWidget(b)
        self.template_label = QLabel("Шаблон не загружен")
        self.template_label.setObjectName("muted")
        self.template_label.setWordWrap(True)
        ll.addWidget(self.template_label)
        self.excel_label = QLabel("Данные не загружены")
        self.excel_label.setObjectName("muted")
        self.excel_label.setWordWrap(True)
        ll.addWidget(self.excel_label)
        ll.addSpacing(8)
        ll.addWidget(QLabel("ПОЛЯ СЕРТИФИКАТА"))
        self.field_list = QListWidget()
        self.field_list.currentRowChanged.connect(self.select_field)
        ll.addWidget(self.field_list, 1)
        row = QHBoxLayout()
        b = QPushButton("＋ Поле")
        b.clicked.connect(self.add_field)
        row.addWidget(b)
        b = QPushButton("Удалить")
        b.clicked.connect(self.remove_field)
        row.addWidget(b)
        ll.addLayout(row)

        center = QFrame()
        center.setObjectName("panel")
        cl = QVBoxLayout(center)
        cl.setContentsMargins(12, 12, 12, 12)
        top = QHBoxLayout()
        top.addWidget(QLabel("ПРЕДПРОСМОТР"))
        top.addStretch()
        zoom_out_btn = QPushButton("−")
        zoom_out_btn.setToolTip("Уменьшить (также колесом мыши)")
        zoom_out_btn.clicked.connect(self.canvas_zoom_out)
        zoom_out_btn.setMaximumWidth(38)
        top.addWidget(zoom_out_btn)
        zoom_in_btn = QPushButton("＋")
        zoom_in_btn.setToolTip("Увеличить (также колесом мыши)")
        zoom_in_btn.clicked.connect(self.canvas_zoom_in)
        zoom_in_btn.setMaximumWidth(38)
        top.addWidget(zoom_in_btn)
        zoom_reset_btn = QPushButton("Сброс")
        zoom_reset_btn.setToolTip("Вернуть масштаб по размеру окна")
        zoom_reset_btn.clicked.connect(self.canvas_zoom_reset)
        top.addWidget(zoom_reset_btn)
        self.preview_name = QLabel("Загрузите шаблон и таблицу")
        self.preview_name.setObjectName("muted")
        top.addWidget(self.preview_name)
        cl.addLayout(top)
        self.canvas = CertificateCanvas()
        self.canvas.moved.connect(self.canvas_moved)
        self.canvas.selected.connect(self.select_field)
        cl.addWidget(self.canvas, 1)

        right_content = QFrame()
        right_content.setObjectName("panel")

        rl = QVBoxLayout(right_content)
        rl.setContentsMargins(14, 14, 14, 14)

        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setWidget(right_content)
        right_scroll.setFrameShape(QFrame.NoFrame)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rl.setContentsMargins(14, 14, 14, 14)
        rl.addWidget(QLabel("СВОЙСТВА ПОЛЯ"))
        self.prop_name = QLineEdit()
        self.prop_name.setPlaceholderText("Название поля")
        rl.addWidget(QLabel("Название"))
        rl.addWidget(self.prop_name)
        rl.addWidget(QLabel("Источник данных"))
        self.source_combo = QComboBox()
        rl.addWidget(self.source_combo)
        rl.addWidget(QLabel("Размер шрифта"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(8, 160)
        self.size_spin.setValue(32)
        rl.addWidget(self.size_spin)

        rl.addWidget(QLabel("Шрифт"))

        self.font_combo = QComboBox()
        self.font_combo.addItems(
            [
                "Arial",
                "Segoe UI",
                "Times New Roman",
                "Georgia",
                "Verdana",
                "Calibri",
                "Comic Sans MS",
            ]
        )
        rl.addWidget(self.font_combo)
        self.bold_check = QCheckBox("Жирный")
        rl.addWidget(self.bold_check)
        rl.addWidget(QLabel("Выравнивание"))
        self.align_combo = QComboBox()
        # Центрирование убрано из интерфейса: доступны только левый и правый края.
        self.align_combo.addItems(["Слева", "Справа"])
        rl.addWidget(self.align_combo)
        self.color_btn = QPushButton("Цвет текста")
        self.color_btn.clicked.connect(self.choose_color)
        rl.addWidget(self.color_btn)
        b = QPushButton("Применить свойства")
        b.clicked.connect(self.apply_properties)
        rl.addWidget(b)
        rl.addStretch()
        rl.addWidget(QLabel("ЭКСПОРТ"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "PDF", "PNG + PDF"])
        rl.addWidget(self.format_combo)
        self.single_pdf = QCheckBox("Дополнительно создать один общий PDF")
        self.single_pdf.setChecked(True)
        rl.addWidget(self.single_pdf)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        rl.addWidget(self.progress)
        b = QPushButton("Сгенерировать сертификаты")
        b.setObjectName("primary")
        b.clicked.connect(self.generate)
        rl.addWidget(b)
        # =========================
        # PRINT SETTINGS
        # =========================

        print_group = QGroupBox("ПЕЧАТЬ")
        pg = QVBoxLayout(print_group)

        pg.addWidget(QLabel("Режим печати"))

        self.print_mode_combo = QComboBox()
        self.print_mode_combo.addItem("Полный сертификат", "full")
        self.print_mode_combo.addItem("Только текст", "text")
        pg.addWidget(self.print_mode_combo)

        pg.addWidget(QLabel("Формат бумаги"))

        self.paper_combo = QComboBox()
        self.paper_combo.addItems(["A4", "A5"])
        pg.addWidget(self.paper_combo)

        pg.addWidget(QLabel("Ориентация"))

        self.orientation_combo = QComboBox()
        self.orientation_combo.addItem("Книжная", "portrait")
        self.orientation_combo.addItem("Альбомная", "landscape")
        pg.addWidget(self.orientation_combo)

        pg.addWidget(QLabel("Масштаб (%)"))

        self.print_scale = QSpinBox()
        self.print_scale.setRange(25, 200)
        self.print_scale.setValue(100)
        pg.addWidget(self.print_scale)

        offset_layout = QHBoxLayout()

        x_layout = QVBoxLayout()
        x_layout.addWidget(QLabel("Смещение X (мм)"))

        self.offset_x_spin = QDoubleSpinBox()
        self.offset_x_spin.setRange(-100, 100)
        self.offset_x_spin.setDecimals(1)
        self.offset_x_spin.setSingleStep(0.5)
        x_layout.addWidget(self.offset_x_spin)

        y_layout = QVBoxLayout()
        y_layout.addWidget(QLabel("Смещение Y (мм)"))

        self.offset_y_spin = QDoubleSpinBox()
        self.offset_y_spin.setRange(-100, 100)
        self.offset_y_spin.setDecimals(1)
        self.offset_y_spin.setSingleStep(0.5)
        y_layout.addWidget(self.offset_y_spin)

        offset_layout.addLayout(x_layout)
        offset_layout.addLayout(y_layout)

        pg.addLayout(offset_layout)

        pg.addWidget(QLabel("Отступ от края страницы (мм)"))

        self.print_margin = QDoubleSpinBox()
        self.print_margin.setRange(0, 30)
        self.print_margin.setDecimals(1)
        self.print_margin.setValue(5)
        pg.addWidget(self.print_margin)

        self.print_all_check = QCheckBox("Печатать все записи")
        self.print_all_check.setChecked(True)
        pg.addWidget(self.print_all_check)

        preview_btn = QPushButton("Предпросмотр печати")
        preview_btn.clicked.connect(self.preview_print)
        pg.addWidget(preview_btn)

        test_btn = QPushButton("Тестовая печать")
        test_btn.clicked.connect(self.test_print)
        pg.addWidget(test_btn)

        print_btn = QPushButton("ПЕЧАТЬ")
        print_btn.setObjectName("primary")
        print_btn.clicked.connect(self.print_certificates)
        pg.addWidget(print_btn)

        rl.addWidget(print_group)
        split.addWidget(left)
        split.addWidget(center)
        split.addWidget(right_scroll)
        split.setSizes([250, 700, 280])
        self.tabs = QTabWidget()
        self.tabs.addTab(split, "Редактор")
        projects_page = QWidget()
        projects_layout = QVBoxLayout(projects_page)
        projects_layout.addWidget(QLabel("СОХРАНЁННЫЕ ПРОЕКТЫ"))
        self.projects_list = QListWidget()
        self.projects_list.itemDoubleClicked.connect(lambda _item: self.open_selected_library_project())
        projects_layout.addWidget(self.projects_list, 1)
        projects_buttons = QHBoxLayout()
        save_library_btn = QPushButton("＋ Сохранить текущий проект")
        save_library_btn.setObjectName("primary")
        save_library_btn.clicked.connect(self.save_to_library)
        projects_buttons.addWidget(save_library_btn)
        open_library_btn = QPushButton("Открыть")
        open_library_btn.clicked.connect(self.open_selected_library_project)
        projects_buttons.addWidget(open_library_btn)
        rename_library_btn = QPushButton("Переименовать")
        rename_library_btn.clicked.connect(self.rename_library_project)
        projects_buttons.addWidget(rename_library_btn)
        delete_library_btn = QPushButton("Удалить")
        delete_library_btn.clicked.connect(self.delete_library_project)
        projects_buttons.addWidget(delete_library_btn)
        projects_layout.addLayout(projects_buttons)
        self.tabs.addTab(projects_page, "Мои проекты")
        main.addWidget(self.tabs, 1)
        self.setCentralWidget(root)
        self.refresh_project_library()

        self.prop_name.editingFinished.connect(self.apply_properties)
        self.size_spin.valueChanged.connect(self.apply_properties)
        self.bold_check.stateChanged.connect(self.apply_properties)
        self.align_combo.currentIndexChanged.connect(self.apply_properties)
        self.source_combo.currentIndexChanged.connect(self.apply_properties)
        self.font_combo.currentIndexChanged.connect(self.apply_properties)

    def refresh_fields(self):
        self.field_list.blockSignals(True)
        self.field_list.clear()
        for f in self.fields:
            self.field_list.addItem(f["name"])
        if self.fields:
            self.field_list.setCurrentRow(min(self.current_index, len(self.fields) - 1))
        self.field_list.blockSignals(False)
        self.refresh_source_combo()
        self.load_properties()

    def refresh_source_combo(self):
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItem("— не выбрано —", "")
        self.source_combo.addItem("Автоматически: Фамилия + Имя + Отчество", "__FULL_NAME__")
        self.source_combo.addItem("Сегодняшняя дата", "__TODAY__")
        if self.data is not None:
            for c in self.data.columns:
                self.source_combo.addItem(str(c), str(c))
        if self.fields and 0 <= self.current_index < len(self.fields):
            source = self.fields[self.current_index].get("source", "")
            idx = self.source_combo.findData(source)
            if idx >= 0:
                self.source_combo.setCurrentIndex(idx)
        self.source_combo.blockSignals(False)

    def select_field(self, index):
        if index < 0 or index >= len(self.fields):
            return
        self.current_index = index
        self.refresh_source_combo()
        self.load_properties()
        self.refresh_preview()

    def load_properties(self):
        if not self.fields or self.current_index >= len(self.fields):
            return
        f = self.fields[self.current_index]
        for widget in [
            self.prop_name,
            self.size_spin,
            self.bold_check,
            self.align_combo,
        ]:
            widget.blockSignals(True)
        self.prop_name.setText(f.get("name", ""))
        self.size_spin.setValue(int(f.get("size", 32)))
        font_family = f.get("font_family", "Arial")
        index = self.font_combo.findText(font_family)

        if index >= 0:
            self.font_combo.setCurrentIndex(index)
        else:
            self.font_combo.setCurrentIndex(0)
        self.bold_check.setChecked(bool(f.get("bold", False)))
        # Старые проекты могли хранить center — переводим такое поле в left.
        saved_align = f.get("align", "left")
        if saved_align == "center":
            saved_align = "left"
            f["align"] = "left"
        self.align_combo.setCurrentIndex(1 if saved_align == "right" else 0)
        for widget in [
            self.prop_name,
            self.size_spin,
            self.bold_check,
            self.align_combo,
        ]:
            widget.blockSignals(False)

    def apply_properties(self, *args):
        if not self.fields or self.current_index >= len(self.fields):
            return
        f = self.fields[self.current_index]
        f["name"] = self.prop_name.text().strip() or "Поле"
        f["size"] = self.size_spin.value()
        f["font_family"] = self.font_combo.currentText()
        f["bold"] = self.bold_check.isChecked()
        f["align"] = ["left", "right"][self.align_combo.currentIndex()]
        if self.source_combo.currentIndex() >= 0:
            f["source"] = self.source_combo.currentData() or ""
        self.field_list.blockSignals(True)
        item = self.field_list.item(self.current_index)
        if item:
            item.setText(f["name"])
        self.field_list.blockSignals(False)
        self.refresh_preview()

    def choose_color(self):
        if not self.fields:
            return
        color = QColorDialog.getColor(
            QColor(self.fields[self.current_index].get("color", "#172033")),
            self,
            "Цвет текста",
        )
        if color.isValid():
            self.fields[self.current_index]["color"] = color.name()
            self.color_btn.setText("Цвет: " + color.name())
            self.refresh_preview()

    def add_field(self):
        name, ok = QInputDialog.getText(self, "Новое поле", "Название поля:")
        if ok and name.strip():
            self.fields.append(
                {
                    "name": name.strip(),
                    "source": "",
                    "x": 0.5,
                    "y": 0.85,
                    "size": 26,
                    "color": "#172033",
                    "bold": False,
                    "align": "left",
                }
            )
            self.current_index = len(self.fields) - 1
            self.refresh_fields()
            self.refresh_preview()

    def remove_field(self):
        if len(self.fields) <= 1:
            return
        del self.fields[self.current_index]
        self.current_index = max(0, self.current_index - 1)
        self.refresh_fields()
        self.refresh_preview()

    def load_template(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите шаблон", "", "Изображения и PDF (*.png *.jpg *.jpeg *.pdf)"
        )
        if not path:
            return
        try:
            img = (
                render_pdf_page(path)
                if path.lower().endswith(".pdf")
                else Image.open(path).convert("RGB")
            )
            self.template = img.convert("RGB")
            self.template_path = path
            self.template_label.setText(Path(path).name)
            self.refresh_preview()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка шаблона", str(e))

    def load_excel(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите таблицу", "", "Excel (*.xlsx *.xls);;CSV (*.csv)"
        )
        if not path:
            return
        try:
            if path.lower().endswith(".csv"):
                df = pd.read_csv(path, dtype=str).fillna("")
            else:
                df = pd.read_excel(path, dtype=str).fillna("")
            self.data = df
            self.excel_path = path
            self.excel_label.setText(f"{Path(path).name} • {len(df)} записей")
            self.sync_fields_with_columns()
            self.refresh_fields()
            self.refresh_preview()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка Excel", str(e))

    def sync_fields_with_columns(self):
        """Создаёт по одному полю на каждый столбец импортированной таблицы.

        Для уже существующих полей сохраняет координаты, шрифт, цвет и прочие
        настройки, если совпадает источник или название поля.
        """
        if self.data is None:
            return

        old_fields = list(self.fields)
        used_indices = set()
        new_fields = []
        columns = list(self.data.columns)
        count = max(1, len(columns))

        for index, column in enumerate(columns):
            column_name = str(column)
            match_index = next(
                (
                    i for i, field in enumerate(old_fields)
                    if i not in used_indices
                    and field.get("source") == column_name
                ),
                None,
            )
            if match_index is None:
                match_index = next(
                    (
                        i for i, field in enumerate(old_fields)
                        if i not in used_indices
                        and field.get("name", "").strip().casefold()
                        == column_name.strip().casefold()
                    ),
                    None,
                )

            if match_index is not None:
                field = dict(old_fields[match_index])
                used_indices.add(match_index)
                field["name"] = column_name
                field["source"] = column_name
            else:
                # Новые поля распределяем по высоте шаблона, чтобы они
                # не накладывались друг на друга сразу после импорта.
                y = 0.35 if count == 1 else 0.35 + 0.50 * index / (count - 1)
                field = {
                    "name": column_name,
                    "source": column_name,
                    "x": 0.12,
                    "y": y,
                    "size": 26,
                    "color": "#172033",
                    "bold": False,
                    "align": "left",
                    "font_path": "",
                    "font_family": "Arial",
                }
            new_fields.append(field)

        # Сохраняем стандартное поле даты, если оно уже было в проекте.
        for i, field in enumerate(old_fields):
            if i not in used_indices and field.get("source") == "__TODAY__":
                new_fields.append(dict(field))

        self.fields = new_fields
        self.current_index = 0 if self.fields else -1

    def values_for_row(self, row):
        vals = {}
        for f in self.fields:
            src = f.get("source", "")
            if src == "__TODAY__":
                val = date.today().strftime("%d.%m.%Y")
            elif src == "__FULL_NAME__":
                cols = (
                    {str(c).strip().lower(): c for c in self.data.columns}
                    if self.data is not None
                    else {}
                )
                last = next(
                    (cols[k] for k in ["фамилия", "last name", "surname"] if k in cols),
                    None,
                )
                first = next(
                    (cols[k] for k in ["имя", "first name", "name"] if k in cols), None
                )
                middle = next(
                    (cols[k] for k in ["отчество", "middle name", "patronymic"] if k in cols),
                    None,
                )
                val = (
                    " ".join(
                        str(self.data.iloc[row][c]).strip()
                        for c in [last, first, middle]
                        if c and str(self.data.iloc[row][c]).strip()
                    )
                    if self.data is not None
                    else "Предпросмотр"
                )
            elif self.data is not None and src in self.data.columns:
                val = str(self.data.iloc[row][src]).strip()
            else:
                val = f.get("name", "")
            vals[f["name"]] = val
        return vals

    def draw_field_text(self, draw, field, text, x, y, max_width, base_size=None):
        """Рисует текст с учётом реальных границ глифов и выравнивания строк.

        Для многострочного ФИО каждая строка центрируется отдельно. Иначе
        Pillow по умолчанию выравнивает строки слева внутри общего блока,
        из-за чего короткие фамилия/имя визуально съезжают относительно отчества.
        """
        if not text:
            return

        text = str(text).replace("\r\n", "\n").replace("\r", "\n")
        is_multiline = "\n" in text
        size = int(base_size if base_size is not None else field.get("size", 32))
        min_size = 8
        # Для ФИО отключаем центрирование принудительно: все строки имени
        # начинаются от одной левой координаты. Остальные поля сохраняют
        # выбранное пользователем выравнивание.
        is_full_name = (
            field.get("source") == "__FULL_NAME__"
            or str(field.get("name", "")).strip().casefold() == "фио"
        )
        align = "left" if is_full_name else field.get("align", "left")
        # Поддерживаем только левое и правое выравнивание.
        if align == "center" or align not in ("left", "right"):
            align = "left"
        pil_align = align
        spacing = max(2, int(size * 0.12))

        def load_font(font_size):
            return system_font(
                font_size,
                field.get("bold", False),
                field.get("font_path"),
                field.get("font_family", "Arial"),
            )

        font = load_font(size)

        def get_box(current_font):
            if is_multiline:
                return draw.multiline_textbbox(
                    (0, 0), text, font=current_font,
                    spacing=spacing, align=pil_align,
                )
            return draw.textbbox((0, 0), text, font=current_font)

        box = get_box(font)
        while size > min_size and (box[2] - box[0]) > max_width:
            size -= 1
            font = load_font(size)
            spacing = max(2, int(size * 0.12))
            box = get_box(font)

        left, top, right, bottom = box
        if align == "left":
            tx = x - left
        elif align == "right":
            tx = x - right
        else:
            tx = x - (left + right) / 2
        ty = y - (top + bottom) / 2
        position = (int(round(tx)), int(round(ty)))
        fill = field.get("color", "#172033")

        if is_multiline:
            draw.multiline_text(
                position, text, font=font, fill=fill,
                spacing=spacing, align=pil_align,
            )
        else:
            draw.text(position, text, font=font, fill=fill)

    def draw_certificate(self, row=0):
        if self.template is None:
            return None

        img = self.template.copy().convert("RGB")
        draw = ImageDraw.Draw(img)

        vals = (
            self.values_for_row(row)
            if self.data is not None and len(self.data) > row
            else {
                f["name"]: (
                    "Предпросмотр"
                    if f.get("source") == "__FULL_NAME__"
                    else f.get("name", "")
                )
                for f in self.fields
            }
        )

        for field in self.fields:
            text = str(vals.get(field["name"], ""))
            if not text:
                continue

            x = field.get("x", 0.5) * img.width
            y = field.get("y", 0.5) * img.height
            self.draw_field_text(
                draw,
                field,
                text,
                x,
                y,
                max_width=img.width * 0.82,
            )

        return img

    def canvas_zoom_in(self):
        self.canvas.zoom_in()

    def canvas_zoom_out(self):
        self.canvas.zoom_out()

    def canvas_zoom_reset(self):
        self.canvas.reset_zoom()

    def refresh_preview(self):
        if self.template is None:
            self.canvas.set_data(None, self.fields)
            return
        # The same Pillow rendering routine is used for preview and export.
        preview = self.draw_certificate(0)
        self.canvas.set_data(preview, self.fields)
        self.preview_name.setText(
            "Предпросмотр • "
            + (
                str(self.data.iloc[0, 0])
                if self.data is not None and len(self.data)
                else "пример"
            )
        )

    def canvas_moved(self, index, x, y):
        if index < len(self.fields):
            self.fields[index]["x"] = x
            self.fields[index]["y"] = y
            self.refresh_preview()

    # ==========================================
    # PRINT ENGINE
    # ==========================================

    def get_print_page_size(self):
        """Размер физической страницы в миллиметрах."""

        paper = self.paper_combo.currentText()

        if paper == "A5":
            width, height = 148, 210
        else:
            width, height = 210, 297

        if self.orientation_combo.currentData() == "landscape":
            width, height = height, width

        return width, height

    
    def build_print_image(self, row=0):
        """
        Создаёт страницу для печати в разрешении 300 DPI.
        full — фон + текст.
        text — только текст на белой странице.
        """
        if self.template is None:
            raise RuntimeError("Сначала загрузите шаблон.")

        dpi = 300
        mm_to_px = dpi / 25.4

        page_width_mm, page_height_mm = self.get_print_page_size()
        page_width = int(page_width_mm * mm_to_px)
        page_height = int(page_height_mm * mm_to_px)

        page = Image.new("RGB", (page_width, page_height), "white")
        draw = ImageDraw.Draw(page)

        margin = self.print_margin.value() * mm_to_px
        available_width = page_width - margin * 2
        available_height = page_height - margin * 2

        template_width, template_height = self.template.size
        fit_scale = min(
            available_width / template_width,
            available_height / template_height,
        )

        user_scale = self.print_scale.value() / 100
        scale = fit_scale * user_scale

        new_width = max(1, int(template_width * scale))
        new_height = max(1, int(template_height * scale))

        offset_x = int(
            (page_width - new_width) / 2
            + self.offset_x_spin.value() * mm_to_px
        )
        offset_y = int(
            (page_height - new_height) / 2
            + self.offset_y_spin.value() * mm_to_px
        )

        text_only = self.print_mode_combo.currentData() == "text"

        if not text_only:
            resized = self.template.resize(
                (new_width, new_height),
                Image.Resampling.LANCZOS,
            )
            page.paste(resized, (offset_x, offset_y))

        if self.data is not None and 0 <= row < len(self.data):
            values = self.values_for_row(row)
        else:
            values = {
                f["name"]: (
                    "Предпросмотр"
                    if f.get("source") == "__FULL_NAME__"
                    else f.get("name", "")
                )
                for f in self.fields
            }

        for field in self.fields:
            text = str(values.get(field["name"], ""))
            if not text:
                continue

            x = offset_x + field.get("x", 0.5) * new_width
            y = offset_y + field.get("y", 0.5) * new_height

            self.draw_field_text(
                draw,
                field,
                text,
                x,
                y,
                max_width=new_width * 0.82,
                base_size=max(1, int(field.get("size", 32) * scale)),
            )

        return page


    def pil_image_to_qimage(self, image):
        """Безопасное преобразование Pillow RGB в QImage."""

        raw = image.tobytes("raw", "RGB")

        return QImage(
            raw, image.width, image.height, image.width * 3, QImage.Format_RGB888
        ).copy()

    def preview_print(self):
        """Открывает отдельное окно предпросмотра."""

        if self.template is None:
            QMessageBox.warning(
                self, "Нет шаблона", "Сначала загрузите шаблон сертификата."
            )
            return

        try:
            image = self.build_print_image(0)

            dialog = QDialog(self)
            dialog.setWindowTitle("Предпросмотр печати")
            dialog.resize(850, 850)

            layout = QVBoxLayout(dialog)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)

            label = QLabel()
            label.setAlignment(Qt.AlignCenter)

            pixmap = QPixmap.fromImage(self.pil_image_to_qimage(image))

            label.setPixmap(
                pixmap.scaled(780, 740, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

            scroll.setWidget(label)
            layout.addWidget(scroll)

            info = QLabel(
                f"Бумага: {self.paper_combo.currentText()} | "
                f"Масштаб: {self.print_scale.value()}% | "
                f"X: {self.offset_x_spin.value()} мм | "
                f"Y: {self.offset_y_spin.value()} мм"
            )

            layout.addWidget(info)

            dialog.exec()

        except Exception as e:
            QMessageBox.critical(self, "Ошибка предпросмотра", str(e))

    def create_printer(self):
        """Создаёт и настраивает принтер."""

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setResolution(300)

        paper = (
            QPageSize.PageSizeId.A5
            if self.paper_combo.currentText() == "A5"
            else QPageSize.PageSizeId.A4
        )

        orientation = (
            QPageLayout.Orientation.Portrait
            if self.orientation_combo.currentData() == "portrait"
            else QPageLayout.Orientation.Landscape
        )

        page_layout = QPageLayout(
            QPageSize(paper),
            orientation,
            QMarginsF(0, 0, 0, 0),
            QPageLayout.Unit.Millimeter
        )

        printer.setPageLayout(page_layout)
        printer.setFullPage(True)

        return printer
    def send_to_printer(self, rows):
        """Отправляет выбранные записи на принтер."""

        try:
            print("PRINT: функция запущена")

            printer = self.create_printer()
            print("PRINT: принтер создан")

            dialog = QPrintDialog(printer, self)
            dialog.setWindowTitle("Выбор принтера")
            print("PRINT: диалог создан")

            result = dialog.exec()
            print("PRINT: результат диалога:", result)

            if result != QPrintDialog.DialogCode.Accepted:
                print("PRINT: печать отменена")
                return

            print("PRINT: диалог подтверждён")

            printer.setFullPage(True)
            painter = QPainter()

            if not painter.begin(printer):
                raise RuntimeError("Не удалось подключиться к принтеру.")

            try:
                for index, row in enumerate(rows):
                    if index > 0 and not printer.newPage():
                        raise RuntimeError("Не удалось создать следующую страницу.")

                    image = self.build_print_image(row)
                    qimage = self.pil_image_to_qimage(image)
                    target = printer.pageLayout().fullRectPixels(
                        printer.resolution()
                    )
                    painter.drawImage(target, qimage)

            finally:
                painter.end()

            print("PRINT: завершено")

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self,
                "Ошибка печати",
                f"{e}\n\nПодробности выведены в консоль."
            )

    def test_print(self):
        """Тестовая печать первой записи."""

        if self.template is None:
            QMessageBox.warning(self, "Нет шаблона", "Сначала загрузите шаблон.")
            return

        self.send_to_printer([0])

    def print_certificates(self):
        """Печать одной или всех записей."""

        if self.template is None:
            QMessageBox.warning(self, "Нет шаблона", "Сначала загрузите шаблон.")
            return

        if self.data is None or len(self.data) == 0:
            QMessageBox.warning(self, "Нет данных", "Сначала загрузите Excel или CSV.")
            return

        if self.print_all_check.isChecked():
            rows = list(range(len(self.data)))
        else:
            rows = [0]

        answer = QMessageBox.question(
            self,
            "Подтверждение печати",
            f"Будет отправлено на печать страниц: {len(rows)}.\nПродолжить?",
            QMessageBox.Yes | QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        self.send_to_printer(rows)

    def _project_payload(self):
        return {
            "template_path": self.template_path,
            "excel_path": self.excel_path,
            "fields": self.fields,
            "print_settings": {
                "mode": self.print_mode_combo.currentData(),
                "paper": self.paper_combo.currentText(),
                "orientation": self.orientation_combo.currentData(),
                "scale": self.print_scale.value(),
                "offset_x": self.offset_x_spin.value(),
                "offset_y": self.offset_y_spin.value(),
                "margin": self.print_margin.value(),
            },
        }

    def refresh_project_library(self):
        if not hasattr(self, "projects_list"):
            return
        self.projects_list.clear()
        folder = projects_directory()
        for path in sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            item = QListWidgetItem(path.stem)
            item.setData(Qt.UserRole, str(path))
            self.projects_list.addItem(item)

    def save_to_library(self):
        if self.template is None:
            QMessageBox.warning(self, "Нет шаблона", "Сначала загрузите шаблон сертификата.")
            return
        name, ok = QInputDialog.getText(self, "Сохранить проект", "Название проекта:")
        if not ok or not name.strip():
            return
        safe_name = re.sub(r'[\\/:*?"<>|]+', "_", name).strip(" .") or "Проект"
        folder = projects_directory()
        target = folder / (safe_name + ".json")
        payload = self._project_payload()
        # Копируем фон внутрь папки проекта, чтобы проект не зависел от исходного пути.
        try:
            import shutil
            if self.template_path and Path(self.template_path).is_file():
                ext = Path(self.template_path).suffix.lower()
                asset = folder / (safe_name + "_шаблон" + ext)
                shutil.copy2(self.template_path, asset)
                payload["template_path"] = str(asset)
            if self.excel_path and Path(self.excel_path).is_file():
                ext = Path(self.excel_path).suffix.lower()
                data_asset = folder / (safe_name + "_данные" + ext)
                shutil.copy2(self.excel_path, data_asset)
                payload["excel_path"] = str(data_asset)
            with open(target, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            self.refresh_project_library()
            QMessageBox.information(self, "Сохранено", f"Проект «{safe_name}» добавлен во вкладку «Мои проекты».")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка сохранения", str(e))

    def _selected_library_path(self):
        item = self.projects_list.currentItem() if hasattr(self, "projects_list") else None
        return Path(item.data(Qt.UserRole)) if item else None

    def open_selected_library_project(self):
        path = self._selected_library_path()
        if path and path.exists():
            self.load_project_file(str(path))
            self.tabs.setCurrentIndex(0)

    def rename_library_project(self):
        path = self._selected_library_path()
        if not path:
            return
        name, ok = QInputDialog.getText(self, "Переименовать проект", "Новое название:", text=path.stem)
        if ok and name.strip():
            target = path.with_name(re.sub(r'[\\/:*?"<>|]+', "_", name).strip() + ".json")
            try:
                path.rename(target)
                self.refresh_project_library()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def delete_library_project(self):
        path = self._selected_library_path()
        if not path:
            return
        answer = QMessageBox.question(self, "Удалить проект", f"Удалить «{path.stem}»?")
        if answer == QMessageBox.Yes:
            try:
                path.unlink()
                self.refresh_project_library()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def load_project_file(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                project = json.load(f)
            self.template_path = project.get("template_path")
            self.excel_path = project.get("excel_path")
            self.fields = project.get("fields", [])
            settings = project.get("print_settings", {})
            mode = settings.get("mode", "full")
            self.print_mode_combo.setCurrentIndex(max(0, self.print_mode_combo.findData(mode)))
            self.paper_combo.setCurrentIndex(max(0, self.paper_combo.findText(settings.get("paper", "A4"))))
            orientation = settings.get("orientation", "portrait")
            self.orientation_combo.setCurrentIndex(max(0, self.orientation_combo.findData(orientation)))
            self.print_scale.setValue(int(settings.get("scale", 100)))
            self.offset_x_spin.setValue(float(settings.get("offset_x", 0)))
            self.offset_y_spin.setValue(float(settings.get("offset_y", 0)))
            self.print_margin.setValue(float(settings.get("margin", 5)))
            if self.template_path and os.path.exists(self.template_path):
                self.template = (render_pdf_page(self.template_path) if self.template_path.lower().endswith(".pdf")
                                 else Image.open(self.template_path).convert("RGB"))
            else:
                self.template = None
            if self.excel_path and os.path.exists(self.excel_path):
                self.data = (pd.read_csv(self.excel_path, dtype=str).fillna("") if self.excel_path.lower().endswith(".csv")
                             else pd.read_excel(self.excel_path, dtype=str).fillna(""))
            else:
                self.data = None
            self.template_label.setText(Path(self.template_path).name if self.template_path else "Шаблон не загружен")
            self.excel_label.setText(f"{Path(self.excel_path).name} • {len(self.data)} записей" if self.data is not None else "Данные не загружены")
            self.current_index = 0
            self.refresh_fields()
            self.refresh_preview()
            QMessageBox.information(self, "Готово", f"Проект «{Path(path).stem}» открыт.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка открытия проекта", str(e))

    def save_project(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить проект",
            "certigen_project.json",
            "CertiGen project (*.json)",
        )
        if not path:
            return
        obj = {
            "template_path": self.template_path,
            "excel_path": self.excel_path,
            "fields": self.fields,
            "print_settings": {
                "mode": self.print_mode_combo.currentData(),
                "paper": self.paper_combo.currentText(),
                "orientation": self.orientation_combo.currentData(),
                "scale": self.print_scale.value(),
                "offset_x": self.offset_x_spin.value(),
                "offset_y": self.offset_y_spin.value(),
                "margin": self.print_margin.value(),
            },
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=2)
            QMessageBox.information(
                self, "Проект сохранён", "Настройки проекта сохранены."
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Открыть проект CertiGen", "", "CertiGen Project (*.json)"
            )

        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                project = json.load(f)

            self.template_path = project.get("template_path")
            self.excel_path = project.get("excel_path")

            self.fields = project.get("fields", [])

            # Восстанавливаем настройки печати
            print_settings = project.get("print_settings", {})

            if hasattr(self, "print_mode_combo"):
                self.print_mode_combo.setCurrentIndex(print_settings.get("mode", 0))

            if hasattr(self, "paper_combo"):
                self.paper_combo.setCurrentIndex(print_settings.get("paper", 0))

            if hasattr(self, "orientation_combo"):
                self.orientation_combo.setCurrentIndex(
                    print_settings.get("orientation", 0)
                )

            if hasattr(self, "scale_spin"):
                self.scale_spin.setValue(print_settings.get("scale", 100))

            if hasattr(self, "offset_x_spin"):
                self.offset_x_spin.setValue(print_settings.get("offset_x", 0))

            if hasattr(self, "offset_y_spin"):
                self.offset_y_spin.setValue(print_settings.get("offset_y", 0))

            if hasattr(self, "margin_spin"):
                self.margin_spin.setValue(print_settings.get("margin", 5))

            # Загружаем шаблон
            if self.template_path and os.path.exists(self.template_path):
                if self.template_path.lower().endswith(".pdf"):
                    self.template = render_pdf_page(self.template_path)
                else:
                    self.template = Image.open(self.template_path).convert("RGB")
            else:
                self.template = None
                self.template_path = None

            # Загружаем Excel/CSV
            if self.excel_path and os.path.exists(self.excel_path):
                if self.excel_path.lower().endswith(".csv"):
                    self.data = pd.read_csv(self.excel_path, dtype=str).fillna("")
                else:
                    self.data = pd.read_excel(self.excel_path, dtype=str).fillna("")
            else:
                self.data = None
                self.excel_path = None

            self.current_index = 0

            self.refresh_source_combo()
            self.refresh_fields()
            self.refresh_preview()

            QMessageBox.information(self, "Готово", "Проект успешно открыт!")
            self.refresh_project_library()

        except Exception as e:
            QMessageBox.critical(
                self, "Ошибка открытия проекта", f"Не удалось открыть проект:\n{e}"
            )

    def generate(self):
            if self.template is None or self.data is None:
                QMessageBox.warning(
                    self,
                    "Не хватает данных",
                    "Сначала загрузите шаблон и таблицу Excel.",
                )
                return
            missing = [f["name"] for f in self.fields if not f.get("source")]
            if missing:
                ans = QMessageBox.question(
                    self,
                    "Не сопоставлены поля",
                    "Не сопоставлены источники: "
                    + ", ".join(missing)
                    + ". Продолжить?",
                )
                if ans != QMessageBox.Yes:
                    return
            out = QFileDialog.getExistingDirectory(
                self, "Выберите папку для результатов"
            )
            if not out:
                return
            mode = self.format_combo.currentIndex()
            png_dir = Path(out) / "PNG"
            pdf_dir = Path(out) / "PDF"
            if mode in (0, 2):
                png_dir.mkdir(exist_ok=True)
            if mode in (1, 2):
                pdf_dir.mkdir(exist_ok=True)
            combined = []
            self.progress.setMaximum(max(1, len(self.data)))
            self.progress.setValue(0)
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                from reportlab.pdfgen import canvas as pdfcanvas
                from reportlab.lib.utils import ImageReader

                for i in range(len(self.data)):
                    img = self.draw_certificate(i)
                    name = " ".join(
                        str(self.data.iloc[i][c]).strip()
                        for c in self.data.columns
                        if str(c).strip().lower()
                        in [
                            "фамилия",
                            "имя",
                            "last name",
                            "first name",
                            "surname",
                            "name",
                        ]
                    )
                    name = (
                        re.sub(r'[\\/:*?"<>|]+', "_", name).strip()
                        or f"certificate_{i + 1:03d}"
                    )
                    if mode in (0, 2):
                        img.save(png_dir / f"{i + 1:03d}_{name}.png", dpi=(300, 300))
                    if mode in (1, 2):
                        dest = pdf_dir / f"{i + 1:03d}_{name}.pdf"
                        c = pdfcanvas.Canvas(
                            str(dest),
                            pagesize=(img.width * 72 / 300, img.height * 72 / 300),
                        )
                        c.drawImage(
                            ImageReader(img),
                            0,
                            0,
                            width=img.width * 72 / 300,
                            height=img.height * 72 / 300,
                        )
                        c.save()
                        if self.single_pdf.isChecked():
                            combined.append(img.copy())
                    self.progress.setValue(i + 1)
                    QApplication.processEvents()
                if mode in (1, 2) and self.single_pdf.isChecked() and combined:
                    dest = Path(out) / "Все_сертификаты.pdf"
                    first = combined[0]
                    c = pdfcanvas.Canvas(
                        str(dest),
                        pagesize=(first.width * 72 / 300, first.height * 72 / 300),
                    )
                    for img in combined:
                        c.setPageSize((img.width * 72 / 300, img.height * 72 / 300))
                        c.drawImage(
                            ImageReader(img),
                            0,
                            0,
                            width=img.width * 72 / 300,
                            height=img.height * 72 / 300,
                        )
                        c.showPage()
                    c.save()
                QMessageBox.information(
                    self,
                    "Готово",
                    f"Создано сертификатов: {len(self.data)}\\nПапка: {out}",
                )
            except Exception as e:
                QMessageBox.critical(self, "Ошибка генерации", str(e))
            finally:
                QApplication.restoreOverrideCursor()

class SplashLogo(QWidget):
    def __init__(self):
        super().__init__()
        self.progress = 0.0
        self.setFixedSize(160, 150)

    def set_progress(self, value):
        self.progress = value
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        t = self.progress
        scale = 0.45 + 0.55 * t
        angle = -90 * (1 - t)
        offset_y = 32 * (1 - t)

        p.translate(self.width() / 2, self.height() / 2 + offset_y)
        p.rotate(angle)
        p.scale(scale, scale)

        white = QColor("#EAF0FA")
        blue = QColor("#4D8DFF")

        # Контур сертификата
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(white, 5, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.drawRoundedRect(-43, -48, 86, 100, 10, 10)

        # Строки на сертификате
        p.setPen(QPen(white, 5, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        p.drawLine(-27, -25, 12, -25)
        p.drawLine(-27, -8, 2, -8)

        # Синяя печать
        p.setBrush(QColor("#182B4A"))
        p.setPen(QPen(blue, 5))
        p.drawEllipse(QPointF(23, 18), 25, 25)

        # Галочка
        check = QPainterPath()
        check.moveTo(11, 18)
        check.lineTo(20, 27)
        check.lineTo(36, 9)

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(blue, 5, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.drawPath(check)


class CertiGenSplash(QWidget):
    def __init__(self):
        super().__init__()

        self.main_window = None
        self.setFixedSize(560, 340)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("""
            QWidget {
                background: transparent;
                color: #FFFFFF;
                font-family: 'Segoe UI';
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.logo = SplashLogo()
        layout.addWidget(self.logo, alignment=Qt.AlignmentFlag.AlignCenter)

        title = QLabel("CertiGen")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size: 38pt;
            font-weight: 800;
            color: #F2F5FA;
            letter-spacing: 1px;
        """)
        layout.addWidget(title)

        tagline = QLabel("СОЗДАВАЙ  •  ГЕНЕРИРУЙ  •  ПЕЧАТАЙ")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setStyleSheet("""
            font-size: 9pt;
            color: #9AA6B8;
            letter-spacing: 2px;
        """)
        layout.addWidget(tagline)

        self.animation = QVariantAnimation(self)
        self.animation.setDuration(900)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self.logo.set_progress)
        self.animation.finished.connect(
            lambda: QTimer.singleShot(150, self.finish)
        )

    def start(self):
        screen = QApplication.primaryScreen()
        if screen:
            geometry = screen.availableGeometry()
            self.move(
                geometry.center().x() - self.width() // 2,
                geometry.center().y() - self.height() // 2
            )

        self.show()
        self.animation.start()

    def finish(self):
        self.main_window = CertiGenWindow()
        self.main_window.setWindowOpacity(0)
        self.main_window.show()

        self.fade_animation = QVariantAnimation(self)
        self.fade_animation.setDuration(500)
        self.fade_animation.setStartValue(0.0)
        self.fade_animation.setEndValue(1.0)
        self.fade_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade_animation.valueChanged.connect(
            self.main_window.setWindowOpacity
        )
        self.fade_animation.start()

        self.close()



if __name__ == "__main__":
    app = QApplication(sys.argv)

    splash = CertiGenSplash()
    splash.start()

    sys.exit(app.exec())


