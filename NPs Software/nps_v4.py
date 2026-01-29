import sys
import os
import numpy as np
import random
import string
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.ticker as ticker
import scipy.optimize as opt

from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QComboBox, QLabel,
    QFrame, QMessageBox, QInputDialog, QMenu, QScrollBar, QSizePolicy, QLineEdit,
    QSplitter, QHeaderView, QDialog
)
from PyQt5.QtGui import QColor, QFont, QTextCharFormat, QTextCursor, QIcon # Добавлен QIcon
from PyQt5.QtCore import Qt, QTimer

# --- Константы и настройки файла ---
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data.txt')
COLUMNS_DISPLAY = ["#", "D, nm", "EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]
COLUMNS_INTERNAL = ["#", "D", "EtOH", "H2O", "NH4OH", "TEOS"]

GRAPH_PARAMETERS = ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]
GROUPING_PARAMETERS = ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]

DISPLAY_TO_INTERNAL_MAP = {
    "D, nm": "D",
    "EtOH, ml": "EtOH",
    "H2O, ml": "H2O",
    "NH4OH, ml": "NH4OH",
    "TEOS, ml": "TEOS"
}
INTERNAL_TO_DISPLAY_MAP = {v: k for k, v in DISPLAY_TO_INTERNAL_MAP.items()}
INTERNAL_TO_DISPLAY_MAP["#"] = "#"

# Color definitions for D values (new constant for better organization)
D_COLOR_RANGES = [
    {"range": (170, 190), "color": "#E0BBE4", "label": "170-190 nm"},
    {"range": (190, 210), "color": "#9EDFFB", "label": "190-210 nm"},
    {"range": (210, 240), "color": "#B2F8BA", "label": "210-240 nm"},
    {"range": (240, 250), "color": "#FFFFB0", "label": "240-250 nm"},
    {"range": (250, 265), "color": "#FFD2A8", "label": "250-265 nm"},
    {"range": (265, 320), "color": "#FFB3B3", "label": "265-320 nm"},
]

# --- Функции для работы с данными ---

def parse_line(line):
    parts = line.strip().split(';')
    if len(parts) < 2:
        return None, False

    data = {}
    data[COLUMNS_INTERNAL[0]] = parts[0].strip()
    is_proh = False

    for part in parts[1:]:
        if '•' in part:
            key_val = part.split('•')
            if len(key_val) == 2:
                key = key_val[0].strip()
                value = key_val[1].strip()

                if key in COLUMNS_INTERNAL[1:]:
                    data[key] = value
                elif key == "D":
                    data["D"] = value
                elif key == "PrOH":
                    data["EtOH"] = value
                    is_proh = True

    for col_internal in COLUMNS_INTERNAL:
        if col_internal not in data:
            data[col_internal] = ""
    return data, is_proh

def format_data_to_line(data_dict, is_proh_row=False):
    parts = [data_dict[COLUMNS_INTERNAL[0]]]

    if data_dict.get("D"):
        parts.append(f"D•{data_dict['D']}")
    
    if data_dict.get("EtOH"):
        if is_proh_row:
            parts.append(f"PrOH•{data_dict['EtOH']}")
        else:
            parts.append(f"EtOH•{data_dict['EtOH']}")

    if data_dict.get("H2O"):
        parts.append(f"H2O•{data_dict['H2O']}")
    if data_dict.get("NH4OH"):
        parts.append(f"NH4OH•{data_dict['NH4OH']}")
    if data_dict.get("TEOS"):
        parts.append(f"TEOS•{data_dict['TEOS']}")
    return "; ".join(parts) + ";\n"

def load_data():
    data = []
    proh_flags = []
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    parsed, is_proh = parse_line(line)
                    if parsed:
                        data.append(parsed)
                        proh_flags.append(is_proh)
        except Exception as e:
            QMessageBox.critical(None, "Ошибка загрузки", f"Не удалось загрузить данные из файла {DATA_FILE}.\nОшибка: {e}")
            sys.exit(1) # Выход из приложения при критической ошибке загрузки
    return data, proh_flags

def save_data(original_data_list, original_proh_flags_list):
    print(f"[DEBUG] Attempting to save to: {os.path.abspath(DATA_FILE)}")
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:    
            for i, item in enumerate(original_data_list):
                f.write(format_data_to_line(item, original_proh_flags_list[i]))
        print("[DEBUG] Data successfully written to file.")
    except Exception as e:
        print(f"[ERROR] Failed to save data: {e}")
        QMessageBox.critical(None, "Ошибка сохранения", f"Не удалось сохранить данные в файл {DATA_FILE}.\nОшибка: {e}")

# --- Класс приложения ---

class DataApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Синтез наночастиц SiO2")
        self.setGeometry(100, 100, 1050, 650) # Увеличена ширина окна

        # self.data и self.proh_flags больше не являются отсортированными копиями,
        # self.original_order_data - единственный источник данных для сохранения/добавления/удаления
        self.original_order_data = [] # Список данных в исходном порядке (для сохранения и как источник)
        self.original_order_proh_flags = [] # Соответствующие флаги PrOH для self.original_order_data
        
        # Сохраняем исходный порядок данных при загрузке для специальной сортировки первого столбца
        self._initial_load_data = []
        self._initial_load_proh_flags = []

        # Для отслеживания текущей сортировки
        # Устанавливаем сортировку по умолчанию: столбец # (индекс 0) в обратном порядке
        self._current_sort_column = 0 # Индекс столбца "#"
        self._current_sort_order = Qt.DescendingOrder # Порядок по убыванию (обратный)

        self.current_editor = None
        self.current_row = None
        self.current_column_idx = None

        self.init_ui()
        self.load_initial_data()
        
        # !!! Важное изменение здесь:
        # Вместо прямого populate_table, вызываем sort_table, чтобы применить начальную сортировку
        self.sort_table(self._current_sort_column, toggle_indicator=False) # Применяем сортировку без ее инвертирования
        
        self.update_graph() # Изначальное состояние графика

        # Устанавливаем начальный текст координат
        x_param_name_short = self.param_selector.currentText().split(',')[0].strip()
        self.coords_label.setText(f"{x_param_name_short}: ? D: ?")

    def init_ui(self):
        # --- Основной виджет и макет ---
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)

        # --- Разделитель для двух основных секций ---
        self.splitter = QSplitter(Qt.Horizontal)
        self.main_layout.addWidget(self.splitter)

        # --- Левая секция: Таблица и кнопки ---
        self.left_frame = QFrame(self)
        self.left_frame.setFrameShape(QFrame.StyledPanel)
        self.left_frame.setFrameShadow(QFrame.Raised)
        self.left_frame_layout = QVBoxLayout(self.left_frame)
        self.splitter.addWidget(self.left_frame)
        self.left_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding) # Убедимся, что рамка расширяется

        self.table_widget = QTableWidget(self) # Используем QTableWidget
        self.table_widget.setColumnCount(len(COLUMNS_DISPLAY))
        self.table_widget.setHorizontalHeaderLabels(COLUMNS_DISPLAY) # Заголовки столбцов
        self.table_widget.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.table_widget.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers) # Отключаем стандартное редактирование
        self.table_widget.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding) # Убедимся, что таблица расширяется

        # Отключаем встроенную сортировку - будем делать вручную
        self.table_widget.setSortingEnabled(False) 
        self.table_widget.horizontalHeader().sectionClicked.connect(self.sort_table) # Подключаем клик по заголовку
        self.table_widget.horizontalHeader().setSortIndicatorShown(True) # Включаем отображение индикатора сортировки

        # Установка поведения выделения - вся строка
        self.table_widget.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows) 

        # Установка ширины столбцов
        column_widths = {
            "#": 55,
            "D, nm": 70,
            "EtOH, ml": 70,
            "H2O, ml": 70,
            "NH4OH, ml": 90, # Увеличена ширина
            "TEOS, ml": 70
        }
        for i, col_name in enumerate(COLUMNS_DISPLAY):
            self.table_widget.setColumnWidth(i, column_widths.get(col_name, 60))

        # Настройка поведения изменения размера столбцов
        header = self.table_widget.horizontalHeader()
        header.setSectionsMovable(False) # Запрет на перемещение столбцов
        header.setSectionResizeMode(0, QHeaderView.Interactive) # Для '#' интерактивный
        for i in range(1, len(COLUMNS_DISPLAY)):
            header.setSectionResizeMode(i, QHeaderView.Stretch) # Остальные - растягиваются

        # Установка высоты строк напрямую
        self.table_widget.verticalHeader().setDefaultSectionSize(16) # Устанавливаем высоту строк
        self.table_widget.verticalHeader().setVisible(False) # Скрываем вертикальные заголовки, если они не нужны

        self.left_frame_layout.addWidget(self.table_widget)

        # Подключение сигналов QTableWidget
        self.table_widget.cellDoubleClicked.connect(self.on_cell_double_clicked)
        self.table_widget.itemSelectionChanged.connect(self.update_graph)
        

        # --- Цветовая шкала (её отрисовка, но не форматирование таблицы) ---
        self.color_scale_frame = QFrame(self.left_frame)
        self.color_scale_frame.setFrameShape(QFrame.StyledPanel)
        self.color_scale_frame.setFrameShadow(QFrame.Sunken)
        self.color_scale_layout = QVBoxLayout(self.color_scale_frame)
        self.color_scale_layout.setContentsMargins(5, 5, 5, 5)
        
        self.color_scale_title = QLabel("D, nm Цветовая шкала")
        self.color_scale_title.setFont(QFont("Arial", 9, QFont.Bold))
        self.color_scale_title.setAlignment(Qt.AlignCenter)
        self.color_scale_layout.addWidget(self.color_scale_title)

        self.color_canvas_widget = QWidget(self.color_scale_frame)
        self.color_canvas_widget.setMinimumHeight(30)
        self.color_canvas_widget.setMaximumHeight(30)
        self.color_canvas_widget.setStyleSheet("background-color: white; border: 0.5px solid gray;")
        self.color_canvas_widget.paintEvent = self.draw_color_scale_pyqt
        self.color_scale_layout.addWidget(self.color_canvas_widget)
        
        self.left_frame_layout.addWidget(self.color_scale_frame)


        self.button_frame = QWidget(self.left_frame)
        self.button_layout = QHBoxLayout(self.button_frame)
        self.left_frame_layout.addWidget(self.button_frame)

        self.add_button = QPushButton("Добавить запись")
        self.add_button.setObjectName("btn_add") # Установка objectName для зеленой кнопки
        self.add_button.clicked.connect(self.add_record)
        self.button_layout.addWidget(self.add_button)

        self.delete_button = QPushButton("Удалить запись")
        self.delete_button.setObjectName("btn_delete") # Установка objectName для красной кнопки
        self.delete_button.clicked.connect(self.delete_selected_records)
        self.button_layout.addWidget(self.delete_button)
        
        self.calculate_avg_button = QPushButton("Расчет среднего D")
        self.calculate_avg_button.setObjectName("btn_1") # Установка objectName
        self.calculate_avg_button.clicked.connect(self.open_average_calculator)
        self.button_layout.addWidget(self.calculate_avg_button)

        self.button_layout.addStretch(1) # Для выравнивания кнопки "Выйти" вправо

        # ИЗМЕНЕНИЕ: Заменяем кнопку "Выйти" на "f(t)"
        self.ft_button = QPushButton("f(t)")
        self.ft_button.setObjectName("btn_ft") # Установка objectName для оранжевой кнопки
        self.ft_button.clicked.connect(self.open_saturation_window) # Подключаем новый метод
        self.button_layout.addWidget(self.ft_button)


        # --- Правая секция: График ---
        self.right_frame = QFrame(self)
        self.right_frame.setFrameShape(QFrame.StyledPanel)
        self.right_frame.setFrameShadow(QFrame.Raised)
        self.right_frame_layout = QVBoxLayout(self.right_frame)
        self.right_frame_layout.setContentsMargins(0, 0, 0, 0) # Убраны отступы для прижатия
        self.right_frame_layout.setSpacing(2) # Уменьшенное расстояние между элементами
        self.splitter.addWidget(self.right_frame)
        self.right_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding) # Убедимся, что рамка расширяется

        self.graph_control_frame = QWidget(self.right_frame)
        self.graph_control_layout = QHBoxLayout(self.graph_control_frame)
        self.graph_control_layout.setContentsMargins(5,5,5,5) # Немного отступов для содержимого
        self.right_frame_layout.addWidget(self.graph_control_frame)

        self.graph_control_layout.addWidget(QLabel("Параметр X:"))
        self.param_selector = QComboBox()
        self.param_selector.addItems(GRAPH_PARAMETERS)
        self.param_selector.setCurrentText(GRAPH_PARAMETERS[3]) # TEOS по умолчанию
        self.param_selector.currentIndexChanged.connect(self.update_graph)
        self.graph_control_layout.addWidget(self.param_selector)

        self.graph_control_layout.addSpacing(10) # Отступ

        self.graph_control_layout.addWidget(QLabel("Группировать по:"))
        self.group_selector = QComboBox()
        self.group_selector.addItems(["Нет"] + GROUPING_PARAMETERS)
        self.group_selector.setCurrentText("EtOH, ml") # Группировка по EtOH по умолчанию
        self.group_selector.currentIndexChanged.connect(self.update_graph)
        self.graph_control_layout.addWidget(self.group_selector)
        
        self.graph_control_layout.addStretch(1) # Растягиваем, чтобы отодвинуть координаты вправо

        # Рамка для координат
        self.coords_frame = QFrame(self.graph_control_frame)
        self.coords_frame.setFrameShape(QFrame.Box)
        self.coords_frame.setFrameShadow(QFrame.Sunken)
        self.coords_frame.setStyleSheet("background-color: white;")
        self.coords_frame_layout = QVBoxLayout(self.coords_frame)
        self.coords_frame_layout.setContentsMargins(5, 2, 5, 2) # Уменьшенные отступы
        self.coords_frame.setFixedSize(150, 30) # Фиксированный размер
        
        self.coords_label = QLabel("")
        self.coords_label.setFont(QFont("TkFixedFont", 10, QFont.Bold))
        self.coords_label.setAlignment(Qt.AlignCenter)
        self.coords_frame_layout.addWidget(self.coords_label)
        self.graph_control_layout.addWidget(self.coords_frame)

        # Matplotlib Figure and Canvas (график теперь не квадратный по умолчанию)
        self.figure, self.ax = plt.subplots(figsize=(5, 5), dpi=100) # figsize=(5, 5) - это только начальный размер
        self.canvas = FigureCanvas(self.figure)
        
        # Добавляем FigureCanvas напрямую в QVBoxLayout, без SquareCanvasContainer
        self.right_frame_layout.addWidget(self.canvas, 1) # Добавляем canvas с stretch factor 1
        
        # Привязываем события мыши к холсту Matplotlib
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_motion)
        self.canvas.mpl_connect("figure_enter_event", self.on_figure_enter)
        self.canvas.mpl_connect("figure_leave_event", self.on_figure_leave)

        # Устанавливаем пропорции сплиттера
        self.splitter.setSizes([500, 550]) # Увеличена ширина левой части для таблицы
        
        # Применяем QSS для стилизации TableWidget
        self.apply_table_style()
        # Применяем общие стили для кнопок и полей ввода
        self.apply_global_styles()

    def apply_table_style(self):
        self.table_widget.setStyleSheet("""
            QTableWidget {
                alternate-background-color: #F8F8F8; /* Светлый серый для чередующихся строк */
                background-color: white;
                selection-background-color: #3399FF; /* Синий для выделения */
                selection-color: white;
                font-family: Arial;
                font-size: 10pt;
            }
            QTableWidget::item {
                height: 16px; /* Уменьшена высота строки, но это теперь менее важно из-за setDefaultSectionSize */
            }
            QTableWidget::item:selected {
                font-weight: bold;
            }
            QTableWidget::horizontalHeader {
                background-color: #E0E0E0; /* Светло-серый фон заголовка */
                font-weight: bold;
                font-size: 10pt;
                border: 1px solid #C0C0C0;
                padding: 5px;
            }
            QTableWidget::horizontalHeader::section {
                background-color: #E0E0E0;
                border-right: 1px solid #C0C0C0;
            }
            /* Добавленные стили для состояний hover и pressed */
            QTableWidget::horizontalHeader::section:hover {
                background-color: #C8C8C8; /* Немного темнее при наведении */
            }
            QTableWidget::horizontalHeader::section:pressed {
                background-color: #A0A0A0; /* Темнее при нажатии */
            }
        """)

    def apply_global_styles(self):
        """Применяет общие стили для кнопок и полей ввода."""
        self.setStyleSheet("""
            QPushButton#btn_1 {
                background-color: #2159ff; /* Новый цвет */
                color: white;
                border: none;
                border-radius: 5px;
                padding: 7px 14px; /* Уменьшенный padding */
                font-size: 14px;
            }
            QPushButton#btn_1:hover {
                background-color: #1a4cd9; /* Темнее для hover */
            }
            QPushButton#btn_1:pressed {
                background-color: #153eaf; /* Ещё темнее для pressed */
                padding: 8px 13px 6px 15px; /* Смещение для эффекта нажатия, скорректировано */
            }
            
            QPushButton#btn_add {
                background-color: #28a745; /* Зеленый цвет для кнопки "Добавить" */
                color: white;
                border: none;
                border-radius: 5px;
                padding: 7px 14px;
                font-size: 14px;
            }
            QPushButton#btn_add:hover {
                background-color: #218838; /* Темнее для hover */
            }
            QPushButton#btn_add:pressed {
                background-color: #1e7e34; /* Ещё темнее для pressed */
                padding: 8px 13px 6px 15px;
            }

            QPushButton#btn_delete {
                background-color: #dc3545; /* Красный цвет для кнопки "Удалить" */
                color: white;
                border: none;
                border-radius: 5px;
                padding: 7px 14px;
                font-size: 14px;
            }
            QPushButton#btn_delete:hover {
                background-color: #c82333; /* Темнее для hover */
            }
            QPushButton#btn_delete:pressed {
                background-color: #bd2130; /* Ещё темнее для pressed */
                padding: 8px 13px 6px 15px;
            }
            
            /* Стили для новой кнопки f(t) */
            QPushButton#btn_ft {
                background-color: #ff8c00; /* Оранжевый цвет */
                color: white;
                border: none;
                border-radius: 5px;
                padding: 7px 14px;
                font-size: 14px;
            }
            QPushButton#btn_ft:hover {
                background-color: #e67e00; /* Темнее для hover */
            }
            QPushButton#btn_ft:pressed {
                background-color: #cc7100; /* Ещё темнее для pressed */
                padding: 8px 13px 6px 15px;
            }


            QLineEdit#input_1 {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 6px 8px; /* Невысокое поле */
                background-color: white;
                font-size: 13px;
            }
            QLineEdit#input_1:focus {
                border: 1px solid #28a745; /* Зеленая рамка при фокусе */
                outline: none;
            }
        """)

    def draw_color_scale_pyqt(self, event=None):
        """Отрисовывает цветовую шкалу на QWidget."""
        painter = QtGui.QPainter(self.color_canvas_widget)
        canvas_width = self.color_canvas_widget.width()
        canvas_height = self.color_canvas_widget.height()
        segment_width = canvas_width / len(D_COLOR_RANGES)

        # Draw the overall border for the canvas first
        painter.setPen(QColor("lightgray")) # Lighter border for the whole scale
        painter.drawRect(0, 0, canvas_width - 1, canvas_height - 1)

        for i, color_info in enumerate(D_COLOR_RANGES):
            x_start = i * segment_width
            x_end = (i + 1) * segment_width

            # Draw color rectangle
            painter.fillRect(int(x_start), 0, int(x_end - x_start), canvas_height, QColor(color_info["color"]))
            
            # Add label text
            text_rect = QtCore.QRectF(x_start, 0, segment_width, canvas_height)
            font = QFont("Arial", 9, QFont.Bold) # Use Arial, size 9, bold
            painter.setFont(font)
            painter.setPen(QColor("black")) # Keep text black for contrast
            painter.drawText(text_rect, Qt.AlignCenter, color_info["label"])

            # Draw vertical separator lines between segments
            if i < len(D_COLOR_RANGES) - 1: # Draw line for all but the last segment's right edge
                painter.setPen(QColor("gray")) # Slightly darker for internal separators
                painter.drawLine(int(x_end), 0, int(x_end), canvas_height)

        painter.end()

    def load_initial_data(self):
        """Загружает данные из файла при запуске приложения."""
        self.original_order_data, self.original_order_proh_flags = load_data()
        # Сохраняем копию данных, как они были загружены, для специальной сортировки первого столбца
        self._initial_load_data = self.original_order_data[:]
        self._initial_load_proh_flags = self.original_order_proh_flags[:]

    def populate_table(self, data_to_display, proh_flags_to_display):
        """Заполняет QTableWidget данными из переданных списков и применяет форматирование."""
        self.table_widget.setRowCount(len(data_to_display))
        self.table_widget.clearSelection() # Снимаем выделение
        
        for row_idx, row_data_internal in enumerate(data_to_display):
            is_proh_row = proh_flags_to_display[row_idx] # Флаг для текущей строки

            # Получаем значение D для текущей строки
            d_value_str = row_data_internal.get("D", "").strip().replace(',', '.')
            d_value = None
            try:
                d_value = float(d_value_str)
            except ValueError:
                pass # d_value остается None, если не удалось преобразовать

            for col_idx, col_display in enumerate(COLUMNS_DISPLAY):
                internal_key = DISPLAY_TO_INTERNAL_MAP.get(col_display, col_display)
                value = row_data_internal.get(internal_key, "")
                
                item = QTableWidgetItem()
                item.setTextAlignment(Qt.AlignCenter) # Центрируем текст в ячейке

                # Сбрасываем форматирование по умолчанию, чтобы избежать наслоений
                item.setBackground(QColor(Qt.white))
                item.setForeground(QColor(Qt.black))
                font = QFont()
                font.setBold(False)
                item.setFont(font)

                if col_display == "#":
                    item.setText(value)
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable) # Запретить редактирование столбца #
                    
                    # 1) Окрашивание ячеек столбца '#' по D значению
                    if d_value is not None:
                        for color_info in D_COLOR_RANGES:
                            min_d, max_d = color_info["range"]
                            if min_d <= d_value <= max_d:
                                item.setBackground(QColor(color_info["color"]))
                                break # Найдено соответствующее окрашивание
                else:
                    try:
                        # Попытка преобразовать в float для числовой сортировки
                        num_value = float(str(value).replace(',', '.'))
                        item.setData(Qt.DisplayRole, str(value)) # Для отображения
                        item.setData(Qt.EditRole, num_value)    # Для сортировки
                    except ValueError:
                        # Если не число, сохраняем как текст
                        item.setData(Qt.DisplayRole, str(value))
                        item.setData(Qt.EditRole, str(value)) # Для сортировки текстовых значений
                
                # --- Применение правил форматирования ---
                # 1) Строки с PrOH: Ячейка в столбце EtOH должна подсвечиваться фиолетовым
                if col_display == "EtOH, ml" and is_proh_row:
                    item.setBackground(QColor("#E0BBE4")) # Фиолетовый (тот же цвет, что и первый диапазон D, можно выбрать другой)

                # 2) Строки с XXX в столбце D: Ячейка с XXX в столбце D должна быть черной с белым жирным текстом
                if col_display == "D, nm" and str(value).lower() == "xxx":
                    item.setBackground(QColor(Qt.black))
                    item.setForeground(QColor(Qt.white))
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                # 3) Строки с XXX в остальных столбцах должны иметь красный жирный текст.
                elif col_display != "#" and str(value).lower() == "xxx": # Не "#" и не "D, nm" (D, nm уже обработан выше)
                    item.setForeground(QColor(Qt.red))
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)


                self.table_widget.setItem(row_idx, col_idx, item)
        
        # Устанавливаем индикатор сортировки на заголовке
        self.table_widget.horizontalHeader().setSortIndicator(self._current_sort_column, self._current_sort_order)

    def sort_table(self, column_index, toggle_indicator=True):
        """Обрабатывает сортировку таблицы по клику на заголовок."""
        if toggle_indicator:
            # Определяем порядок сортировки
            if self._current_sort_column == column_index:
                self._current_sort_order = Qt.DescendingOrder if self._current_sort_order == Qt.AscendingOrder else Qt.AscendingOrder
            else:
                self._current_sort_column = column_index
                self._current_sort_order = Qt.AscendingOrder # По умолчанию по возрастанию для нового столбца
        else:
            # Если toggle_indicator=False, то порядок сортировки уже задан
            # self._current_sort_column и self._current_sort_order не меняются.
            pass

        sorted_data = []
        sorted_proh_flags = []

        if column_index == 0: # Специальная сортировка для столбца "#" (оригинальный порядок / обратный)
            if self._current_sort_order == Qt.AscendingOrder:
                sorted_data = self._initial_load_data[:]
                sorted_proh_flags = self._initial_load_proh_flags[:]
            else:
                sorted_data = self._initial_load_data[::-1] # Обратный порядок
                sorted_proh_flags = self._initial_load_proh_flags[::-1]
        else: # Сортировка для остальных столбцов по значению
            internal_key = DISPLAY_TO_INTERNAL_MAP.get(COLUMNS_DISPLAY[column_index], COLUMNS_DISPLAY[column_index])
            
            # Собираем данные для сортировки: (значение, dict_данных, флаг_proh)
            sortable_items = []
            for i, row_data in enumerate(self.original_order_data):
                value = row_data.get(internal_key, "").strip().replace(',', '.')
                
                sortable_value = 0.0 # По умолчанию для 'XXX' или пустых строк, или нечисловых

                if value.lower() == 'xxx' or value == '':
                    sortable_value = 0.0
                else:
                    try:
                        sortable_value = float(value)
                    except ValueError:
                        # Если это не 'XXX' или пустая строка, но все равно не число,
                        # также обрабатываем как 0 для целей сортировки,
                        # чтобы такие значения не нарушали числовой порядок.
                        sortable_value = 0.0 

                sortable_items.append((sortable_value, row_data, self.original_order_proh_flags[i]))

            # Сортируем собранные элементы
            sortable_items.sort(key=lambda x: x[0], reverse=(self._current_sort_order == Qt.DescendingOrder))

            # Восстанавливаем отсортированные списки данных и флагов
            for item_tuple in sortable_items:
                sorted_data.append(item_tuple[1])
                sorted_proh_flags.append(item_tuple[2])

        self.populate_table(sorted_data, sorted_proh_flags)
        self.update_graph() # Обновляем график после сортировки

    def add_record(self):
        """Добавляет новую запись в данные и сохраняет файл, сохраняя сортировку."""
        new_hash = ''.join(random.choices(string.ascii_uppercase, k=3))
        new_record_data = {col: "XXX" for col in COLUMNS_INTERNAL}
        new_record_data[COLUMNS_INTERNAL[0]] = new_hash    
        self.original_order_data.append(new_record_data)
        self.original_order_proh_flags.append(False)    
        
        # Обновляем _initial_load_data, так как она используется для сортировки по оригинальному порядку
        self._initial_load_data.append(new_record_data)
        self._initial_load_proh_flags.append(False)

        save_data(self.original_order_data, self.original_order_proh_flags)
        
        # Если есть активная сортировка, пересортируем, но без инвертирования порядка
        if self._current_sort_column != -1:
            self.sort_table(self._current_sort_column, toggle_indicator=False)
        else: # Иначе просто обновим таблицу с новыми данными в конце
            self.populate_table(self.original_order_data, self.original_order_proh_flags)
        
        self.update_graph() # Обновляем график

    def delete_selected_records(self):
        """Удаляет выбранные записи из таблицы и файла, сохраняя сортировку."""
        selected_rows = sorted(list(set(index.row() for index in self.table_widget.selectedIndexes())), reverse=True)
        if not selected_rows:
            QMessageBox.warning(self, "Удаление", "Выберите одну или несколько записей для удаления.")
            return

        reply = QMessageBox.question(self, "Подтверждение удаления",    
                                   f"Вы действительно хотите удалить {len(selected_rows)} выбранных записей?",
                                   QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.No:
            return
        
        # Получаем хеш-значения удаляемых строк
        # Важно: это должны быть хеши из ТЕКУЩЕГО ОТОБРАЖЕНИЯ таблицы,
        # чтобы правильно удалить из self.original_order_data
        hashes_to_delete = []
        for r_idx in selected_rows:
            item = self.table_widget.item(r_idx, 0)
            if item:
                hashes_to_delete.append(item.text())

        # Создаем временные списки для новых данных
        temp_original_data = []
        temp_original_proh_flags = []
        
        # Фильтруем оригинальные данные, чтобы удалить соответствующие записи
        for i, original_row in enumerate(self.original_order_data):
            if original_row.get(COLUMNS_INTERNAL[0]) not in hashes_to_delete:
                temp_original_data.append(original_row)
                temp_original_proh_flags.append(self.original_order_proh_flags[i])
        
        self.original_order_data = temp_original_data
        self.original_order_proh_flags = temp_original_proh_flags

        # Также обновляем _initial_load_data после удаления
        self._initial_load_data = self.original_order_data[:]
        self._initial_load_proh_flags = self.original_order_proh_flags[:]

        save_data(self.original_order_data, self.original_order_proh_flags)
        
        # Если есть активная сортировка, пересортируем, но без инвертирования порядка
        if self._current_sort_column != -1:
            self.sort_table(self._current_sort_column, toggle_indicator=False)
        else: # Иначе просто обновим таблицу
            self.populate_table(self.original_order_data, self.original_order_proh_flags)
        
        self.update_graph() # Обновляем график

    def on_cell_double_clicked(self, row, column):
        """Обрабатывает двойной клик для редактирования ячейки."""
        print(f"[DEBUG] Double click detected on row: {row}, column: {column}.")
        
        if self.current_editor:
            print("[DEBUG] Existing editor found, saving current edit.")
            self.save_edit()

        # Запрещаем редактирование столбца "#"
        if column == 0:
            print("[DEBUG] Editing of '#' column is not allowed.")
            return

        self.current_row = row
        self.current_column_idx = column
        
        item = self.table_widget.item(row, column)
        current_value = item.text() if item else ""
        print(f"[DEBUG] Editing value: '{current_value}'")

        # Создаем QLineEdit как редактор
        self.current_editor = QLineEdit(self.table_widget)
        self.current_editor.setText(current_value)
        self.current_editor.setAlignment(Qt.AlignCenter) # Центрируем текст
        
        # Размещаем редактор поверх ячейки
        self.table_widget.setCellWidget(row, column, self.current_editor)
        self.current_editor.setFocus()
        
        self.current_editor.returnPressed.connect(self.save_edit)
        self.current_editor.editingFinished.connect(self.save_edit) # Срабатывает при потере фокуса

        # Добавляем контекстное меню (правый клик)
        self.current_editor.setContextMenuPolicy(Qt.CustomContextMenu)
        self.current_editor.customContextMenuRequested.connect(self.show_context_menu_for_editor)

        print("[DEBUG] Editor created and bound.")

    def show_context_menu_for_editor(self, pos):
        """Отображает контекстное меню для QLineEdit."""
        menu = QMenu(self.current_editor)
        paste_action = menu.addAction("Вставить")
        
        action = menu.exec_(self.current_editor.mapToGlobal(pos))
        if action == paste_action:
            self.current_editor.paste()

    def save_edit(self):
        """Сохраняет отредактированное значение ячейки."""
        print("[DEBUG] save_edit called.")
        if not self.current_editor or self.current_row is None or self.current_column_idx is None:
            print("[DEBUG] No editor or cell active, returning from save_edit.")
            return

        new_value = self.current_editor.text().strip()
        
        # Получаем хеш-значение редактируемой строки из ТЕКУЩЕГО ОТОБРАЖЕНИЯ таблицы
        hash_value_of_edited_row = self.table_widget.item(self.current_row, 0).text()
        print(f"[DEBUG] Saving edit for row with #: '{hash_value_of_edited_row}', new value: '{new_value}'")

        original_idx_to_update = -1
        # Находим соответствующую строку в исходных данных (original_order_data) по хешу
        for i, original_row_data_internal in enumerate(self.original_order_data):
            if original_row_data_internal.get(COLUMNS_INTERNAL[0]) == hash_value_of_edited_row:
                original_idx_to_update = i
                break

        if original_idx_to_update != -1:
            col_name_display = COLUMNS_DISPLAY[self.current_column_idx]
            col_name_internal = DISPLAY_TO_INTERNAL_MAP.get(col_name_display, col_name_display)
            print(f"[DEBUG] Found original index: {original_idx_to_update}, internal column: {col_name_internal}")
            
            # Специальная обработка для столбца EtOH (PrOH)
            if col_name_internal == "EtOH":
                # Получаем текущий статус PrOH для строки до обновления
                was_proh = self.original_order_proh_flags[original_idx_to_update]
                
                # По умолчанию новый статус такой же, как и старый, если явно не изменен
                new_proh_status = was_proh 
                
                # Очищаем new_value, удаляя префиксы "PrOH" или "EtOH"
                cleaned_value = new_value.strip()
                processed_value_lower = cleaned_value.lower()

                if processed_value_lower.startswith("proh"):
                    new_proh_status = True
                    cleaned_value = cleaned_value[len("proh"):].strip()
                elif processed_value_lower.startswith("etoh"):
                    new_proh_status = False
                    cleaned_value = cleaned_value[len("etoh"):].strip()
                
                self.original_order_proh_flags[original_idx_to_update] = new_proh_status
                # Сохраняем очищенное числовое значение
                self.original_order_data[original_idx_to_update][col_name_internal] = cleaned_value if cleaned_value else ""
            else:
                self.original_order_data[original_idx_to_update][col_name_internal] = new_value
            
            # Также обновляем _initial_load_data, так как она используется для сортировки по оригинальному порядку
            # Находим и обновляем соответствующую запись в _initial_load_data по хешу
            for i, initial_row_data_internal in enumerate(self._initial_load_data):
                if initial_row_data_internal.get(COLUMNS_INTERNAL[0]) == hash_value_of_edited_row:
                    self._initial_load_data[i][col_name_internal] = self.original_order_data[original_idx_to_update][col_name_internal]
                    self._initial_load_proh_flags[i] = self.original_order_proh_flags[original_idx_to_update]
                    break

            save_data(self.original_order_data, self.original_order_proh_flags)
            
            # Перезаполняем таблицу с текущей сортировкой, но без инвертирования порядка
            if self._current_sort_column != -1:
                self.sort_table(self._current_sort_column, toggle_indicator=False)
            else:
                self.populate_table(self.original_order_data, self.original_order_proh_flags)
            
            self.update_graph() # Обновляем график после сохранения
            
        else:
            print(f"[ERROR] Не удалось найти соответствующий элемент в self.original_order_data для обновления.")

        # Удаляем поле ввода после сохранения
        self.table_widget.removeCellWidget(self.current_row, self.current_column_idx)
        if self.current_editor: # Проверка, существует ли редактор перед удалением
            self.current_editor.deleteLater() # Удаляем виджет корректно
        self.current_editor = None
        self.current_row = None
        self.current_column_idx = None
        print("[DEBUG] Editor destroyed.")

    def update_graph(self):
        """Обновляет график на основе выбранных строк и параметра, с возможностью группировки."""
        self.selected_param_display = self.param_selector.currentText()
        group_param_display = self.group_selector.currentText()

        if not self.selected_param_display:
            return

        selected_param_internal = DISPLAY_TO_INTERNAL_MAP.get(self.selected_param_display, self.selected_param_display)
        group_param_internal = None
        if group_param_display != "Нет":
            group_param_internal = DISPLAY_TO_INTERNAL_MAP.get(group_param_display, group_param_display)

        self.ax.clear()

        selected_table_items = self.table_widget.selectedItems()
        
        source_data_for_graph = []
        if selected_table_items:    
            selected_hash_values_from_table = sorted(list(set(item.text() for item in selected_table_items if item.column() == 0)))
            
            # Важно: проходим по self.original_order_data (источник истины),
            # а не по данным, отображаемым в таблице, которые могут быть отсортированы.
            for row_data_internal in self.original_order_data:
                if row_data_internal.get(COLUMNS_INTERNAL[0]) in selected_hash_values_from_table:
                    source_data_for_graph.append(row_data_internal)
        
        # Если ничего не выбрано ИЛИ выбранные строки не содержат данных, отображаем сообщение
        if not source_data_for_graph:
            self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки и выберите параметр)',    
                                 horizontalalignment='center', verticalalignment='center',    
                                 transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
            self.figure.tight_layout()
            self.canvas.draw()
            x_param_name_short = self.selected_param_display.split(',')[0].strip()
            self.coords_label.setText(f"{x_param_name_short}: ? D: ?")
            return

        grouped_plot_data = {}    

        for row_data_internal in source_data_for_graph:
            try:
                d_val_str = row_data_internal.get("D", "").strip().replace(',', '.')
                d_val = float(d_val_str) if d_val_str.lower() not in ['xxx', ''] and d_val_str else np.nan # Использовать nan для пропущенных
                if np.isnan(d_val) or d_val == 0.0: # Игнорировать строки без D или с D=0
                    continue

                x_val_str = row_data_internal.get(selected_param_internal, "").strip().replace(',', '.')
                if not x_val_str:
                    continue    
                x_val = float(x_val_str)
                
                hash_val = row_data_internal.get("#", "")

                group_key = "Все данные"
                if group_param_internal:
                    group_key_str = row_data_internal.get(group_param_internal, "").strip().replace(',', '.')
                    try:
                        group_key = float(group_key_str)
                    except ValueError:
                        group_key = group_key_str

                if group_key not in grouped_plot_data:
                    grouped_plot_data[group_key] = []
                
                grouped_plot_data[group_key].append({'x': x_val, 'y': d_val, 'hash': hash_val})
            except ValueError:
                continue
            except KeyError:
                continue
        
        # Если после фильтрации данные для графика пусты (например, из-за "XXX" или пустых значений)
        if not any(grouped_plot_data.values()):
            self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Возможно, отсутствуют значения D или X)',    
                                 horizontalalignment='center', verticalalignment='center',    
                                 transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
            self.figure.tight_layout()
            self.canvas.draw()
            x_param_name_short = self.selected_param_display.split(',')[0].strip()
            self.coords_label.setText(f"{x_param_name_short}: ? D: ?")
            return


        colors_cmap = plt.colormaps.get_cmap('tab10')    
        if len(grouped_plot_data) > 10:
            colors = [mcolors.to_hex(c) for c in plt.colormaps.get_cmap('rainbow')(np.linspace(0, 1, len(grouped_plot_data)))]
        else:
            colors = [mcolors.to_hex(colors_cmap(i)) for i in range(len(grouped_plot_data))]
        
        color_idx = 0
        
        sorted_group_keys = sorted(grouped_plot_data.keys(), key=lambda k: (isinstance(k, str), k))

        # Собираем все X и Y значения из всех групп для определения общих пределов данных
        all_x_data = []
        all_y_data = []
        for group_key in sorted_group_keys:
            plot_data = grouped_plot_data[group_key]
            all_x_data.extend([item['x'] for item in plot_data])
            all_y_data.extend([item['y'] for item in plot_data])

        if all_x_data and all_y_data:
            # Определяем пределы данных
            min_x, max_x = np.min(all_x_data), np.max(all_x_data)
            min_y, max_y = np.min(all_y_data), np.max(all_y_data)

            # Добавляем небольшой отступ к пределам для лучшей визуализации
            x_padding = (max_x - min_x) * 0.05 if (max_x - min_x) > 0 else 1.0 
            y_padding = (max_y - min_y) * 0.05 if (max_y - min_y) > 0 else 1.0

            # Устанавливаем пределы осей, основываясь ТОЛЬКО на данных
            self.ax.set_xlim(min_x - x_padding, max_x + x_padding)
            self.ax.set_ylim(min_y - y_padding, max_y + y_padding)

        # Рисуем цветные области *после* установки пределов по данным
        for color_info in D_COLOR_RANGES:
            self.ax.axhspan(color_info["range"][0], color_info["range"][1],
                            facecolor=color_info["color"], alpha=0.9,
                            zorder=0) # zorder=0 гарантирует, что они будут позади точек данных

        # Теперь строим точки данных и линии как обычно
        for group_key in sorted_group_keys:
            plot_data = grouped_plot_data[group_key]
            plot_data.sort(key=lambda item: item['x'])

            x_values = [item['x'] for item in plot_data]
            y_values = [item['y'] for item in plot_data]
            hash_values = [item['hash'] for item in plot_data]

            if x_values and y_values:
                label = f"{group_param_display}: {group_key}" if group_param_internal else "Все данные"
                line, = self.ax.plot(x_values, y_values, 'o-', label=label, color=colors[color_idx % len(colors)])
                color_idx += 1

                for i, txt in enumerate(hash_values):
                    self.ax.annotate(txt, (x_values[i], y_values[i]), textcoords="offset points", xytext=(0,5),    
                                     ha='center', fontsize=8, color='black', weight='bold')
        
        if self.ax.lines:
            self.ax.set_xlabel(self.selected_param_display)
            self.ax.set_ylabel("D, nm")
            
            # Применяем форматирование для оси Y (D, nm) до целых чисел
            self.ax.yaxis.set_major_formatter(ticker.FormatStrFormatter('%d'))

            # Применяем форматирование для оси X до одного знака после запятой
            self.ax.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.1f'))
            
            # --- Модификация заголовка графика ---
            x_param_short = self.selected_param_display.split(',')[0].strip()
            group_param_short = ""
            if group_param_display != "Нет":
                group_param_short = group_param_display.split(',')[0].strip()
            
            title_parts = [f"D от {x_param_short}"]
            if group_param_short:
                title_parts.append(f"({group_param_short})")
            self.ax.set_title(" ".join(title_parts))
            # --- Конец модификации заголовка ---

            self.ax.grid(True)
            if len(grouped_plot_data) > 1:
                self.ax.legend(title=group_param_display if group_param_internal else "", loc='best', fontsize='small')
            
            # Деления смотрят вовнутрь
            self.ax.tick_params(direction='in', which='both', axis='both')
        else:
            self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки и выберите параметр)',    
                                 horizontalalignment='center', verticalalignment='center',    
                                 transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
            x_param_name_short = self.selected_param_display.split(',')[0].strip()
            self.coords_label.setText(f"{x_param_name_short}: ? D: ?")


        self.figure.tight_layout()
        self.canvas.draw()
        
        x_param_name_short = self.selected_param_display.split(',')[0].strip()
        self.coords_label.setText(f"{x_param_name_short}: ? D: ?")


    def on_mouse_motion(self, event):
        """
        Обновляет лейбл с координатами мыши при её движении над графиком.
        """
        x_param_name = self.selected_param_display.split(',')[0].strip()

        if event.inaxes:
            x = event.xdata
            y = event.ydata
            if x is not None and y is not None:
                self.coords_label.setText(f"{x_param_name}: {x:.1f} D: {y:.1f}")
            else:
                self.coords_label.setText(f"{x_param_name}: ? D: ?")
        else:
            self.coords_label.setText(f"{x_param_name}: ? D: ?")
        

    def on_figure_enter(self, event):
        """Изменяет курсор на крестик при входе в область графика."""
        self.canvas.setCursor(Qt.CrossCursor)

    def on_figure_leave(self, event):
        """Восстанавливает стандартный курсор при выходе из области графика."""
        self.canvas.unsetCursor()
        x_param_name_short = self.selected_param_display.split(',')[0].strip()
        self.coords_label.setText(f"{x_param_name_short}: ? D: ?")

    def calculate_average(self):
        """Расчитывает среднее значение и стандартное отклонение для введенных D."""
        d_values_str = self.d_values_entry.text().strip().replace(',', '.')
        if not d_values_str:
            self.result_label.setText("Среднее D: ? ± ? нм") # Добавлена единица измерения
            self.copy_button.setEnabled(False)
            self.average_d_display_value = None
            self.average_d_raw_value = None
            return

        values = []
        for val_str in d_values_str.split():
            try:
                values.append(float(val_str))
            except ValueError:
                pass

        if values:
            avg = np.mean(values)
            std_dev = np.std(values)
            self.result_label.setText(f"Среднее D: {avg:.2f} ± {std_dev:.2f} нм") # Добавлена единица измерения
            self.copy_button.setEnabled(True)
            self.average_d_display_value = f"{avg:.2f} ± {std_dev:.2f} нм"
            self.average_d_raw_value = avg # Сохраняем "сырое" среднее для копирования целого числа
        else:
            self.result_label.setText("Среднее D: ? ± ? нм") # Добавлена единица измерения
            self.copy_button.setEnabled(False)
            self.average_d_display_value = None
            self.average_d_raw_value = None

    def copy_average_d_to_clipboard(self):
        """Копирует только целое значение среднего D в буфер обмена."""
        if self.average_d_raw_value is not None:
            integer_avg = int(self.average_d_raw_value) # Преобразуем в целое число
            clipboard = QApplication.clipboard()
            clipboard.setText(str(integer_avg))
            QMessageBox.information(self, "Копирование", f"'{integer_avg}' скопировано в буфер обмена.")
        else:
            QMessageBox.warning(self, "Копирование", "Нет значений для копирования.")

    def open_average_calculator(self):
        """Открывает новое окно для расчета среднего D и погрешности."""
        avg_window = QtWidgets.QDialog(self)
        avg_window.setWindowTitle("Расчёт среднего диаметра") # Изменен заголовок окна
        # Удаление кнопки вопросительного знака
        avg_window.setWindowFlags(avg_window.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        avg_window.setFixedSize(350, 120) # Устанавливаем фиксированный размер
        
        main_layout = QVBoxLayout(avg_window)
        main_layout.setContentsMargins(10, 10, 10, 10)

        main_layout.addWidget(QLabel("Значения D (через пробел):"))
        
        self.d_values_entry = QLineEdit()
        self.d_values_entry.setObjectName("input_1") # Установка objectName для стилизации
        self.d_values_entry.textChanged.connect(self.calculate_average) # Расчет при вводе
        main_layout.addWidget(self.d_values_entry)

        self.average_d_display_value = None        
        self.average_d_raw_value = None # Инициализация для хранения необработанного значения

        result_frame = QWidget()
        result_layout = QHBoxLayout(result_frame)
        result_layout.setContentsMargins(0, 0, 0, 0) # Убрать лишние отступы внутри рамки
        
        self.copy_button = QPushButton("Копировать")
        self.copy_button.clicked.connect(self.copy_average_d_to_clipboard)
        self.copy_button.setEnabled(False)
        result_layout.addWidget(self.copy_button)

        self.result_label = QLabel("Среднее D: ? ± ? нм") # Добавлена единица измерения
        self.result_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.result_label.setStyleSheet("color: #2159ff;") # Новый цвет
        result_layout.addWidget(self.result_label)
        result_layout.addStretch(1) # Растянуть, чтобы лейбл был прижат к кнопке
        
        main_layout.addWidget(result_frame)
        
        self.calculate_average() # Начальный расчет при открытии окна

        # Центрирование всплывающего окна относительно родительского
        avg_window.move(self.x() + (self.width() // 2) - (avg_window.width() // 2),
                        self.y() + (self.height() // 2) - (avg_window.height() // 2))

        avg_window.exec_() # Открывает окно как модальное (блокирует родительское)

    def open_saturation_window(self):
        """Открывает новое окно для анализа кривой насыщения."""
        saturation_window = SaturationWindow(self) # Передаем self как родителя
        saturation_window.exec_() # Открываем модально


# --- НОВЫЙ КЛАСС: Окно кривой насыщения ---
class SaturationWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Анализ кривой насыщения")
        self.setMinimumSize(600, 600)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint) # Убрать кнопку "?"
        self.init_ui()

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)

        self.splitter = QSplitter(Qt.Horizontal)
        self.main_layout.addWidget(self.splitter)

        # Левая часть: Таблица
        self.table_frame = QFrame(self)
        self.table_frame.setFrameShape(QFrame.StyledPanel)
        self.table_frame.setFrameShadow(QFrame.Raised)
        self.table_layout = QVBoxLayout(self.table_frame)
        self.splitter.addWidget(self.table_frame)

        self.data_table = QTableWidget(self)
        self.data_table.setColumnCount(2)
        self.data_table.setFont(QFont("Arial", 10))
        self.data_table.setHorizontalHeaderLabels(["t, мин", "D, нм"])
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.data_table.verticalHeader().setVisible(False) # Скрыть вертикальные заголовки
        self.data_table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection) # Отключить выделение
        
        # Добавляем одну пустую строку при инициализации
        self.add_empty_row()
        
        # Подключаем сигнал для автоматического добавления строки
        self.data_table.cellChanged.connect(self.on_cell_changed)
        
        self.table_layout.addWidget(self.data_table)

        # Labels for saturation data
        self.saturation_time_label = QLabel("Выход на насыщение: ?")
        self.saturation_time_label.setFont(QFont("Arial", 10, QFont.Bold))
        self.saturation_diameter_label = QLabel("Ожидаемый диаметр: ?")
        self.saturation_diameter_label.setFont(QFont("Arial", 10, QFont.Bold))
        
        self.table_layout.addWidget(self.saturation_time_label)
        self.table_layout.addWidget(self.saturation_diameter_label)


        # Правая часть: График
        self.graph_frame = QFrame(self)
        self.graph_frame.setFrameShape(QFrame.StyledPanel)
        self.graph_frame.setFrameShadow(QFrame.Raised)
        self.graph_layout = QVBoxLayout(self.graph_frame)
        self.splitter.addWidget(self.graph_frame)

        self.figure, self.ax = plt.subplots(figsize=(5, 4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.graph_layout.addWidget(self.canvas)

        # Устанавливаем пропорции сплиттера по умолчанию
        self.splitter.setSizes([200, 500]) # 300px для таблицы, 500px для графика

        self.update_saturation_graph() # Первоначальное состояние графика

    def add_empty_row(self):
        """Добавляет пустую строку в конец таблицы."""
        row_count = self.data_table.rowCount()
        self.data_table.insertRow(row_count)
        for col in range(self.data_table.columnCount()):
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignCenter)
            self.data_table.setItem(row_count, col, item)

    def on_cell_changed(self, row, column):
        """Обрабатывает изменение ячейки для автоматического добавления строки и обновления графика."""
        # Отключаем сигнал, чтобы избежать рекурсии при программном изменении ячеек
        self.data_table.blockSignals(True) 
        
        # Проверяем, если изменена последняя строка и есть хотя бы одно значение
        last_row_idx = self.data_table.rowCount() - 1
        if row == last_row_idx:
            # Проверяем, есть ли что-то в текущей измененной строке
            row_is_not_empty = False
            for col in range(self.data_table.columnCount()):
                item = self.data_table.item(row, col)
                if item and item.text().strip():
                    row_is_not_empty = True
                    break
            
            if row_is_not_empty:
                self.add_empty_row()
        
        # Проверка введенных значений (только цифры и десятичная точка/запятая)
        current_text = self.data_table.item(row, column).text()
        clean_text = current_text.replace(',', '.').strip()
        
        if clean_text:
            try:
                float(clean_text)
                # Если успешно преобразовано, обновляем текст в ячейке, чтобы он был "чистым"
                if current_text != clean_text:
                    item = self.data_table.item(row, column)
                    item.setText(clean_text)
            except ValueError:
                # Если не число, очищаем ячейку и предупреждаем пользователя
                item = self.data_table.item(row, column)
                item.setText("")
                QMessageBox.warning(self, "Ошибка ввода", "Пожалуйста, вводите только числа (можно использовать десятичную точку или запятую).")
        
        # Включаем сигнал обратно
        self.data_table.blockSignals(False)
        
        self.update_saturation_graph()


    def update_saturation_graph(self):
        """Обновляет график насыщения на основе данных из таблицы."""
        self.ax.clear()

        t_values = []
        d_values = []

        # Считываем данные из таблицы
        for row in range(self.data_table.rowCount() -1): # Игнорируем последнюю пустую строку
            t_item = self.data_table.item(row, 0)
            d_item = self.data_table.item(row, 1)

            if t_item and d_item:
                t_str = t_item.text().strip().replace(',', '.')
                d_str = d_item.text().strip().replace(',', '.')
                
                try:
                    t_val_min = float(t_str)
                    d_val = float(d_str)
                    t_values.append(t_val_min * 60) # Переводим минуты в секунды
                    d_values.append(d_val)
                except ValueError:
                    continue # Пропускаем строки с нечисловыми данными

        # ИЗМЕНЕНИЕ: Требуется минимум 3 точки для curve_fit
        if not t_values or len(t_values) < 3: 
            self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Введите хотя бы 3 пары значений t и D)', # ИЗМЕНЕНИЕ сообщения
                                 horizontalalignment='center', verticalalignment='center',
                                 transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
            self.saturation_time_label.setText("Выход на насыщение: ?")
            self.saturation_diameter_label.setText("Ожидаемый диаметр: ?")
            self.figure.tight_layout()
            self.canvas.draw()
            return
        
        t = np.array(t_values)
        D = np.array(d_values)

        # Сортируем данные по t
        sort_indices = np.argsort(t)
        t_sorted = t[sort_indices]
        D_sorted = D[sort_indices]

        # Модель кривой насыщения: D(t) = A * (1 - exp(-k*t)) + C
        # A: максимальное изменение D от начального значения
        # k: скорость роста
        # C: начальный диаметр (D при t=0)
        def saturation_curve(t, A, k, C):
            return A * (1 - np.exp(-k * t)) + C

        # Попробуем сделать начальные догадки для A, k, C
        # A: разница между максимальным и минимальным D
        # C: минимальное D (или D[0] если t[0]=0)
        # k: можно начать с небольшого значения
        initial_guess = [D_sorted.max() - D_sorted.min(), 0.01, D_sorted.min()]
        
        try:
            popt, pcov = opt.curve_fit(saturation_curve, t_sorted, D_sorted, p0=initial_guess, maxfev=5000)
            A_fit, k_fit, C_fit = popt

            # Диаметр насыщения (при t -> infinity)
            D_saturation_predicted = A_fit + C_fit

            # Время выхода на насыщение (когда D достигнет 99% от D_saturation_predicted)
            # D_target = D_saturation_predicted * 0.99
            # Для кривой насыщения A*(1 - exp(-k*t)) + C, если A > 0, то D_saturation = A+C.
            # Если хотим 99% от D_saturation_predicted, то D_target = A_fit * (1 - np.exp(-k_fit * t)) + C_fit
            # (D_target - C_fit) / A_fit = 1 - np.exp(-k_fit * t)
            # np.exp(-k_fit * t) = 1 - (D_target - C_fit) / A_fit
            # -k_fit * t = ln(1 - (D_target - C_fit) / A_fit)
            # t = -1/k_fit * ln(1 - (D_target - C_fit) / A_fit)
            
            # Предположим, что "насыщение" - это достижение 99% от АМПЛИТУДЫ РОСТА (A_fit), добавленной к начальному значению (C_fit).
            # То есть D(t) = C_fit + 0.99 * A_fit
            # 0.99 * A_fit = A_fit * (1 - np.exp(-k_fit * t_sat))
            # 0.99 = 1 - np.exp(-k_fit * t_sat)
            # np.exp(-k_fit * t_sat) = 1 - 0.99 = 0.01
            # -k_fit * t_sat = np.log(0.01)
            # t_saturation_seconds = -np.log(0.01) / k_fit
            
            # Однако, если A_fit отрицателен (т.е. D убывает), этот подход не сработает.
            # Проверяем, что A_fit > 0 и k_fit > 0 для осмысленного насыщения
            if k_fit > 0 and A_fit > 0:
                t_saturation_seconds = -np.log(0.01) / k_fit # Время достижения 99% от А
                
                hours = int(t_saturation_seconds // 3600)
                minutes = int((t_saturation_seconds % 3600) // 60)
                seconds = int(t_saturation_seconds % 60)
                
                self.saturation_time_label.setText(f"Выход на насыщение: {hours:02d}:{minutes:02d}:{seconds:02d}")
                self.saturation_diameter_label.setText(f"Ожидаемый диаметр: {D_saturation_predicted:.2f} нм")
            else:
                # Если A_fit или k_fit не подходят для насыщения
                self.saturation_time_label.setText("Выход на насыщение: (не определено)")
                self.saturation_diameter_label.setText("Ожидаемый диаметр: (не определен)")


            # Построение интерполированной кривой
            t_interp = np.linspace(t_sorted.min(), t_saturation_seconds * 1.2, 500) # Прогнозируем немного дальше
            D_interp = saturation_curve(t_interp, A_fit, k_fit, C_fit)
            self.ax.plot(t_interp, D_interp, color='red', linestyle='--', label='Интерполяция')

            # Отмечаем точку насыщения
            if k_fit > 0 and A_fit > 0:
                self.ax.plot(t_saturation_seconds, saturation_curve(t_saturation_seconds, A_fit, k_fit, C_fit), 'o', color='green', markersize=8, label='Точка насыщения (99% A)')
                self.ax.vlines(t_saturation_seconds, self.ax.get_ylim()[0], saturation_curve(t_saturation_seconds, A_fit, k_fit, C_fit), color='gray', linestyle=':', alpha=0.7)
                self.ax.hlines(saturation_curve(t_saturation_seconds, A_fit, k_fit, C_fit), self.ax.get_xlim()[0], t_saturation_seconds, color='gray', linestyle=':', alpha=0.7)


        except RuntimeError:
            self.ax.text(0.5, 0.5, 'Недостаточно данных для аппроксимации кривой.',
                                 horizontalalignment='center', verticalalignment='center',
                                 transform=self.ax.transAxes, fontsize=10, color='red', wrap=True)
            self.saturation_time_label.setText("Выход на насыщение: ?")
            self.saturation_diameter_label.setText("Ожидаемый диаметр: ?")
        except ValueError as e:
            self.ax.text(0.5, 0.5, f'Ошибка аппроксимации: {e}',
                                 horizontalalignment='center', verticalalignment='center',
                                 transform=self.ax.transAxes, fontsize=10, color='red', wrap=True)
            self.saturation_time_label.setText("Выход на насыщение: ?")
            self.saturation_diameter_label.setText("Ожидаемый диаметр: ?")


        self.ax.plot(t_sorted, D_sorted, 'o-', label='Исходные данные')
        self.ax.set_xlabel("Время, с")
        self.ax.set_ylabel("D, нм")
        self.ax.set_title("Кривая насыщения D(t)")
        self.ax.grid(True)
        self.ax.legend()
        self.ax.tick_params(direction='in', which='both', axis='both') # Деления вовнутрь
        
        self.figure.tight_layout()
        self.canvas.draw()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # --- Добавленные строки для установки иконки ---
    icon_path = os.path.join(os.path.dirname(__file__), "icon.ico")  # Укажите путь к вашему файлу иконки
    # Проверяем, существует ли файл иконки
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        print(f"Внимание: Файл иконки '{icon_path}' не найден. Иконка не будет установлена.")
    # ----------------------------------------------------

    window = DataApp()
    window.show()
    sys.exit(app.exec_())