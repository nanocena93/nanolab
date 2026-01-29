import sys
import os
import numpy as np
import random
import string
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas, NavigationToolbar2QT as NavigationToolbar
import matplotlib.ticker as ticker
import scipy.optimize as opt
from scipy.interpolate import griddata


from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import (
	QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
	QPushButton, QButtonGroup, QTableWidget, QTableWidgetItem, QComboBox, QLabel,
	QFrame, QMessageBox, QMenu, QLineEdit,
	QSplitter, QHeaderView, QDialog, QTabWidget, QAbstractItemView, QStyledItemDelegate
)
from PyQt5.QtGui import QColor, QFont, QIcon, QPixmap, QImage, QPainter, QPen, QBrush
from PyQt5.QtCore import Qt

import qrcode
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

import matplotlib.colors as mcolors
from matplotlib.colors import ListedColormap, BoundaryNorm

# --- Константы и настройки файла ---
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data.txt')

COLUMNS_DISPLAY = ["#", "D, nm", "EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml", "Sum, ml"]
COLUMNS_INTERNAL = ["#", "D", "EtOH", "H2O", "NH4OH", "TEOS"]

COLUMNS_DISPLAY_PERCENT = ["#", "D, nm", "EtOH, %", "H2O, %", "NH4OH, %", "TEOS, %", "Sum, ml"]
COLUMNS_DISPLAY_MOL = ["#", "D, nm", "EtOH, m/L", "H2O, m/L", "NH3, m/L", "TEOS, m/L", "Sum, ml"]
COLUMNS_DISPLAY_MOLF = ["#", "D, nm", "EtOH, M%", "H2O, M%", "NH3, M%", "TEOS, M%", "Sum, ml"]

GRAPH_PARAMETERS = ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]
GROUPING_PARAMETERS = ["#, index","EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]

DISPLAY_TO_INTERNAL_MAP = {
	"#, index": "#",
	"D, nm": "D",
	"EtOH, ml": "EtOH",
	"H2O, ml": "H2O",
	"NH4OH, ml": "NH4OH",
	"TEOS, ml": "TEOS"
	
}

INTERNAL_TO_DISPLAY_MAP = {v: k for k, v in DISPLAY_TO_INTERNAL_MAP.items()}
INTERNAL_TO_DISPLAY_MAP["#"] = "#"

D_COLOR_RANGES = [
	{"range": (160, 190), "color": "#A45AE4", "label": "160-190 nm"},
	{"range": (190, 200), "color": "#4B8CEE", "label": "190-200 nm"},
	{"range": (200, 215), "color": "#55C7F0", "label": "200-215 nm"},
	{"range": (215, 238), "color": "#6FEB5F", "label": "215-238 nm"},
	{"range": (238, 249), "color": "#F2EC45", "label": "238-249 nm"},
	{"range": (249, 264), "color": "#F4BA3D", "label": "249-264 nm"},
	{"range": (264, 317), "color": "#F5683D", "label": "264-317 nm"}, 
]

D_COLOR_RANGES_GRAPH = [
	{"range": (160, 190), "color": "#C686FE", "label": "160-190 nm"},
	{"range": (190, 200), "color": "#8EBBFF", "label": "190-200 nm"},
	{"range": (200, 215), "color": "#92E2FF", "label": "200-215 nm"},
	{"range": (215, 238), "color": "#AEFFA3", "label": "215-238 nm"},
	{"range": (238, 249), "color": "#FFFC99", "label": "238-249 nm"},
	{"range": (249, 264), "color": "#FFDA89", "label": "249-264 nm"},
	{"range": (264, 317), "color": "#FFA88D", "label": "264-317 nm"}, 
]

D_COLOR_RANGES_DIAGRAMM = [
	{"range": (160, 190), "color": "#9423F8", "label": "160-190 nm"},
	{"range": (190, 200), "color": "#0066FF", "label": "190-200 nm"},
	{"range": (200, 215), "color": "#00BBFF", "label": "200-215 nm"},
	{"range": (215, 238), "color": "#6FFF5C", "label": "215-238 nm"},
	{"range": (238, 249), "color": "#FFF600", "label": "238-249 nm"},
	{"range": (249, 264), "color": "#FFAE00", "label": "249-264 nm"},
	{"range": (264, 317), "color": "#FF3C00", "label": "264-317 nm"}, 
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
		self.setGeometry(100, 100, 1250, 810) 

		self.original_order_data = [] 
		self.original_order_proh_flags = [] 
		
		self._initial_load_data = []
		self._initial_load_proh_flags = []

		self.calculated_data = [] 

		self.headers_nonvol = {'Conc':COLUMNS_DISPLAY_PERCENT, 'Mol':COLUMNS_DISPLAY_MOL, 'MolF':COLUMNS_DISPLAY_MOLF}
		self.headers_ml = COLUMNS_DISPLAY

		self._current_sort_column = 0 
		self._current_sort_order = Qt.DescendingOrder 

		self.current_editor = None
		self.current_row = None
		self.current_column_idx = None
		
		# Данные для диаграммы, чтобы они были доступны в обработчике мыши
		self.grid_z = None
		self.plot_extent = None
		self.grid_resolution = 600 # Разрешение сетки по умолчанию

		self.correlation_cmap = mcolors.LinearSegmentedColormap.from_list(
			"correlation_bw_red",
			[(1, 0, 0), (1, 1, 1), (0, 1, 0)], # Blue, White, Red (RGB 0-1)
			N=256
		)

		# Создаем кастомную цветовую схему один раз
		self.nanoparticles_cmap = self.create_nanoparticles_cmap()

		self.init_ui()
		self.load_initial_data()
		
		self.sort_table(self._current_sort_column, toggle_indicator=False)
		
		self.on_selection_change() # Вызываем для первоначальной отрисовки обоих графиков

	def init_ui(self):
		# * --- Основной виджет и макет ---
		self.central_widget = QWidget()
		self.setCentralWidget(self.central_widget)
		self.main_layout = QHBoxLayout(self.central_widget)

		# * --- Разделитель для двух основных секций ---
		self.splitter = QSplitter(Qt.Horizontal)
		self.main_layout.addWidget(self.splitter)

		# !  --- Левая секция: Таблица и кнопки ---------------------------------------------------------------------------------------------------------------------------<<<<<<<<<<
		self.left_frame = QFrame(self)
		self.left_frame.setFrameShape(QFrame.StyledPanel)
		self.left_frame.setFrameShadow(QFrame.Raised)
		
		self.left_frame_layout = QVBoxLayout(self.left_frame)
		self.splitter.addWidget(self.left_frame)
		self.left_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

		# ! --- верхний блок над таблицей
		self.parallel_container = QWidget(self.left_frame)
		self.parallel_container_layout = QHBoxLayout(self.parallel_container)
		self.parallel_container_layout.setAlignment(Qt.AlignLeft)
		self.parallel_container_layout.setContentsMargins(0, 0, 0, 0)
		self.parallel_container_layout.setSpacing(5)


		# ! Кнопки режимов --------------------------------------------------------------------------------------------------------------

		self.settings_frame = QWidget(self.parallel_container)
		self.settings_frame.setObjectName("settings_frame")
		self.settings_frame.setStyleSheet("#settings_frame { background-color: white; border: 1px solid gray; border-radius:5px; }")
		self.settings_frame.setFixedSize(50, 120)
		self.settings_layout = QVBoxLayout(self.settings_frame)
		self.settings_layout.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
		self.settings_layout.setContentsMargins(0, 0, 0, 0)
		self.parallel_container_layout.addWidget(self.settings_frame)

		# Создаем кнопки
		self.k_button = QPushButton("%")
		self.k_button.setCheckable(True)
		self.k_button.setFixedSize(30, 30)
		self.settings_layout.addWidget(self.k_button)

		self.m_button = QPushButton("M")
		self.m_button.setCheckable(True)
		self.m_button.setFixedSize(30, 30)
		self.settings_layout.addWidget(self.m_button)

		self.mf_button = QPushButton("M%")
		self.mf_button.setCheckable(True)
		self.mf_button.setFixedSize(30, 30)
		self.settings_layout.addWidget(self.mf_button)

		# Список кнопок для удобной итерации
		self.mode_buttons = [self.k_button, self.m_button, self.mf_button]

		# Подключаем каждую кнопку к одному обработчику событий
		for button in self.mode_buttons:
			button.clicked.connect(self.on_mode_changed)

		# ! corellation ----------------------------------------------------------------------------------------------------------------
		self.left_small_block = QFrame(self.parallel_container)
		self.left_small_block.setFixedWidth(100)  # ширина по желанию
		self.left_small_block.setFrameShape(QFrame.StyledPanel)
		self.left_small_block.setFrameShadow(QFrame.Sunken)
		self.left_small_block.setStyleSheet("background-color: white; border: 1px solid gray; border-radius:5px;")
		self.parallel_container_layout.addWidget(self.left_small_block)
		
		self.corr_labels = {}
		corr_params = ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]
		corr_layout = QVBoxLayout(self.left_small_block)
		corr_layout.setContentsMargins(2, 2, 2, 2)
		corr_layout.setSpacing(2)
		for param in corr_params:
			lbl = QLabel(f"{param.split(',')[0]}: ?")
			lbl.setFont(QFont("Arial", 10))
			lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
			lbl.setStyleSheet("border: none; background: transparent;")
			corr_layout.addWidget(lbl)
			self.corr_labels[param] = lbl

		self.left_small_block.setLayout(corr_layout)

		# ! parallel_frame -------------------------------------------------------------------------------------------------------------
		self.parallel_frame = QFrame(self.parallel_container)
		self.parallel_frame.setFrameShape(QFrame.StyledPanel)
		self.parallel_frame.setFrameShadow(QFrame.Sunken)
		self.parallel_frame.setStyleSheet("background-color: white; border: 1px solid gray;padding: 1px;margin: 0px; border-radius:5px;")
		self.parallel_frame.setFixedWidth(210)

		self.frame_inner_layout = QVBoxLayout(self.parallel_frame)

		self.frame_inner_layout.setContentsMargins(1, 1, 1, 1)
		self.frame_inner_layout.setSpacing(0) # Обычно 0, если у вас один элемент (график) внутри

		self.parallel_container_layout.addWidget(self.parallel_frame)

		self.parallel_figure, self.parallel_ax = plt.subplots(figsize=(5, 1), dpi=70)
		self.parallel_figure.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.17)
		self.parallel_canvas = FigureCanvas(self.parallel_figure)

		self.frame_inner_layout.addWidget(self.parallel_canvas)

		self.left_frame_layout.addWidget(self.parallel_container)

		# ! qr code --------------------------------------------------------------------------------------------------------------------
		self.qr_code_label = QLabel()
		self.qr_code_label.setStyleSheet("background-color: white; border: 1px solid gray; border-radius:5px;")
		self.qr_code_label.setFixedSize(120, 120)
		self.qr_code_label.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
		self.parallel_container_layout.addWidget(self.qr_code_label)

		# ! table widget ---------------------------------------------------------------------------------------------------------------
		self.table_widget = QTableWidget(self)
		self.table_widget.setColumnCount(len(COLUMNS_DISPLAY))
		self.table_widget.setHorizontalHeaderLabels(COLUMNS_DISPLAY)
		self.table_widget.setItemDelegate(CombinedDelegate(self.table_widget))

		self.table_widget.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
		self.table_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
		self.table_widget.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
		self.table_widget.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

		self.table_widget.setSortingEnabled(False) 
		self.table_widget.horizontalHeader().sectionClicked.connect(self.sort_table)
		self.table_widget.horizontalHeader().setSortIndicatorShown(True)

		self.table_widget.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows) 

		column_widths = {
			"#": 10, "D, nm": 50, "EtOH, ml": 60, "H2O, ml": 60, 
			"NH4OH, ml": 70, "TEOS, ml": 60, "Sum, ml": 30
		}
		for i, col_name in enumerate(COLUMNS_DISPLAY):
			self.table_widget.setColumnWidth(i, column_widths.get(col_name, 60))

		header = self.table_widget.horizontalHeader()
		header.setSectionsMovable(False)
		header.setSectionResizeMode(0, QHeaderView.Interactive)
		for i in range(1, len(COLUMNS_DISPLAY)):
			header.setSectionResizeMode(i, QHeaderView.Stretch)

		self.table_widget.verticalHeader().setDefaultSectionSize(16)
		self.table_widget.verticalHeader().setVisible(False)

		self.left_frame_layout.addWidget(self.table_widget)

		self.table_widget.cellDoubleClicked.connect(self.on_cell_double_clicked)
		# * Главный коннектор на изменение выделения
		self.table_widget.itemSelectionChanged.connect(self.on_selection_change)

		# ! Цветовая шкала ------------------------------------------------------------------------------------------------------------
		self.color_scale_frame = QFrame(self.left_frame)
		self.color_scale_frame.setFrameShape(QFrame.StyledPanel)
		self.color_scale_frame.setFrameShadow(QFrame.Sunken)
		self.color_scale_frame.setStyleSheet("background-color: white; border: 0.5px solid gray;border-radius:5px;")
		self.color_scale_layout = QHBoxLayout(self.color_scale_frame)
		self.color_scale_layout.setContentsMargins(5, 5, 5, 5)
		
		self.color_scale_title = QLabel("D, nm")
		self.color_scale_title.setFont(QFont("Brass Mono", 9, QFont.Bold))
		self.color_scale_title.setFixedHeight(20)
		self.color_scale_title.setFixedWidth(60)
		self.color_scale_title.setStyleSheet("border: 1px solid #838383; background: #000000; color: #ffffff;border-radius:5px; font-size:12px; font-weight:bold; padding: 0px 5px 0px 5px;")
		self.color_scale_layout.addWidget(self.color_scale_title)

		self.color_canvas_widget = QWidget(self.color_scale_frame)
		self.color_canvas_widget.setMinimumHeight(20)
		self.color_canvas_widget.setMaximumHeight(20)
		self.color_canvas_widget.setStyleSheet("background-color: white; border: 0.5px solid gray;")
		self.color_canvas_widget.paintEvent = self.draw_color_scale_pyqt
		self.color_scale_layout.addWidget(self.color_canvas_widget)
		
		self.left_frame_layout.addWidget(self.color_scale_frame)

		# ! Нижние кнопки --------------------------------------------------------------------------------------------------------------
		self.button_frame = QWidget(self.left_frame)
		self.button_layout = QHBoxLayout(self.button_frame)
		self.left_frame_layout.addWidget(self.button_frame)

		self.add_button = QPushButton("Добавить запись")
		self.add_button.setObjectName("btn_add")
		self.add_button.clicked.connect(self.add_record)
		self.button_layout.addWidget(self.add_button)

		self.delete_button = QPushButton("Удалить запись")
		self.delete_button.setObjectName("btn_delete")
		self.delete_button.clicked.connect(self.delete_selected_records)
		self.button_layout.addWidget(self.delete_button)
		
		self.calculate_avg_button = QPushButton("Расчет среднего D")
		self.calculate_avg_button.setObjectName("btn_1")
		self.calculate_avg_button.clicked.connect(self.open_average_calculator)
		self.button_layout.addWidget(self.calculate_avg_button)

		#self.button_layout.addStretch(1)

		self.ft_button = QPushButton("f(t)")
		self.ft_button.setObjectName("btn_ft")
		self.ft_button.clicked.connect(self.open_saturation_window)
		self.button_layout.addWidget(self.ft_button)


		# ! --- Правая секция: Вкладки ---------------------------------------------------------------------------------------------------------------------------<<<<<<<<<<
		self.right_frame = QFrame(self)
		self.right_frame.setFrameShape(QFrame.StyledPanel)
		self.right_frame.setFrameShadow(QFrame.Raised)
		self.right_frame_layout = QVBoxLayout(self.right_frame)
		self.right_frame_layout.setContentsMargins(5, 5, 5, 5) 
		self.right_frame_layout.setSpacing(1)
		self.splitter.addWidget(self.right_frame)
		self.right_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

		self.tab_widget = QTabWidget()
		self.right_frame_layout.addWidget(self.tab_widget)

		# --- ВКЛАДКА 1: График ---
		self.setup_graph_tab()
		
		# --- ВКЛАДКА 2: Диаграмма ---
		self.setup_diagram_tab()

		# --- ВКЛАДКА 3: Соотношение ---
		self.setup_ratio_tab()
		
		# --- Финальные настройки ---
		self.splitter.setSizes([500, 2000])
		self.apply_table_style()
		self.apply_global_styles()

	def setup_graph_tab(self):
		self.graph_tab = QWidget()
		self.graph_tab.setObjectName("graph_tab")
		self.graph_tab.setStyleSheet("#graph_tab { border: 1px solid #C2C7CB; border-top: none; border-radius:5px; }")
		self.graph_tab_layout = QVBoxLayout(self.graph_tab)
		self.graph_tab_layout.setContentsMargins(1, 5, 1, 1)
		self.graph_tab_layout.setSpacing(2)
		
		self.graph_control_frame = QWidget(self.graph_tab)
		self.graph_control_layout = QHBoxLayout(self.graph_control_frame)
		self.graph_control_layout.setContentsMargins(5,5,5,5)
		self.graph_tab_layout.addWidget(self.graph_control_frame)

		self.graph_control_layout.addSpacing(10)

		x_label = QLabel("X")
		x_label.setFixedHeight(20)
		x_label.setFixedWidth(30)
		x_label.setStyleSheet("border: 1px solid #8C2700; background: #ff4800; color: #000000;border-radius:5px; font-size:14px; font-weight:bold; padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.graph_control_layout.addWidget(x_label)
		self.param_selector = QComboBox()
		self.param_selector.addItems(GRAPH_PARAMETERS)
		self.param_selector.setCurrentText(GRAPH_PARAMETERS[3])
		self.param_selector.currentIndexChanged.connect(self.update_graph)
		self.graph_control_layout.addWidget(self.param_selector)

		self.graph_control_layout.addSpacing(10)

		self.graph_control_layout.addWidget(QLabel("Группировать по:"))
		self.group_selector = QComboBox()
		self.group_selector.addItems(["Нет"] + GROUPING_PARAMETERS)
		self.group_selector.setCurrentText("#, index")
		self.group_selector.currentIndexChanged.connect(self.update_graph)
		self.graph_control_layout.addWidget(self.group_selector)
		
		self.graph_control_layout.addStretch(1)

		self.coords_frame = QFrame(self.graph_control_frame)
		self.coords_frame.setFrameShape(QFrame.Box)
		self.coords_frame.setFrameShadow(QFrame.Sunken)
		self.coords_frame.setStyleSheet("background-color: black; color: #23E811; border-radius:3px;")
		self.coords_frame_layout = QVBoxLayout(self.coords_frame)
		self.coords_frame_layout.setContentsMargins(5, 2, 5, 2)
		self.coords_frame.setFixedSize(150, 30)
		
		self.coords_label = QLabel("")
		self.coords_label.setFont(QFont("TkFixedFont", 10, QFont.Bold))
		self.coords_label.setAlignment(Qt.AlignCenter)
		self.coords_frame_layout.addWidget(self.coords_label)
		self.graph_control_layout.addWidget(self.coords_frame)

		self.figure, self.ax = plt.subplots(figsize=(5, 5), dpi=100)
		self.figure.subplots_adjust(left=0.1, right=0.92, top=0.92, bottom=0.08) 
		self.canvas = FigureCanvas(self.figure)
		self.canvas.setStyleSheet("background-color: black; padding:15px;")
		self.graph_tab_layout.addWidget(self.canvas, 1)




		# Флаги и переменные для перемещения (панорамирования)
		self._pan_ratio_active = False
		self._pan_ratio_start_x_pixel = None # Будем хранить начальные пиксельные координаты
		self._pan_ratio_start_y_pixel = None
		self._pan_ratio_x_lim_on_press = None
		self._pan_ratio_y_lim_on_press = None
		
		self.canvas.mpl_connect("motion_notify_event", self.on_graph_mouse_motion)
		self.canvas.mpl_connect("figure_enter_event", self.on_graph_enter)
		self.canvas.mpl_connect("figure_leave_event", self.on_graph_leave)

		self.canvas.mpl_connect('button_press_event', self.on_graph_press)
		self.canvas.mpl_connect('button_release_event', self.on_graph_release)
		self.canvas.mpl_connect('scroll_event', self.on_graph_scroll)
		
		self.tab_widget.addTab(self.graph_tab, "  График  ")
		self.tab_widget.setStyleSheet("""
			QTabBar::tab {
				/* Увеличьте это значение, чтобы добавить больше отступов вокруг текста */
				padding: 5px 5px; /* Например: 10px по вертикали, 15px по горизонтали */
				min-width: 100px; /* Установите минимальную ширину вкладки, чтобы текст не обрезался */
				font-size: 8pt; /* Можно также указать размер шрифта здесь */
				font-weight: bold; /* И сделать его жирным, если нужно */
			}

		""")

	def setup_diagram_tab(self):
		self.diagram_tab = QWidget()
		self.diagram_tab.setObjectName("diagram_tab")
		self.diagram_tab.setStyleSheet("#diagram_tab { border: 0.5px solid #C2C7CB; border-top: none; }")
		self.diagram_tab_layout = QVBoxLayout(self.diagram_tab)
		self.diagram_tab_layout.setContentsMargins(1, 5, 1, 1)
		self.diagram_tab_layout.setSpacing(2)

		# --- Панель управления для диаграммы ---
		self.diagram_control_frame = QWidget(self.diagram_tab)
		self.diagram_control_layout = QHBoxLayout(self.diagram_control_frame)
		self.diagram_control_layout.setContentsMargins(5, 5, 5, 5)
		self.diagram_tab_layout.addWidget(self.diagram_control_frame)

		self.diagram_control_layout.addSpacing(10)

		# Селекторы параметров
		x_label = QLabel("X")
		x_label.setFixedHeight(20)
		x_label.setFixedWidth(30)
		x_label.setStyleSheet("border: 1px solid #8C2700; background: #ff4800; color: #000000;border-radius:5px; font-size:14px; font-weight:bold; padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.diagram_control_layout.addWidget(x_label)
		self.diagram_param_x_selector = QComboBox()
		self.diagram_param_x_selector.addItems(GRAPH_PARAMETERS)
		self.diagram_param_x_selector.setCurrentText("TEOS, ml") # Default X
		self.diagram_param_x_selector.currentIndexChanged.connect(self.update_diagram)
		self.diagram_control_layout.addWidget(self.diagram_param_x_selector)

		self.diagram_control_layout.addSpacing(10)

		y_label = QLabel("Y")
		y_label.setFixedHeight(20)
		y_label.setFixedWidth(30)
		y_label.setStyleSheet("border: 1px solid #004789; background: #0084ff; color: #000000;border-radius:5px; font-size:14px; font-weight:bold; padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.diagram_control_layout.addWidget(y_label)
		self.diagram_param_y_selector = QComboBox()
		self.diagram_param_y_selector.addItems(GRAPH_PARAMETERS)
		self.diagram_param_y_selector.setCurrentText("NH4OH, ml") # Default Y
		self.diagram_param_y_selector.currentIndexChanged.connect(self.update_diagram)
		self.diagram_control_layout.addWidget(self.diagram_param_y_selector)
		
		self.diagram_control_layout.addSpacing(10)

		# Селекторы вида
		c_label = QLabel("C")
		c_label.setFixedHeight(20)
		c_label.setFixedWidth(30)
		c_label.setStyleSheet("border: 1px solid #004753; background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #833AB4, stop: 0.5 #FD1D1D, stop: 1 #FCB045); color: #FFFFFF; border-radius:5px; font-size:14px; font-weight:bold; padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.diagram_control_layout.addWidget(c_label)
		self.colormap_selector = QComboBox()
		self.colormap_selector.addItems(["nanoparticles", "jet", "rainbow", "inferno"])
		self.colormap_selector.currentIndexChanged.connect(self.update_diagram)
		self.diagram_control_layout.addWidget(self.colormap_selector)

		self.diagram_control_layout.addSpacing(10)
		
		i_label = QLabel("I")
		i_label.setFixedHeight(20)
		i_label.setFixedWidth(30)
		i_label.setStyleSheet("border: 1px solid #B90000; background: #000000; color: #ffffff;border-radius:5px; font-size:14px; font-weight:bold;padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.diagram_control_layout.addWidget(i_label)
		self.interpolation_selector = QComboBox()
		self.interpolation_selector.addItems(["cubic", "linear", "nearest"])
		self.interpolation_selector.currentIndexChanged.connect(self.update_diagram)
		self.diagram_control_layout.addWidget(self.interpolation_selector)

		self.diagram_control_layout.addStretch(1)

		# Панель координат для диаграммы
		self.diagram_coords_frame = QFrame()
		self.diagram_coords_frame.setFrameShape(QFrame.Box)
		self.diagram_coords_frame.setFrameShadow(QFrame.Sunken)
		self.diagram_coords_frame.setStyleSheet("background-color: black; color: #23E811; border-radius:3px;")
		self.diagram_coords_layout = QVBoxLayout(self.diagram_coords_frame)
		self.diagram_coords_layout.setContentsMargins(5, 2, 5, 2)
		self.diagram_coords_frame.setFixedSize(220, 30)
		
		self.diagram_coords_label = QLabel("")
		self.diagram_coords_label.setFont(QFont("TkFixedFont", 10, QFont.Bold))
		self.diagram_coords_label.setAlignment(Qt.AlignCenter)
		self.diagram_coords_layout.addWidget(self.diagram_coords_label)
		self.diagram_control_layout.addWidget(self.diagram_coords_frame)


		# Canvas для диаграммы
		self.diagram_figure, self.diagram_ax = plt.subplots(figsize=(5, 5), dpi=100)
		self.diagram_figure.subplots_adjust(left=0.1, right=0.92, top=0.92, bottom=0.08) 
		self.diagram_canvas = FigureCanvas(self.diagram_figure)

		self.diagram_tab_layout.addWidget(self.diagram_canvas, 1)

		self._pan_diagram_active = False
		self._pan_diagram_start_x_pixel = None # Будем хранить начальные пиксельные координаты
		self._pan_diagram_start_y_pixel = None
		self._pan_diagram_x_lim_on_press = None
		self._pan_diagram_y_lim_on_press = None

		self.diagram_canvas.mpl_connect("motion_notify_event", self.on_diagram_mouse_motion)
		self.diagram_canvas.mpl_connect("figure_enter_event", self.on_diagram_enter)
		self.diagram_canvas.mpl_connect("figure_leave_event", self.on_diagram_leave)

		self.diagram_canvas.mpl_connect('button_press_event', self.on_diagram_press)
		self.diagram_canvas.mpl_connect('button_release_event', self.on_diagram_release)
		self.diagram_canvas.mpl_connect('scroll_event', self.on_diagram_scroll)

		self.tab_widget.addTab(self.diagram_tab, "  Диаграмма  ")

	def setup_ratio_tab(self):
		self.ratio_tab = QWidget()
		self.ratio_tab.setObjectName("ratio_tab")
		self.ratio_tab.setStyleSheet("#ratio_tab { border: 0.5px solid #C2C7CB; border-top: none; }")
		self.ratio_tab_layout = QVBoxLayout(self.ratio_tab)
		self.ratio_tab_layout.setContentsMargins(1, 5, 1, 1)
		self.ratio_tab_layout.setSpacing(2)

		# --- Панель управления для диаграммы ---
		self.ratio_control_frame = QWidget(self.ratio_tab)
		self.ratio_control_layout = QHBoxLayout(self.ratio_control_frame)
		self.ratio_control_layout.setContentsMargins(5, 5, 5, 5)
		self.ratio_tab_layout.addWidget(self.ratio_control_frame)

		# Селекторы параметров
		# Селекторы параметров

		self.ratio_control_layout.addSpacing(10)

		a_label = QLabel("A")
		a_label.setFixedHeight(20)
		a_label.setFixedWidth(30)
		a_label.setStyleSheet("border: 1px solid #295800; background: #4CA200; color: #BBFF00;border-radius:5px; font-size:14px; font-weight:bold; padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.ratio_control_layout.addWidget(a_label)
		self.ratio_param_a_selector = QComboBox()
		self.ratio_param_a_selector.addItems(GRAPH_PARAMETERS)
		self.ratio_param_a_selector.setCurrentText("TEOS, ml") # Default X
		self.ratio_param_a_selector.currentIndexChanged.connect(self.update_ratio)
		self.ratio_control_layout.addWidget(self.ratio_param_a_selector)

		self.ratio_control_layout.addSpacing(10)

		b_label = QLabel("B")
		b_label.setFixedHeight(20)
		b_label.setFixedWidth(30)
		b_label.setStyleSheet("border: 1px solid #622D77; background: #B652DE; color: #FFCEFE;border-radius:5px; font-size:14px; font-weight:bold; padding: 0px 2px 1px 6px; font-family: 'Brass Mono ';")
		self.ratio_control_layout.addWidget(b_label)
		self.ratio_param_b_selector = QComboBox()
		self.ratio_param_b_selector.addItems(GRAPH_PARAMETERS)
		self.ratio_param_b_selector.setCurrentText("NH4OH, ml") # Default Y
		self.ratio_param_b_selector.currentIndexChanged.connect(self.update_ratio)
		self.ratio_control_layout.addWidget(self.ratio_param_b_selector)

		self.ratio_control_layout.addSpacing(10)

		self.ratio_control_layout.addWidget(QLabel("Группировать по:"))
		self.ratio_group_selector = QComboBox()
		self.ratio_group_selector.addItems(["Нет"] + GROUPING_PARAMETERS)
		self.ratio_group_selector.setCurrentText("#, index")
		self.ratio_group_selector.currentIndexChanged.connect(self.update_ratio)
		self.ratio_control_layout.addWidget(self.ratio_group_selector)

		self.ratio_control_layout.addStretch(1)

		# Панель координат для диаграммы
		self.ratio_coords_frame = QFrame()
		self.ratio_coords_frame.setFrameShape(QFrame.Box)
		self.ratio_coords_frame.setFrameShadow(QFrame.Sunken)
		self.ratio_coords_frame.setStyleSheet("background-color: black; color: #23E811; border-radius:3px;")
		self.ratio_coords_layout = QVBoxLayout(self.ratio_coords_frame)
		self.ratio_coords_layout.setContentsMargins(5, 2, 5, 2)
		self.ratio_coords_frame.setFixedSize(220, 30)
		
		self.ratio_coords_label = QLabel("")
		self.ratio_coords_label.setFont(QFont("TkFixedFont", 10, QFont.Bold))
		self.ratio_coords_label.setAlignment(Qt.AlignCenter)
		self.ratio_coords_layout.addWidget(self.ratio_coords_label)
		self.ratio_control_layout.addWidget(self.ratio_coords_frame)


		# Canvas для диаграммы
		self.ratio_figure, self.ratio_ax = plt.subplots(figsize=(5, 5), dpi=100)
		self.ratio_figure.subplots_adjust(left=0.1, right=0.92, top=0.92, bottom=0.08) 
		self.ratio_canvas = FigureCanvas(self.ratio_figure)

		self.ratio_tab_layout.addWidget(self.ratio_canvas, 1)

		# Флаги и переменные для перемещения (панорамирования)
		self._pan_graph_active = False
		self._pan_graph_start_x_pixel = None # Будем хранить начальные пиксельные координаты
		self._pan_graph_start_y_pixel = None
		self._pan_graph_x_lim_on_press = None
		self._pan_graph_y_lim_on_press = None
		
		self.ratio_canvas.mpl_connect("motion_notify_event", self.on_ratio_mouse_motion)
		self.ratio_canvas.mpl_connect("figure_enter_event", self.on_ratio_enter)
		self.ratio_canvas.mpl_connect("figure_leave_event", self.on_ratio_leave)

		self.ratio_canvas.mpl_connect('button_press_event', self.on_ratio_press)
		self.ratio_canvas.mpl_connect('button_release_event', self.on_ratio_release)
		self.ratio_canvas.mpl_connect('scroll_event', self.on_ratio_scroll)

		self.tab_widget.addTab(self.ratio_tab, "  Соотношение  ")

		self.tab_widget.currentChanged.connect(self.on_selection_change)

	def update_correlation_labels(self):
		"""Вычисляет и обновляет значения корреляций D с остальными параметрами."""
		d_vals = []
		param_vals = {p: [] for p in ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]}

		if self.mode == 'Vol':
			data = self.original_order_data
		else:
			data = self.calculated_data

		for row in data:
			try:
				d = float(str(row.get("D", "")).replace(',', '.'))
				d_vals.append(d)
				for p in param_vals:
					v = float(str(row.get(DISPLAY_TO_INTERNAL_MAP[p], "")).replace(',', '.'))
					param_vals[p].append(v)
			except Exception:
				continue

		for p in param_vals:
			if len(d_vals) > 1 and len(param_vals[p]) == len(d_vals):
				corr = np.corrcoef(d_vals, param_vals[p])[0, 1]
				self.corr_labels[p].setText(f"{p.split(',')[0]}: {corr:.2f}")

				# Нормализуем коэффициент корреляции от -1 до 1 в диапазон 0 до 1 для colormap
				normalized_corr = (corr + 1) / 2
				
				# Получаем цвет из colormap
				rgba_color = self.correlation_cmap(normalized_corr)
				
				# Преобразуем RGB (0-1) в QColor (0-255)
				q_color = QColor(int(rgba_color[0] * 255),
								int(rgba_color[1] * 255),
								int(rgba_color[2] * 255))
				
				# Устанавливаем цвет фона и цвет текста для QLabel
				self.corr_labels[p].setStyleSheet(f"background-color: {q_color.name()}; border: 1px solid gray; border-radius:3px; color: black; font-family: 'Brass Mono '; padding: 0px;")
				
			else:
				self.corr_labels[p].setText(f"{p.split(',')[0]}: ?")
				# Сброс цвета фона, если данных недостаточно, и установка цвета текста
				self.corr_labels[p].setStyleSheet("border: none; background: transparent; color: black;")

	def on_selection_change(self):
		if self.tab_widget.currentIndex() == 0:
			self.update_graph()
		elif self.tab_widget.currentIndex() == 1:
			self.update_diagram()
		elif self.tab_widget.currentIndex() == 2:
			self.update_ratio()

		self.update_correlation_labels()
		self.plot_parallel_coordinates()
		self.generate_qr_code()

	def apply_table_style(self):
		self.table_widget.setStyleSheet("""
			QTableWidget {
				alternate-background-color: #F8F8F8;
				background-color: white;
				selection-background-color: #3399FF;
				selection-color: white;
				font-family: Arial;
				font-size: 10pt;
			}
			QTableWidget::item:selected { font-weight: bold; }
			QTableWidget::horizontalHeader {
				background-color: #E0E0E0;
				font-weight: bold;
				font-size: 10pt;
				border: 1px solid #C0C0C0;
				padding: 5px;
			}
			QTableWidget::horizontalHeader::section {
				background-color: #E0E0E0;
				border-right: 1px solid #C0C0C0;
			}
			QTableWidget::horizontalHeader::section:hover { background-color: #C8C8C8; }
			QTableWidget::horizontalHeader::section:pressed { background-color: #A0A0A0; }
		""")

	def apply_global_styles(self):
		"""Применяет общие стили для кнопок и полей ввода."""
		self.setStyleSheet("""
			QPushButton#btn_1 {
				background-color: #2159ff; color: white; border: none;
				border-radius: 5px; padding: 7px 14px; font-size: 14px;
			}
			QPushButton#btn_1:hover { background-color: #1a4cd9; }
			QPushButton#btn_1:pressed { background-color: #153eaf; padding: 8px 13px 6px 15px; }
			
			QPushButton#btn_add {
				background-color: #28a745; color: white; border: none;
				border-radius: 5px; padding: 7px 14px; font-size: 14px;
			}
			QPushButton#btn_add:hover { background-color: #218838; }
			QPushButton#btn_add:pressed { background-color: #1e7e34; padding: 8px 13px 6px 15px; }

			QPushButton#btn_delete {
				background-color: #dc3545; color: white; border: none;
				border-radius: 5px; padding: 7px 14px; font-size: 14px;
			}
			QPushButton#btn_delete:hover { background-color: #c82333; }
			QPushButton#btn_delete:pressed { background-color: #bd2130; padding: 8px 13px 6px 15px; }
			
			QPushButton#btn_ft {
				background-color: #ff8c00; color: white; border: none;
				border-radius: 5px; padding: 7px 14px; font-size: 14px;
			}
			QPushButton#btn_ft:hover { background-color: #e67e00; }
			QPushButton#btn_ft:pressed { background-color: #cc7100; padding: 8px 13px 6px 15px; }

			QLineEdit#input_1 {
				border: 1px solid #cccccc; border-radius: 4px; padding: 6px 8px;
				background-color: white; font-size: 13px;
			}
			QLineEdit#input_1:focus { border: 1px solid #28a745; outline: none; }

			QTabWidget::pane { border-top: 2px solid #C2C7CB; margin-top: -1px; }
			QTabBar::tab {
				background: #E0E0E0; border: 1px solid #C0C0C0; border-bottom: none;
				border-top-left-radius: 4px; border-top-right-radius: 4px;
				min-width: 8ex; padding: 5px 10px; font-size: 13px;
			}
			QTabBar::tab:hover { background: #F0F0F0; }
			QTabBar::tab:selected { background: white; border-color: #C2C7CB; }
		""")

	def draw_color_scale_pyqt(self, event=None):
		"""Отрисовывает цветовую шкалу на QWidget."""
		painter = QtGui.QPainter(self.color_canvas_widget)
		canvas_width = self.color_canvas_widget.width()
		canvas_height = self.color_canvas_widget.height()
		segment_width = canvas_width / len(D_COLOR_RANGES)

		painter.setPen(QColor("lightgray"))
		painter.drawRect(0, 0, canvas_width - 1, canvas_height - 1)

		for i, color_info in enumerate(D_COLOR_RANGES):
			x_start = i * segment_width
			x_end = (i + 1) * segment_width +1

			painter.fillRect(int(x_start), 0, int(x_end - x_start), canvas_height, QColor(color_info["color"]))
			
			text_rect = QtCore.QRectF(x_start, 0, segment_width, canvas_height)
			font = QFont("Brass Mono", 10, QFont.Bold)
			painter.setFont(font)
			painter.setPen(QColor("black"))
			painter.drawText(text_rect, Qt.AlignCenter, color_info["label"].split(' ')[0].strip())

			# if i < len(D_COLOR_RANGES) - 1:
			#	 painter.setPen(QColor("gray"))
			#	 painter.drawLine(int(x_end), 0, int(x_end), canvas_height)
		painter.end()

	def create_nanoparticles_cmap(self):
		"""Создает и возвращает кастомную цветовую схему на основе D_COLOR_RANGES."""
		# Используем ListedColormap для создания дискретной цветовой схемы
		# Это идеально подходит для использования с BoundaryNorm
		colors = [item["color"] for item in D_COLOR_RANGES_DIAGRAMM]
		return mcolors.ListedColormap(colors, name="nanoparticles")

	def load_initial_data(self):
		"""Загружает данные из файла при запуске приложения."""
		self.original_order_data, self.original_order_proh_flags = load_data()
		self._initial_load_data = self.original_order_data[:]
		self._initial_load_proh_flags = self.original_order_proh_flags[:]

	def calculate_data(self, data_to_process, mode):
		"""
		Рассчитывает сумму объемов, концентрации, молярные концентрации
		и мольные доли с корректной обработкой раствора NH4OH.
		"""
		if mode == 'Vol':
			return []

		MOLAR_MASSES = {
			'EtOH': 46.07,
			'H2O': 18.015,
			'NH3': 17.03,
			'TEOS': 208.33
		}
		DENSITIES = {
			'EtOH': 0.789,
			'H2O': 1.0,
			'TEOS': 0.94
		}
		
		NH4OH_DENSITY = 0.9
		NH4OH_CONC_NH3 = 0.28

		calculated_data = []
		
		# Список компонентов, для которых мы будем проверять значения
		components_to_check = ['EtOH', 'H2O', 'NH4OH', 'TEOS']

		for item in data_to_process:
			new_item = {
				'#': item.get('#'),
				'D': item.get('D')
			}
			
			# Шаг 1: Проверяем, содержит ли текущий элемент значение 'XXX'
			has_invalid_value = False
			for component in components_to_check:
				if item.get(component) == 'XXX':
					has_invalid_value = True
					break  # Выходим из внутреннего цикла, если нашли 'XXX'

			if has_invalid_value:
				# Шаг 2: Если найдено 'XXX', заполняем все поля 'XXX'
				for component in components_to_check:
					new_item[component] = 'XXX'
				calculated_data.append(new_item)
				continue  # Переходим к следующему элементу в data_to_process, пропуская расчеты
				
			try:
				# Шаг 3: Если 'XXX' не найдено, выполняем обычные расчеты
				volumes = {
					'EtOH': float(item.get('EtOH', '0').replace(',', '.')),
					'H2O': float(item.get('H2O', '0').replace(',', '.')),
					'NH4OH': float(item.get('NH4OH', '0').replace(',', '.')),
					'TEOS': float(item.get('TEOS', '0').replace(',', '.'))
				}
				
				# ... остальная часть твоего кода с расчетами ...
				total_sum_volume = sum(volumes.values())
				
				if total_sum_volume > 0:
					moles_dict = {}
					
					mass_etoh = volumes['EtOH'] * DENSITIES['EtOH']
					moles_dict['EtOH'] = mass_etoh / MOLAR_MASSES['EtOH']
					
					mass_teos = volumes['TEOS'] * DENSITIES['TEOS']
					moles_dict['TEOS'] = mass_teos / MOLAR_MASSES['TEOS']

					mass_nh4oh_solution = volumes['NH4OH'] * NH4OH_DENSITY
					mass_nh3 = mass_nh4oh_solution * NH4OH_CONC_NH3
					moles_dict['NH4OH'] = mass_nh3 / MOLAR_MASSES['NH3']
					
					mass_h2o_from_nh4oh = mass_nh4oh_solution * (1 - NH4OH_CONC_NH3)
					mass_h2o_initial = volumes['H2O'] * DENSITIES['H2O']
					total_mass_h2o = mass_h2o_from_nh4oh + mass_h2o_initial
					moles_dict['H2O'] = total_mass_h2o / MOLAR_MASSES['H2O']

					total_moles = sum(moles_dict.values())
					
					final_components = ['EtOH', 'H2O', 'NH4OH', 'TEOS']
					if total_moles > 0:
						for key in final_components:
							if mode == 'Conc':
								vol_for_conc = volumes.get(key, 0)
								if key == 'NH4OH':
									vol_for_conc = volumes.get('NH4OH', 0)
								new_item[key] = str(round(vol_for_conc / total_sum_volume, 4))
							elif mode == 'Mol':
								molarity = moles_dict[key] / (total_sum_volume / 1000)
								new_item[key] = str(round(molarity, 4))
							elif mode == 'MolF':
								mole_fraction = moles_dict[key] / total_moles
								new_item[key] = str(round(mole_fraction, 4))
					else:
						for key in final_components: new_item[key] = '0.0'
				else:
					for key in MOLAR_MASSES.keys(): new_item[key] = '0.0'

				calculated_data.append(new_item)
				
			except (KeyError, ValueError) as e:
				# Этот блок будет обрабатывать только другие ошибки,
				# так как 'XXX' мы уже обработали выше.
				print(f"Ошибка при обработке данных: {e} в элементе: {item}")
				calculated_data.append({'#': item.get('#'), 'Error': str(e)})

		return calculated_data

	def populate_table(self, data_to_display, proh_flags_to_display):
		"""Заполняет QTableWidget данными из переданных списков и применяет форматирование."""
		# !!!!!! add CLEARSELECTION
		self.mode = ''
		if self.k_button.isChecked():
			self.mode = 'Conc'
		elif self.m_button.isChecked():
			self.mode = 'Mol'
		elif self.mf_button.isChecked():
			self.mode = 'MolF'
		else:
			self.mode = 'Vol'

		self.calculated_data = self.calculate_data(data_to_display, self.mode)

		self.table_widget.setRowCount(len(data_to_display))
		self.table_widget.setColumnCount(len(COLUMNS_DISPLAY))

		for row_idx, row_data_internal in enumerate(data_to_display):
			is_proh_row = proh_flags_to_display[row_idx]

			d_value_str = row_data_internal.get("D", "").strip().replace(',', '.')
			d_value = None
			current_sum = 0
			try:
				d_value = float(d_value_str)
			except ValueError:
				pass 

			for col_idx, col_display in enumerate(COLUMNS_DISPLAY):
				internal_key = DISPLAY_TO_INTERNAL_MAP.get(col_display, col_display)
				value = row_data_internal.get(internal_key, "")
				
				item = QTableWidgetItem()
				item.setTextAlignment(Qt.AlignCenter)

				item.setBackground(QColor(Qt.white))
				item.setForeground(QColor(Qt.black))
				font = QFont()
				font.setBold(False)
				item.setFont(font)

				if col_display == "#":
					item.setText(value)
					item.setFlags(item.flags() & ~Qt.ItemIsEditable)
				else:
					try:
						num_value = float(str(value).replace(',', '.'))
						item.setData(Qt.DisplayRole, str(value))
						item.setData(Qt.EditRole, num_value)
					except ValueError:
						item.setData(Qt.DisplayRole, str(value))
						item.setData(Qt.EditRole, str(value))
				
				if is_proh_row:
					item.setData(Qt.UserRole, True)
				else:
					item.setData(Qt.UserRole, False)

				if col_display == "D, nm":
					if str(value).lower() == "xxx":
						item.setBackground(QColor(Qt.black))
						item.setForeground(QColor(Qt.white))
						font = item.font()
						font.setBold(True)
						item.setFont(font)

				elif col_display != "#" and str(value).lower() == "xxx":
					item.setForeground(QColor(Qt.red))
					font = item.font()
					font.setBold(True)
					item.setFont(font)

				if col_display in ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]:
					try:
						current_sum += float(value.replace(',', '.') or 0)
					except (ValueError, TypeError):
						pass

				sum_item = QTableWidgetItem()
				sum_item.setText(str(current_sum))
				sum_item.setTextAlignment(Qt.AlignCenter)
				sum_item.setBackground(QColor("#fff6de"))
				sum_item.setForeground(QColor(Qt.black))
				
				self.table_widget.setItem(row_idx, col_idx, item)
				self.table_widget.setItem(row_idx, 6, sum_item)
		
		self.table_widget.horizontalHeader().setSortIndicator(self._current_sort_column, self._current_sort_order)


	def sort_table(self, column_index, toggle_indicator=True):
		"""Обрабатывает сортировку таблицы по клику на заголовок."""
		if toggle_indicator:
			if self._current_sort_column == column_index:
				self._current_sort_order = Qt.DescendingOrder if self._current_sort_order == Qt.AscendingOrder else Qt.AscendingOrder
			else:
				self._current_sort_column = column_index
				self._current_sort_order = Qt.AscendingOrder
		
		sorted_data = []
		sorted_proh_flags = []

		if column_index == 0:
			if self._current_sort_order == Qt.AscendingOrder:
				sorted_data = self._initial_load_data[:]
				sorted_proh_flags = self._initial_load_proh_flags[:]
			else:
				sorted_data = self._initial_load_data[::-1]
				sorted_proh_flags = self._initial_load_proh_flags[::-1]
		else:
			internal_key = DISPLAY_TO_INTERNAL_MAP.get(COLUMNS_DISPLAY[column_index], COLUMNS_DISPLAY[column_index])
			
			sortable_items = []
			for i, row_data in enumerate(self.original_order_data):
				value = row_data.get(internal_key, "").strip().replace(',', '.')
				sortable_value = 0.0
				if value.lower() != 'xxx' and value != '':
					try:
						sortable_value = float(value)
					except ValueError:
						sortable_value = 0.0
				sortable_items.append((sortable_value, row_data, self.original_order_proh_flags[i]))

			sortable_items.sort(key=lambda x: x[0], reverse=(self._current_sort_order == Qt.DescendingOrder))
			
			sorted_data = [item[1] for item in sortable_items]
			sorted_proh_flags = [item[2] for item in sortable_items]

		self.populate_table(sorted_data, sorted_proh_flags)
		self.on_selection_change()

	def add_record(self):
		"""Добавляет новую запись в данные и сохраняет файл, сохраняя сортировку."""
		new_hash = ''.join(random.choices(string.ascii_uppercase, k=3))
		new_record_data = {col: "XXX" for col in COLUMNS_INTERNAL}
		new_record_data[COLUMNS_INTERNAL[0]] = new_hash	
		self.original_order_data.append(new_record_data)
		self.original_order_proh_flags.append(False)	
		
		self._initial_load_data.append(new_record_data)
		self._initial_load_proh_flags.append(False)

		save_data(self.original_order_data, self.original_order_proh_flags)
		
		self.sort_table(self._current_sort_column, toggle_indicator=False)
		self.on_selection_change()

	def add_record_from_diagram(self, x, y):
		selected_rows = set()
		for item in self.table_widget.selectedItems():
			selected_rows.add(item.row())

		"""Добавляет новую запись в данные и сохраняет файл, сохраняя сортировку."""
		new_hash = ''.join(random.choices(string.ascii_uppercase, k=3))
		new_record_data = {col: "XXX" for col in COLUMNS_INTERNAL}
		new_record_data[COLUMNS_INTERNAL[0]] = new_hash 

		diagram_x_param_name_short = self.x_param_display.split(',')[0].strip()
		diagram_y_param_name_short = self.y_param_display.split(',')[0].strip() 

		new_record_data[diagram_x_param_name_short] = x  
		new_record_data[diagram_y_param_name_short] = y 

		self.original_order_data.append(new_record_data)
		self.original_order_proh_flags.append(False)	
		
		self._initial_load_data.append(new_record_data)
		self._initial_load_proh_flags.append(False)

		save_data(self.original_order_data, self.original_order_proh_flags)

		self.sort_table(self._current_sort_column, toggle_indicator=False)

		self.on_selection_change() 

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
		
		hashes_to_delete = [self.table_widget.item(r_idx, 0).text() for r_idx in selected_rows if self.table_widget.item(r_idx, 0)]
		
		new_original_data = []
		new_original_proh_flags = []
		for i, original_row in enumerate(self.original_order_data):
			if original_row.get(COLUMNS_INTERNAL[0]) not in hashes_to_delete:
				new_original_data.append(original_row)
				new_original_proh_flags.append(self.original_order_proh_flags[i])
		
		self.original_order_data = new_original_data
		self.original_order_proh_flags = new_original_proh_flags
		
		self._initial_load_data = self.original_order_data[:]
		self._initial_load_proh_flags = self.original_order_proh_flags[:]

		save_data(self.original_order_data, self.original_order_proh_flags)
		
		self.sort_table(self._current_sort_column, toggle_indicator=False)
		self.on_selection_change()

	def on_cell_double_clicked(self, row, column):
		"""Обрабатывает двойной клик для редактирования ячейки."""
		if self.current_editor: self.save_edit()
		if column == 6:
			return

		self.current_row = row
		self.current_column_idx = column
		
		item = self.table_widget.item(row, column)
		current_value = item.text() if item else ""

		self.current_editor = QLineEdit(self.table_widget)
		self.current_editor.setText(current_value)
		self.current_editor.setAlignment(Qt.AlignCenter)
		
		self.table_widget.setCellWidget(row, column, self.current_editor)
		self.current_editor.setFocus()
		
		self.current_editor.returnPressed.connect(self.save_edit)
		self.current_editor.editingFinished.connect(self.save_edit)
		self.current_editor.setContextMenuPolicy(Qt.CustomContextMenu)
		self.current_editor.customContextMenuRequested.connect(self.show_context_menu_for_editor)

	def show_context_menu_for_editor(self, pos):
		"""Отображает контекстное меню для QLineEdit."""
		menu = QMenu(self.current_editor)
		paste_action = menu.addAction("Вставить")
		
		action = menu.exec_(self.current_editor.mapToGlobal(pos))
		if action == paste_action: self.current_editor.paste()

	def save_edit(self):
		"""Сохраняет отредактированное значение ячейки."""
		if not self.current_editor or self.current_row is None or self.current_column_idx is None: return

		new_value = self.current_editor.text().strip()
		hash_value = self.table_widget.item(self.current_row, 0).text()

		original_idx_to_update = -1
		for i, row_data in enumerate(self.original_order_data):
			if row_data.get(COLUMNS_INTERNAL[0]) == hash_value:
				original_idx_to_update = i
				break

		if original_idx_to_update != -1:
			col_name_display = COLUMNS_DISPLAY[self.current_column_idx]
			col_name_internal = DISPLAY_TO_INTERNAL_MAP.get(col_name_display, col_name_display)
			
			if col_name_internal == "EtOH":
				cleaned_value, new_proh_status = self.process_etoh_edit(new_value, original_idx_to_update)
				self.original_order_proh_flags[original_idx_to_update] = new_proh_status
				self.original_order_data[original_idx_to_update][col_name_internal] = cleaned_value
			else:
				self.original_order_data[original_idx_to_update][col_name_internal] = new_value
			
			self.update_initial_load_data(hash_value, col_name_internal, self.original_order_data[original_idx_to_update][col_name_internal], self.original_order_proh_flags[original_idx_to_update])
			
			save_data(self.original_order_data, self.original_order_proh_flags)
			self.sort_table(self._current_sort_column, toggle_indicator=False)
			self.on_selection_change()

		self.table_widget.removeCellWidget(self.current_row, self.current_column_idx)
		if self.current_editor: self.current_editor.deleteLater()
		self.current_editor = None
		self.current_row = None
		self.current_column_idx = None

	def process_etoh_edit(self, new_value, original_idx):
		"""Обрабатывает специальную логику для PrOH/EtOH."""
		was_proh = self.original_order_proh_flags[original_idx]
		new_proh_status = was_proh 
		cleaned_value = new_value.strip()
		processed_value_lower = cleaned_value.lower()
		
		if processed_value_lower.startswith("proh"):
			new_proh_status = True
			cleaned_value = cleaned_value[len("proh"):].strip()
		elif processed_value_lower.startswith("etoh"):
			new_proh_status = False
			cleaned_value = cleaned_value[len("etoh"):].strip()
		return cleaned_value, new_proh_status

	def update_initial_load_data(self, hash_value, col_internal, new_val, new_proh_flag):
		"""Обновляет соответствующую запись в _initial_load_data."""
		for i, initial_row in enumerate(self._initial_load_data):
			if initial_row.get(COLUMNS_INTERNAL[0]) == hash_value:
				self._initial_load_data[i][col_internal] = new_val
				self._initial_load_proh_flags[i] = new_proh_flag
				break

	def get_selected_data_for_plotting(self):
		"""Извлекает данные из выделенных строк для построения графиков."""
		selected_items = self.table_widget.selectedItems()
		if not selected_items:
			return []
		
		selected_hashes = {item.text() for item in selected_items if item.column() == 0}
		
		plot_data = []

		if self.mode == 'Vol':
			data = self.original_order_data
		else:
			data = self.calculated_data

		for row_data in data:
			if row_data.get(COLUMNS_INTERNAL[0]) in selected_hashes:
				plot_data.append(row_data)
		return plot_data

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
	
		source_data_for_graph = self.get_selected_data_for_plotting()

		# Деления смотрят вовнутрь
		self.ax.tick_params(axis='both', which='major', direction='in', top=True, right=True)
		
		# Если ничего не выбрано ИЛИ выбранные строки не содержат данных, отображаем сообщение
		if not source_data_for_graph:
			self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки)',	
								 horizontalalignment='center', verticalalignment='center',	
								 transform=self.ax.transAxes, fontsize=12, color='gray', wrap=True)
			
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
					# ИСПРАВЛЕННЫЙ БЛОК ГРУППИРОВКИ:
					if group_param_internal == "#":
						hash_value_str = row_data_internal.get(group_param_internal, "").strip()
						if hash_value_str and hash_value_str[0].isalpha():
							group_key = hash_value_str[0]
						else:
							# Эта ветка будет выполняться для пустых или некорректных значений.
							group_key = "Прочее"
					else:
						group_key_str = row_data_internal.get(group_param_internal, "").strip().replace(',', '.')
						try:
							group_key = float(group_key_str)
						except ValueError:
							group_key = group_key_str

					
				if group_key not in grouped_plot_data:
					grouped_plot_data[group_key] = []

				grouped_plot_data[group_key].append({'x': x_val, 'y': d_val, 'hash': hash_val})

			except (ValueError, KeyError, IndexError):
				continue
		
		# Если после фильтрации данные для графика пусты (например, из-за "XXX" или пустых значений)
		if not any(grouped_plot_data.values()):
			self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Возможно, отсутствуют значения D или X)',	
								 horizontalalignment='center', verticalalignment='center',	
								 transform=self.ax.transAxes, fontsize=12, color='gray', wrap=True)
			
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
		for color_info in D_COLOR_RANGES_GRAPH:
			self.ax.axhspan(color_info["range"][0], color_info["range"][1],
							facecolor=color_info["color"], alpha=0.9,
							zorder=0) # zorder=0 гарантирует, что они будут позади точек данных

		self.ax.axhspan(0, -1000000, facecolor='#222222', alpha=1, zorder=1)  
		self.ax.axvspan(0, -1000000, facecolor='#222222', alpha=1, zorder=1)

		# Теперь строим точки данных и линии как обычно
		for group_key in sorted_group_keys:
			plot_data = grouped_plot_data[group_key]
			plot_data.sort(key=lambda item: item['x'])

			x_values = [item['x'] for item in plot_data]
			y_values = [item['y'] for item in plot_data]
			hash_values = [item['hash'] for item in plot_data]

			if x_values and y_values:
				label = f"{group_param_display.split(',')[0].strip()}: {group_key} {group_param_display.split(',')[1].strip()}" if group_param_internal else "Все данные"
				line, = self.ax.plot(x_values, y_values, '-o', markeredgewidth=1, markeredgecolor='k', markersize=5, label=label, color=colors[color_idx % len(colors)])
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
				if group_param_internal != "#":
					self.ax.legend(loc='best', fontsize='small')
			

		else:
			self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки и выберите параметр)',	
								 horizontalalignment='center', verticalalignment='center',	
								 transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
			x_param_name_short = self.selected_param_display.split(',')[0].strip()
			self.coords_label.setText(f"{x_param_name_short}: ? D: ?")


		# self.ax.patch.set_alpha(0.5)
		# self.figure.patch.set_alpha(0.5)

		self.canvas.draw()
		
		x_param_name_short = self.selected_param_display.split(',')[0].strip()
		self.coords_label.setText(f"{x_param_name_short}: ? D: ?")

	def update_diagram(self):

		if hasattr(self, 'current_colorbar') and self.current_colorbar is not None:
			try:
				self.current_colorbar.remove()
			except Exception as e:
				print(f"Warning: Error removing colorbar: {e}")
			finally:
				self.current_colorbar = None

		self.diagram_ax.clear()
		
		self.x_param_display = self.diagram_param_x_selector.currentText()
		self.y_param_display = self.diagram_param_y_selector.currentText()

		interpolation_method = self.interpolation_selector.currentText()
		selected_colormap_name = self.colormap_selector.currentText()

		x_param_internal = DISPLAY_TO_INTERNAL_MAP.get(self.x_param_display, self.x_param_display)
		y_param_internal = DISPLAY_TO_INTERNAL_MAP.get(self.y_param_display, self.y_param_display)

		self.diagram_ax.tick_params(axis='both', which='major', direction='in', top=True, right=True)

		diagram_x_param_name_short = self.x_param_display.split(',')[0].strip()
		diagram_y_param_name_short = self.y_param_display.split(',')[0].strip()
		self.diagram_coords_label.setText(f"{diagram_x_param_name_short}: ? {diagram_y_param_name_short}: ? D: ?")

		# Получаем данные из выделенных строк или все данные
		source_data = self.get_selected_data_for_plotting()

		if not source_data:
			self.diagram_ax.text(0.5, 0.5, "Нет данных для построения диаграммы\n(Выберите строки)",
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.diagram_ax.transAxes, fontsize=12, color='gray')
			
			self.diagram_canvas.draw()
			return


		points = []
		values = [] # D values
		x = []
		y = []
		z = []

		bx = [] 
		by = [] 
		bz = [] 
		bhash = []

		hash_value = []
		for row_data in source_data:
			try:
				x_val = float(str(row_data.get(x_param_internal, "")).replace(',', '.'))
				y_val = float(str(row_data.get(y_param_internal, "")).replace(',', '.'))
				if str(row_data.get("D", "").replace(',', '.')).lower() == "xxx":
					hash_val = str(row_data.get("#", ""))
					bx.append(x_val)
					by.append(y_val)
					bz.append(0)
					bhash.append(hash_val)

				else:
					d_val = float(str(row_data.get("D", "")).replace(',', '.'))
					hash_val = str(row_data.get("#", ""))
					points.append([x_val, y_val])
					values.append(d_val)
					x.append(x_val)
					y.append(y_val)
					z.append(d_val)
					hash_value.append(hash_val)
			except ValueError:
				continue

		if self.x_param_display == self.y_param_display:
			self.diagram_ax.text(0.5, 0.5, 'Выбраны одинаковые параметры\n(необходимо выбрать разные)',
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.diagram_ax.transAxes, fontsize=12, color='red', wrap=True)
			self.diagram_canvas.draw()
			return

		if len(points) < 3:
			self.diagram_ax.text(0.5, 0.5, 'Недостаточно данных для интерполяции\n(требуется минимум 3 точки)',
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.diagram_ax.transAxes, fontsize=12, color='red', wrap=True)
			self.diagram_canvas.draw()
			return


		if (len(np.unique(x)) <= 2 and len(np.unique(y)) <= 2):
			self.diagram_ax.text(0.5, 0.5, 'Невозможно построить диаграмму\n(выбранные точки лежат на одной прямой)',
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.diagram_ax.transAxes, fontsize=12, color='red', wrap=True)
			self.diagram_canvas.draw()
			return

		if not points:
			self.diagram_ax.text(0.5, 0.5, "Нет корректных данных для диаграммы",
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.diagram_ax.transAxes, fontsize=12, color='red')
			
			self.diagram_canvas.draw()
			return

		x = np.array(x)
		y = np.array(y)
		z = np.array(z)



		if np.isclose(x.max(), x.min()) or np.isclose(y.max(), y.min()):
			self.diagram_ax.text(0.5, 0.5, "Данные плоские",
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.diagram_ax.transAxes, fontsize=12, color='gray')
			
			self.diagram_canvas.draw()
			return

		points = np.array(points)
		values = np.array(values)

		# Создаем сетку для интерполяции
		xi = np.linspace(points[:, 0].min(), points[:, 0].max(), self.grid_resolution)
		yi = np.linspace(points[:, 1].min(), points[:, 1].max(), self.grid_resolution)
		xi, yi = np.meshgrid(xi, yi)

		# Интерполируем данные
		self.grid_z = griddata(points, values, (xi, yi), method=interpolation_method)
		self.plot_extent = [points[:, 0].min(), points[:, 0].max(), points[:, 1].min(), points[:, 1].max()]

		cmap = None
		norm = None
		ticks = None
		tick_labels = None

		x_range = x.max() - x.min()
		y_range = y.max() - y.min()

		xi_min = x.min()  if not np.isclose(x_range, 0) else x.min() - 0.05
		xi_max = x.max()  if not np.isclose(x_range, 0) else x.max() + 0.05
		yi_min = y.min()  if not np.isclose(y_range, 0) else y.min() - 0.05
		yi_max = y.max()  if not np.isclose(y_range, 0) else y.max() + 0.05
		
		if np.isclose(x_range, 0) and np.isclose(x.min(), 0):
			xi_min = -0.1
			xi_max = 0.1
		if np.isclose(y_range, 0) and np.isclose(y.min(), 0):
			yi_min = -0.1
			yi_max = 0.1

		self.xi_1d = np.linspace(xi_min, xi_max, 200)
		self.yi_1d = np.linspace(yi_min, yi_max, 200)
		
		masked_ZI = np.ma.masked_invalid(self.grid_z)
		if selected_colormap_name == "nanoparticles":
			cmap = self.nanoparticles_cmap
			
			bounds = [D_COLOR_RANGES_DIAGRAMM[0]["range"][0]] + [item["range"][1] for item in D_COLOR_RANGES_DIAGRAMM]
			bounds = sorted(list(set(bounds))) # Гарантируем уникальность и сортировку
			norm = mcolors.BoundaryNorm(bounds, cmap.N) # cmap.N - количество цветов в ListedColormap

			# Определяем позиции тиков (по центру каждого диапазона)
			ticks = [(item["range"][0] + item["range"][1]) / 2 for item in D_COLOR_RANGES_DIAGRAMM]
			# Определяем текстовые метки для тиков
			tick_labels = [item["label"] for item in D_COLOR_RANGES_DIAGRAMM]

			# Используем levels, соответствующие границам, для contourf
		   # contourf = self.diagram_ax.contourf(xi, yi, self.grid_z, levels=bounds, cmap=cmap, norm=norm, extend='both')
			contourf = self.diagram_ax.imshow(masked_ZI, extent=(xi_min, xi_max, yi_min, yi_max), origin='lower',cmap=cmap, norm=norm, aspect='auto', alpha=0.8)
		else:
			cmap = plt.get_cmap(selected_colormap_name)
			# Для стандартных схем нормализация по умолчанию или автоматическое определение levels
			#contourf = self.diagram_ax.contourf(xi, yi, self.grid_z, cmap=cmap, levels=20, extend='both') # 20 уровней по умолчанию
			contourf = self.diagram_ax.imshow(masked_ZI, extent=(xi_min, xi_max, yi_min, yi_max), origin='lower',cmap=cmap, norm=norm, aspect='auto', alpha=0.8)
		
		scatter = self.diagram_ax.scatter(x, y, c=z, cmap=cmap, norm=norm, edgecolors='k', s=50, label='Исходные данные', zorder=2)

		bx = np.array(bx)
		by = np.array(by)
		bz = np.array(bz)

		bscatter = self.diagram_ax.scatter(bx, by, c='black', edgecolors='k', s=30, label='Исходные данные', zorder=4)

		
		visited_points = set()
		
		for i, id_val in enumerate(hash_value):
			current_point = (x[i], y[i])

			if current_point in visited_points:
				self.diagram_ax.annotate(str(id_val), (x[i], y[i]), textcoords="offset points", xytext=(0,16), ha='center', fontsize=8, color='black', weight='bold')
			else:
				self.diagram_ax.annotate(str(id_val), (x[i], y[i]), textcoords="offset points", xytext=(0,8), ha='center', fontsize=8, color='black', weight='bold')

			visited_points.add(current_point)


		for i, id_val in enumerate(bhash):
			self.diagram_ax.annotate(str(id_val), (bx[i], by[i]),
						textcoords="offset points", xytext=(0,8), ha='center',
						fontsize=8, color='black', weight='bold')

		# Удаляем существующие colorbars, чтобы избежать дублирования при обновлении
		# Эта логика теперь перенесена в начало метода
		# if hasattr(self, 'current_colorbar') and self.current_colorbar is not None:
		#	 self.current_colorbar.remove()
		#	 self.current_colorbar = None

		# Добавляем цветовую шкалу
		# cb = self.diagram_figure.colorbar(contourf, ax=self.diagram_ax, orientation='horizontal', label='D, нм')
		# if selected_colormap_name == "nanoparticles":
		#	 cb.set_ticks(ticks)
		#	 cb.set_ticklabels(tick_labels)
		#	 cb.ax.tick_params(length=0) # Убрать деления, чтобы не мешали меткам
		#	 cb.ax.yaxis.set_tick_params(direction='out') # Убедиться, что метки видны
		# else:
		#	 cb.ax.set_ylabel("D, нм", rotation=270, labelpad=20)

		#self.current_colorbar = cb # Сохраняем ссылку для последующего удаления

		x_range = x.max() - x.min()
		y_range = y.max() - y.min()

		# Добавляем 5% с каждой стороны для общего расширения на 10%
		x_extension = x_range * 0.05
		y_extension = y_range * 0.05

		self.diagram_ax.set_xlim(x.min() - x_extension, x.max() + x_extension)
		self.diagram_ax.set_ylim(y.min() - y_extension, y.max() + y_extension)

		self.plot_extent = [x.min(), x.max(), y.min(), y.max()]
		# *******************************************

		self.diagram_ax.axhspan(0, -1000000, facecolor='#222222', alpha=1, zorder=1)  
		self.diagram_ax.axvspan(0, -1000000, facecolor='#222222', alpha=1, zorder=1)

		self.diagram_ax.set_xlabel(self.x_param_display)
		self.diagram_ax.set_ylabel(self.y_param_display)
		self.diagram_ax.set_title(f"Зависимость D от {self.x_param_display.split(',')[0].strip()} и {self.y_param_display.split(',')[0].strip()}")
		self.diagram_ax.grid(True)
		self.diagram_canvas.draw()

	def update_ratio(self):
		"""Обновляет график на основе выбранных строк и параметра, с возможностью группировки."""
		self.selected_param_a_display = self.ratio_param_a_selector.currentText()
		self.selected_param_b_display = self.ratio_param_b_selector.currentText()

		group_param_display = self.ratio_group_selector.currentText()

		if not self.selected_param_a_display:
			return

		if not self.selected_param_b_display:
			return

		selected_param_a_internal = DISPLAY_TO_INTERNAL_MAP.get(self.selected_param_a_display, self.selected_param_a_display)
		selected_param_b_internal = DISPLAY_TO_INTERNAL_MAP.get(self.selected_param_b_display, self.selected_param_b_display)

		group_param_internal = None
		if group_param_display != "Нет":
			group_param_internal = DISPLAY_TO_INTERNAL_MAP.get(group_param_display, group_param_display)

		self.ratio_ax.clear()

		source_data_for_graph = self.get_selected_data_for_plotting()

		# Деления смотрят вовнутрь
		self.ratio_ax.tick_params(axis='both', which='major', direction='in', top=True, right=True)

		a_param_name_short = self.selected_param_a_display.split(',')[0].strip()
		b_param_name_short = self.selected_param_b_display.split(',')[0].strip()
		self.ratio_coords_label.setText(f"{a_param_name_short}/{b_param_name_short}: ? D: ?")
		
		# Если ничего не выбрано ИЛИ выбранные строки не содержат данных, отображаем сообщение
		if not source_data_for_graph:
			self.ratio_ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки)',	
								 horizontalalignment='center', verticalalignment='center',	
								 transform=self.ratio_ax.transAxes, fontsize=12, color='gray', wrap=True)
			
			self.canvas.draw()
			return

		grouped_plot_data = {}	

		for row_data_internal in source_data_for_graph:
			try:
				d_val_str = row_data_internal.get("D", "").strip().replace(',', '.')
				d_val = float(d_val_str) if d_val_str.lower() not in ['xxx', ''] and d_val_str else np.nan # Использовать nan для пропущенных
				if np.isnan(d_val) or d_val == 0.0: # Игнорировать строки без D или с D=0
					continue

				a_val_str = row_data_internal.get(selected_param_a_internal, "").strip().replace(',', '.')
				if not a_val_str:
					continue	

				b_val_str = row_data_internal.get(selected_param_b_internal, "").strip().replace(',', '.')
				if not b_val_str:
					continue	


				x_val = float(a_val_str)/float(b_val_str)
				
				hash_val = row_data_internal.get("#", "")

				group_key = "Все данные"
				if group_param_internal:
					# ИСПРАВЛЕННЫЙ БЛОК ГРУППИРОВКИ:
					if group_param_internal == "#":
						hash_value_str = row_data_internal.get(group_param_internal, "").strip()
						if hash_value_str and hash_value_str[0].isalpha():
							group_key = hash_value_str[0]
						else:
							# Эта ветка будет выполняться для пустых или некорректных значений.
							group_key = "Прочее"
					else:
						group_key_str = row_data_internal.get(group_param_internal, "").strip().replace(',', '.')
						try:
							group_key = float(group_key_str)
						except ValueError:
							group_key = group_key_str

					
				if group_key not in grouped_plot_data:
					grouped_plot_data[group_key] = []

				grouped_plot_data[group_key].append({'x': x_val, 'y': d_val, 'hash': hash_val})

			except (ValueError, KeyError, IndexError):
				continue
		
		# Если после фильтрации данные для графика пусты (например, из-за "XXX" или пустых значений)
		if not any(grouped_plot_data.values()):
			self.ratio_ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Возможно, отсутствуют значения D или X)',	
								 horizontalalignment='center', verticalalignment='center',	
								 transform=self.ratio_ax.transAxes, fontsize=12, color='gray', wrap=True)
			
			self.canvas.draw()
			x_param_name_short = self.selected_param_display.split(',')[0].strip()
			self.ratio_coords_label.setText(f"{a_param_name_short}/{b_param_name_short}: ? D: ?")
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
			self.ratio_ax.set_xlim(min_x - x_padding, max_x + x_padding)
			self.ratio_ax.set_ylim(min_y - y_padding, max_y + y_padding)

		# Рисуем цветные области *после* установки пределов по данным
		for color_info in D_COLOR_RANGES_GRAPH:
			self.ratio_ax.axhspan(color_info["range"][0], color_info["range"][1],
							facecolor=color_info["color"], alpha=0.9,
							zorder=0) # zorder=0 гарантирует, что они будут позади точек данных

		self.ratio_ax.axhspan(0, -1000000, facecolor='#222222', alpha=1, zorder=1)  
		self.ratio_ax.axvspan(0, -1000000, facecolor='#222222', alpha=1, zorder=1)

		# Теперь строим точки данных и линии как обычно
		for group_key in sorted_group_keys:
			plot_data = grouped_plot_data[group_key]
			plot_data.sort(key=lambda item: item['x'])

			x_values = [item['x'] for item in plot_data]
			y_values = [item['y'] for item in plot_data]
			hash_values = [item['hash'] for item in plot_data]

			if x_values and y_values:
				label = f"{group_param_display.split(',')[0].strip()}: {group_key} {group_param_display.split(',')[1].strip()}" if group_param_internal else "Все данные"
				line, = self.ratio_ax.plot(x_values, y_values, '-o', markeredgewidth=1, markeredgecolor='k', markersize=5, label=label, color=colors[color_idx % len(colors)])
				color_idx += 1

				for i, txt in enumerate(hash_values):
					self.ratio_ax.annotate(txt, (x_values[i], y_values[i]), textcoords="offset points", xytext=(0,5),	
									 ha='center', fontsize=8, color='black', weight='bold')
		
		if self.ratio_ax.lines:
			a_param_short = self.selected_param_a_display.split(',')[0].strip()
			b_param_short = self.selected_param_b_display.split(',')[0].strip()
			self.ratio_ax.set_xlabel(f"{a_param_short}/{b_param_short}")
			self.ratio_ax.set_ylabel("D, nm")
			
			# Применяем форматирование для оси Y (D, nm) до целых чисел
			self.ratio_ax.yaxis.set_major_formatter(ticker.FormatStrFormatter('%d'))

			# Применяем форматирование для оси X до одного знака после запятой
			self.ratio_ax.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.1f'))
			
			# --- Модификация заголовка графика ---
			x_param_short = self.selected_param_display.split(',')[0].strip()
			group_param_short = ""
			if group_param_display != "Нет":
				group_param_short = group_param_display.split(',')[0].strip()
			
			title_parts = [f"D от {x_param_short}"]
			if group_param_short:
				title_parts.append(f"({group_param_short})")
			self.ratio_ax.set_title(" ".join(title_parts))
			# --- Конец модификации заголовка ---

			self.ratio_ax.grid(True)
			if len(grouped_plot_data) > 1:
				if group_param_internal != "#":
					self.ratio_ax.legend(loc='best', fontsize='small')
					
			

		else:
			self.ratio_ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки и выберите параметр)',	
								 horizontalalignment='center', verticalalignment='center',	
								 transform=self.ratio_ax.transAxes, fontsize=10, color='gray', wrap=True)
			x_param_name_short = self.selected_param_display.split(',')[0].strip()
			self.ratio_coords_label.setText(f"{a_param_name_short}/{b_param_name_short}: ? D: ?")


		
		self.ratio_canvas.draw()
		
		x_param_name_short = self.selected_param_display.split(',')[0].strip()
		self.ratio_coords_label.setText(f"{a_param_name_short}/{b_param_name_short}: ? D: ?")

	def plot_parallel_coordinates(self):

		selected_line = []
		line_index = -1;

		self.parallel_ax.clear() 

		if self.mode == 'Vol':
			data = self.original_order_data
		else:
			data = self.calculated_data

		if len(self.get_selected_data_for_plotting()) != 0:
			if len(self.get_selected_data_for_plotting()) == 1: 
				selected_line = self.get_selected_data_for_plotting()
				line_index = data.index(selected_line[0])
			else:
				data = self.get_selected_data_for_plotting()

		if not data:
			return np.array([]), []
			

		# Извлекаем ключи, исключая '#' и 'D', для всех остальных
		keys = [key for key in data[0].keys() if key != '#' and key != 'D']

		# Добавляем 'D' в конец списка ключей
		keys.append('D')

		# ------------------- Начало блока фильтрации данных -------------------
		filtered_data = []
		keys_to_check = [key for key in data[0].keys() if key != '#']

		for item in data:
			is_valid = True
			
			# Проверяем, что 'D' не равно 'XXX'
			if item.get('D') == 'XXX':
				is_valid = False

			# Проверяем на наличие пустых строк для всех числовых параметров
			for key in keys_to_check:
				if not item.get(key) or str(item.get(key)).strip() == '':
					is_valid = False
					break
			
			if is_valid:
				filtered_data.append(item)

		# Если после фильтрации данных не осталось
		if not filtered_data:
			self.parallel_canvas.draw()
			return


		# Теперь все операции будут использовать отфильтрованные данные
		data = filtered_data
		# ------------------- Конец блока фильтрации данных -------------------
		# Создаем пустой список для данных
		data_list = []
		for item in data:
			# Извлекаем значения в новом, заданном порядке
			row_data = [float(item[key]) for key in keys]
			data_list.append(row_data)


		normalized_data = self.normalize_data(np.array(data_list))

		num_points, num_dimensions = normalized_data.shape

		# Получаем все значения 'D' из исходных данных
		d_values = [float(item['D']) for item in data]

		# Находим минимальное и максимальное значение D
		min_d = min(d_values)
		max_d = max(d_values)

		# Выбираем цветовую карту (например, 'viridis')
		cmap = plt.get_cmap('gist_rainbow')

		# Строим линии для каждой точки данных
		for i in range(num_points):
			# Нормируем значение 'D' для получения цвета от 0 до 1
			norm_d = (d_values[i] - min_d) / (max_d - min_d) if (max_d - min_d) != 0 else 0
			
			# Получаем цвет из colormap
			line_color = cmap(norm_d)
			
			# Строим линию с вычисленным цветом
			if line_index != -1:
				if i == line_index:
					self.parallel_ax.plot(normalized_data[i], alpha=1, color='black', label=data[i]['#'], zorder=1000)
				else:
					self.parallel_ax.plot(normalized_data[i], alpha=0.4, color=line_color, label=data[i]['#'])

			else:
				self.parallel_ax.plot(normalized_data[i], alpha=1, color=line_color, label=data[i]['#'])

		# Настраиваем оси
		self.parallel_ax.set_xticks(range(num_dimensions))
		self.parallel_ax.set_xticklabels(keys)

		self.parallel_ax.grid(True)
		self.parallel_ax.set_facecolor('white')
		self.parallel_canvas.draw()

	def normalize_data(self, data_array):
		"""
		Нормирует каждый столбец (параметр) в массиве данных
		в диапазоне от -1 до 1.
		"""
		# Проверяем, что массив не пуст и имеет правильную форму
		if data_array.size == 0 or data_array.ndim != 2:
			return data_array

		# Вычисляем min и max для каждого столбца
		min_vals = data_array.min(axis=0)
		max_vals = data_array.max(axis=0)

		# Предотвращаем деление на ноль, если столбец имеет одинаковые значения
		range_vals = max_vals - min_vals
		range_vals[range_vals == 0] = 1 # Заменяем нули на 1, чтобы не было ошибки

		# Применяем формулу нормировки: 2 * (x - min) / (max - min) - 1
		normalized_array = 2 * (data_array - min_vals) / range_vals - 1

		return normalized_array

	# ! --- События --- начало ----------------------------------------

	#  * graph events

	def on_graph_mouse_motion(self, event):
		if self._pan_graph_active and event.inaxes == self.ax:
			current_x_pixel = event.x
			current_y_pixel = event.y

			# Проверка на None, если мышь быстро вышла за пределы холста
			if current_x_pixel is None or current_y_pixel is None:
				return

			# Вычисляем смещение в пикселях
			pixel_delta_x = current_x_pixel - self._pan_graph_start_x_pixel
			pixel_delta_y = current_y_pixel - self._pan_graph_start_y_pixel

			# Преобразуем пиксельное смещение в смещение в единицах данных
			# Используем преобразование осей из пикселей в данные
			inv = self.ax.transData.inverted()
			
			# Координаты начальной точки и смещенной точки в системе данных
			# Мы хотим узнать, на сколько изменились бы data-координаты, если бы мы сместили пиксели
			# (0,0) в пикселях соответствует некоторой data-координате
			# (pixel_delta_x, pixel_delta_y) соответствует другой data-координате
			# Разница между ними и есть смещение в data-координатах
			
			# Находим data-координату, соответствующую (0,0) пикселям относительно осей
			data_origin = inv.transform((0, 0))
			# Находим data-координату, соответствующую (pixel_delta_x, pixel_delta_y) пикселям относительно осей
			data_offset = inv.transform((pixel_delta_x, pixel_delta_y))
			
			# Разница между этими data-координатами - это и есть смещение в data-координатах
			delta_x_data = data_offset[0] - data_origin[0]
			delta_y_data = data_offset[1] - data_origin[1]

			# Вычисляем новые лимиты осей
			# Для панорамирования мы СУММИРУЕМ дельту к начальным лимитам, чтобы график "следовал"
			# Для оси Y может потребоваться инверсия, так как пиксели Y растут вниз, а data Y - вверх
			new_x_lim = (self._pan_graph_x_lim_on_press[0] - delta_x_data, self._pan_graph_x_lim_on_press[1] - delta_x_data)
			new_y_lim = (self._pan_graph_y_lim_on_press[0] - delta_y_data, self._pan_graph_y_lim_on_press[1] - delta_y_data)


			# Устанавливаем новые лимиты
			self.ax.set_xlim(new_x_lim)
			self.ax.set_ylim(new_y_lim)

			self.canvas.draw()
		else:
			x_param_name = self.selected_param_display.split(',')[0].strip()
			if event.inaxes:
				x, y = event.xdata, event.ydata
				if x is not None and y is not None:
					if x > 0 and y > 0:
						self.coords_label.setText(f"{x_param_name}: {x:.1f} D: {y:.0f}")
					else:
						self.coords_label.setText(f"{x_param_name}: ? D: ?")
				else:
					self.coords_label.setText(f"{x_param_name}: ? D: ?")
			else:
				self.coords_label.setText(f"{x_param_name}: ? D: ?")
	
	def on_graph_enter(self, event): self.canvas.setCursor(Qt.CrossCursor)

	def on_graph_leave(self, event):
		self.canvas.unsetCursor()
		x_param_name_short = self.param_selector.currentText().split(',')[0].strip()
		self.coords_label.setText(f"{x_param_name_short}: ? D: ?")

	def on_graph_press(self, event):
		# Начинаем панорамирование только при нажатии левой кнопки мыши и если курсор в осях
		if event.button == 1 and event.inaxes == self.ax:
			self._pan_graph_active = True
			# Запоминаем начальные пиксельные координаты
			self._pan_graph_start_x_pixel = event.x
			self._pan_graph_start_y_pixel = event.y
			# Запоминаем текущие лимиты осей
			self._pan_graph_x_lim_on_press = self.ax.get_xlim()
			self._pan_graph_y_lim_on_press = self.ax.get_ylim()

	def on_graph_release(self, event):
		# Заканчиваем панорамирование при отпускании кнопки
		if event.button == 1:
			self._pan_graph_active = False
			self._pan_graph_start_x_pixel = None
			self._pan_graph_start_y_pixel = None
			self._pan_graph_x_lim_on_press = None
			self._pan_graph_y_lim_on_press = None
			self.canvas.draw() # Полная перерисовка в конце для четкости

	def on_graph_scroll(self, event):
		# Масштабирование графика
		if event.inaxes == self.ax:
			cur_xlim = self.ax.get_xlim()
			cur_ylim = self.ax.get_ylim()

			xdata = event.xdata # Координата курсора в системе данных
			ydata = event.ydata # Координата курсора в системе данных

			if xdata is None or ydata is None:
				return

			scale_factor = 1.1 # Фактор масштабирования
			if event.button == 'up': # Колесико вниз (отдаление)
				scale_factor = 1 / scale_factor
			
			# Вычисляем новые границы, сохраняя точку под курсором
			new_x_min = xdata - (xdata - cur_xlim[0]) * scale_factor
			new_x_max = xdata + (cur_xlim[1] - xdata) * scale_factor
			new_y_min = ydata - (ydata - cur_ylim[0]) * scale_factor
			new_y_max = ydata + (cur_ylim[1] - ydata) * scale_factor

			self.ax.set_xlim([new_x_min, new_x_max])
			self.ax.set_ylim([new_y_min, new_y_max])
			self.canvas.draw()

	# * diagram events

	def on_diagram_mouse_motion(self, event):
		if self._pan_diagram_active and event.inaxes == self.diagram_ax:
			current_x_pixel = event.x
			current_y_pixel = event.y

			if current_x_pixel is None or current_y_pixel is None:
				return

			pixel_delta_x = current_x_pixel - self._pan_diagram_start_x_pixel
			pixel_delta_y = current_y_pixel - self._pan_diagram_start_y_pixel

			inv = self.diagram_ax.transData.inverted()
			
			# Координаты начальной точки и смещенной точки в системе данных
			# Мы хотим узнать, на сколько изменились бы data-координаты, если бы мы сместили пиксели
			# (0,0) в пикселях соответствует некоторой data-координате
			# (pixel_delta_x, pixel_delta_y) соответствует другой data-координате
			# Разница между ними и есть смещение в data-координатах
			
			# Находим data-координату, соответствующую (0,0) пикселям относительно осей
			data_origin = inv.transform((0, 0))
			# Находим data-координату, соответствующую (pixel_delta_x, pixel_delta_y) пикселям относительно осей
			data_offset = inv.transform((pixel_delta_x, pixel_delta_y))
			
			# Разница между этими data-координатами - это и есть смещение в data-координатах
			delta_x_data = data_offset[0] - data_origin[0]
			delta_y_data = data_offset[1] - data_origin[1]

			# Вычисляем новые лимиты осей
			# Для панорамирования мы СУММИРУЕМ дельту к начальным лимитам, чтобы график "следовал"
			# Для оси Y может потребоваться инверсия, так как пиксели Y растут вниз, а data Y - вверх
			new_x_lim = (self._pan_diagram_x_lim_on_press[0] - delta_x_data, self._pan_diagram_x_lim_on_press[1] - delta_x_data)
			new_y_lim = (self._pan_diagram_y_lim_on_press[0] - delta_y_data, self._pan_diagram_y_lim_on_press[1] - delta_y_data)

			self.diagram_ax.set_xlim(new_x_lim)
			self.diagram_ax.set_ylim(new_y_lim)

			self.diagram_canvas.draw()
		else:
			diagram_x_param_name_short = self.x_param_display.split(',')[0].strip()
			diagram_y_param_name_short = self.y_param_display.split(',')[0].strip()
			if event.inaxes == self.diagram_ax:
				if self.grid_z is not None and self.plot_extent is not None:
					x_data, y_data = event.xdata, event.ydata

					# Проверяем, находится ли курсор в пределах интерполированной сетки
					x_min, x_max, y_min, y_max = self.plot_extent


					# Преобразуем координаты данных в индексы сетки
					nx, ny = self.grid_z.shape
					# Чтобы не выходить за границы индексов
					col = int(np.interp(x_data, [x_min, x_max], [0, nx - 1]))
					row = int(np.interp(y_data, [y_min, y_max], [0, ny - 1]))

					# Убедимся, что индексы находятся в пределах допустимого диапазона
					col = np.clip(col, 0, nx - 1)
					row = np.clip(row, 0, ny - 1)

					d_value = self.grid_z[row, col]

					if (x_data > 0 and y_data > 0):
						if np.isnan(d_value):
							self.diagram_coords_label.setText(f"{diagram_x_param_name_short} {x_data:.1f} {diagram_y_param_name_short}: {y_data:.1f} D: ?")
						else:
							if (x_min <= x_data <= x_max and y_min <= y_data <= y_max):
								self.diagram_coords_label.setText(f"{diagram_x_param_name_short}: {x_data:.1f} {diagram_y_param_name_short}: {y_data:.1f} D: {d_value:.0f}")
							else:
								self.diagram_coords_label.setText(f"{diagram_x_param_name_short} {x_data:.1f} {diagram_y_param_name_short}: {y_data:.1f} D: ?")
					else:
						self.diagram_coords_label.setText(f"{diagram_x_param_name_short}: ? {diagram_y_param_name_short}: ? D: ?")

				else:
					self.diagram_coords_label.setText(f"{diagram_x_param_name_short}: ? {diagram_y_param_name_short}: ? D: ?")
			else:
				self.diagram_coords_label.setText(f"{diagram_x_param_name_short}: ? {diagram_y_param_name_short}: ? D: ?")

	def on_diagram_enter(self, event): self.diagram_canvas.setCursor(Qt.CrossCursor)

	def on_diagram_leave(self, event): 
		self.diagram_canvas.unsetCursor()
		diagram_x_param_name_short = self.x_param_display.split(',')[0].strip()
		diagram_y_param_name_short = self.y_param_display.split(',')[0].strip()
		self.diagram_coords_label.setText(f"{diagram_x_param_name_short}: ? {diagram_y_param_name_short}: ? D: ?")

	def on_diagram_press(self, event):
		# Начинаем панорамирование только при нажатии левой кнопки мыши и если курсор в осях
		if event.button == 1 and event.inaxes == self.diagram_ax:
			self._pan_diagram_active = True
			# Запоминаем начальные пиксельные координаты
			self._pan_diagram_start_x_pixel = event.x
			self._pan_diagram_start_y_pixel = event.y
			# Запоминаем текущие лимиты осей
			self._pan_diagram_x_lim_on_press = self.diagram_ax.get_xlim()
			self._pan_diagram_y_lim_on_press = self.diagram_ax.get_ylim()

		if event.button == 3 and event.inaxes == self.diagram_ax:
			x_data, y_data = event.xdata, event.ydata
			self.add_record_from_diagram(round(x_data), round(y_data))#__________________________________________________________________________________<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<

	def on_diagram_release(self, event):
		# Заканчиваем панорамирование при отпускании кнопки
		if event.button == 1:
			self._pan_diagram_active = False
			self._pan_diagram_start_x_pixel = None
			self._pan_diagram_start_y_pixel = None
			self._pan_diagram_x_lim_on_press = None
			self._pan_diagram_y_lim_on_press = None
			self.diagram_canvas.draw() # Полная перерисовка в конце для четкости

	def on_diagram_scroll(self, event):
		# Масштабирование графика
		if event.inaxes == self.diagram_ax:
			cur_xlim = self.diagram_ax.get_xlim()
			cur_ylim = self.diagram_ax.get_ylim()

			xdata = event.xdata # Координата курсора в системе данных
			ydata = event.ydata # Координата курсора в системе данных

			if xdata is None or ydata is None:
				return

			scale_factor = 1.1 # Фактор масштабирования
			if event.button == 'up': # Колесико вниз (отдаление)
				scale_factor = 1 / scale_factor
			
			# Вычисляем новые границы, сохраняя точку под курсором
			new_x_min = xdata - (xdata - cur_xlim[0]) * scale_factor
			new_x_max = xdata + (cur_xlim[1] - xdata) * scale_factor
			new_y_min = ydata - (ydata - cur_ylim[0]) * scale_factor
			new_y_max = ydata + (cur_ylim[1] - ydata) * scale_factor

			self.diagram_ax.set_xlim([new_x_min, new_x_max])
			self.diagram_ax.set_ylim([new_y_min, new_y_max])
			
			self.diagram_canvas.draw()

	#  * ratio events

	def on_ratio_mouse_motion(self, event):
		if self._pan_ratio_active and event.inaxes == self.ratio_ax:
			current_x_pixel = event.x
			current_y_pixel = event.y

			# Проверка на None, если мышь быстро вышла за пределы холста
			if current_x_pixel is None or current_y_pixel is None:
				return

			# Вычисляем смещение в пикселях
			pixel_delta_x = current_x_pixel - self._pan_ratio_start_x_pixel
			pixel_delta_y = current_y_pixel - self._pan_ratio_start_y_pixel

			# Преобразуем пиксельное смещение в смещение в единицах данных
			# Используем преобразование осей из пикселей в данные
			inv = self.ratio_ax.transData.inverted()
			
			# Координаты начальной точки и смещенной точки в системе данных
			# Мы хотим узнать, на сколько изменились бы data-координаты, если бы мы сместили пиксели
			# (0,0) в пикселях соответствует некоторой data-координате
			# (pixel_delta_x, pixel_delta_y) соответствует другой data-координате
			# Разница между ними и есть смещение в data-координатах
			
			# Находим data-координату, соответствующую (0,0) пикселям относительно осей
			data_origin = inv.transform((0, 0))
			# Находим data-координату, соответствующую (pixel_delta_x, pixel_delta_y) пикселям относительно осей
			data_offset = inv.transform((pixel_delta_x, pixel_delta_y))
			
			# Разница между этими data-координатами - это и есть смещение в data-координатах
			delta_x_data = data_offset[0] - data_origin[0]
			delta_y_data = data_offset[1] - data_origin[1]

			# Вычисляем новые лимиты осей
			# Для панорамирования мы СУММИРУЕМ дельту к начальным лимитам, чтобы график "следовал"
			# Для оси Y может потребоваться инверсия, так как пиксели Y растут вниз, а data Y - вверх
			new_x_lim = (self._pan_ratio_x_lim_on_press[0] - delta_x_data, self._pan_ratio_x_lim_on_press[1] - delta_x_data)
			new_y_lim = (self._pan_ratio_y_lim_on_press[0] - delta_y_data, self._pan_ratio_y_lim_on_press[1] - delta_y_data)


			# Устанавливаем новые лимиты
			self.ratio_ax.set_xlim(new_x_lim)
			self.ratio_ax.set_ylim(new_y_lim)

			self.ratio_canvas.draw()
		else:
			a_param_name = self.selected_param_a_display.split(',')[0].strip()
			b_param_name = self.selected_param_b_display.split(',')[0].strip()
			if event.inaxes:
				x, y = event.xdata, event.ydata
				if x is not None and y is not None:
					if x > 0 and y > 0:
						self.ratio_coords_label.setText(f"{a_param_name}/{b_param_name}: {x:.1f} D: {y:.0f}")
					else:
						self.ratio_coords_label.setText(f"{a_param_name}/{b_param_name}: ? D: ?")
				else:
					self.ratio_coords_label.setText(f"{a_param_name}/{b_param_name}: ? D: ?")
			else:
				self.ratio_coords_label.setText(f"{a_param_name}/{b_param_name}: ? D: ?")
	
	def on_ratio_enter(self, event): self.ratio_canvas.setCursor(Qt.CrossCursor)

	def on_ratio_leave(self, event):
		self.ratio_canvas.unsetCursor()
		a_param_name = self.selected_param_a_display.split(',')[0].strip()
		b_param_name = self.selected_param_b_display.split(',')[0].strip()
		self.ratio_coords_label.setText(f"{a_param_name}/{b_param_name}: ? D: ?")

	def on_ratio_press(self, event):
		# Начинаем панорамирование только при нажатии левой кнопки мыши и если курсор в осях
		if event.button == 1 and event.inaxes == self.ratio_ax:
			self._pan_ratio_active = True
			# Запоминаем начальные пиксельные координаты
			self._pan_ratio_start_x_pixel = event.x
			self._pan_ratio_start_y_pixel = event.y
			# Запоминаем текущие лимиты осей
			self._pan_ratio_x_lim_on_press = self.ratio_ax.get_xlim()
			self._pan_ratio_y_lim_on_press = self.ratio_ax.get_ylim()

	def on_ratio_release(self, event):
		# Заканчиваем панорамирование при отпускании кнопки
		if event.button == 1:
			self._pan_ratio_active = False
			self._pan_ratio_start_x_pixel = None
			self._pan_ratio_start_y_pixel = None
			self._pan_ratio_x_lim_on_press = None
			self._pan_ratio_y_lim_on_press = None
			self.ratio_canvas.draw() # Полная перерисовка в конце для четкости

	def on_ratio_scroll(self, event):
		# Масштабирование графика
		if event.inaxes == self.ratio_ax:
			cur_xlim = self.ratio_ax.get_xlim()
			cur_ylim = self.ratio_ax.get_ylim()

			xdata = event.xdata # Координата курсора в системе данных
			ydata = event.ydata # Координата курсора в системе данных

			if xdata is None or ydata is None:
				return

			scale_factor = 1.1 # Фактор масштабирования
			if event.button == 'up': # Колесико вниз (отдаление)
				scale_factor = 1 / scale_factor
			
			# Вычисляем новые границы, сохраняя точку под курсором
			new_x_min = xdata - (xdata - cur_xlim[0]) * scale_factor
			new_x_max = xdata + (cur_xlim[1] - xdata) * scale_factor
			new_y_min = ydata - (ydata - cur_ylim[0]) * scale_factor
			new_y_max = ydata + (cur_ylim[1] - ydata) * scale_factor

			self.ratio_ax.set_xlim([new_x_min, new_x_max])
			self.ratio_ax.set_ylim([new_y_min, new_y_max])
			self.ratio_canvas.draw()

	def on_mode_changed(self):

		sender = self.sender()
		is_checked = sender.isChecked()

		if is_checked:
			for button in self.mode_buttons:
				if button is not sender:
					button.setChecked(False)

		

		self.sort_table(self._current_sort_column, toggle_indicator=False)
		self.on_selection_change()

	# --- События --- конец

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
		self.result_label.setStyleSheet("color: #0033FF;") # Новый цвет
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

	def generate_qr_code(self):

		text = ""

		if self.get_selected_data_for_plotting():
			text = format_data_to_line(self.get_selected_data_for_plotting()[0], False)
			text_to_add = self.get_selected_data_for_plotting()[0]["#"]

		if not text:
			# Если поле пустое
			text = ":)"
			text_to_add = text
			
		qr = qrcode.QRCode(
			version=1,
			error_correction=qrcode.constants.ERROR_CORRECT_M,
			box_size=10,
			border=2,
		)
		qr.add_data(text)
		qr.make(fit=True)

		# Создаем изображение QR-кода
		img_qr = qr.make_image(fill_color="black", back_color="white").convert('RGBA')


		qr_width, qr_height = img_qr.size

		logo_size = qr_width // 4
		logo_img = Image.new('RGBA', (logo_size, logo_size), (255, 255, 255, 0))
		draw_logo = ImageDraw.Draw(logo_img)

		padding = 5
		corner_radius = 15
		draw_logo.rounded_rectangle(
			[padding, padding, logo_size - padding, logo_size - padding],
			radius=corner_radius,
			fill="white",
			outline="black",
			width=4
		)

		font_size = int(logo_size * 0.6)

		# ИСПРАВЛЕНО: Явное указание пути к файлу шрифта
		font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font/BrassMono-Bold.ttf")
		try:
			font = ImageFont.truetype(font_path, size=font_size)
		except IOError:
			try:
				font = ImageFont.truetype("arial.ttf", size=font_size)
			except IOError:
				font = ImageFont.load_default()
		except Exception as font_err:
			font = ImageFont.load_default()

		bbox = draw_logo.textbbox((0, 0), text_to_add, font=font)
		textwidth = bbox[2] - bbox[0]
		textheight = bbox[3] - bbox[1]

		x_text = (logo_size - textwidth) // 2
		y_text = (logo_size - textheight) // 2 - bbox[1]

		draw_logo.text((x_text, y_text), text_to_add, fill="black", font=font)

		final_logo_size = img_qr.width // 4
		scaled_logo = logo_img.resize((final_logo_size, final_logo_size), resample=Image.LANCZOS)

		x_pos = (qr_width - final_logo_size) // 2
		y_pos = (qr_height - final_logo_size) // 2
		img_qr.paste(scaled_logo, (x_pos, y_pos), scaled_logo)
		
		# Конвертируем изображение в формат, понятный PyQt
		buffer = BytesIO()
		img_qr.save(buffer, "PNG")
		qimage = QImage.fromData(buffer.getvalue())
		pixmap = QPixmap.fromImage(qimage)

		scaled_pixmap = pixmap.scaled(114, 114, Qt.KeepAspectRatio, Qt.FastTransformation)

		# Отображаем QR-код в QLabel
		self.qr_code_label.setPixmap(scaled_pixmap)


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

		# Требуется минимум 3 точки для curve_fit
		if not t_values or len(t_values) < 3: 
			self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Введите хотя бы 3 пары значений t и D)', # ИЗМЕНЕНИЕ сообщения
								 horizontalalignment='center', verticalalignment='center',
								 transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
			self.saturation_time_label.setText("Выход на насыщение: ?")
			self.saturation_diameter_label.setText("Ожидаемый диаметр: ?")
			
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
				self.ax.plot(t_saturation_seconds, saturation_curve(t_saturation_seconds, A_fit, k_fit, C_fit), 'o', color='green', markersize=8, label='Точка насыщения')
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
		self.ax.tick_params(axis='both', which='major', direction='in', top=True, right=True) # Деления вовнутрь
		
		self.canvas.draw()


# ... (код до этого места остается без изменений)

class CombinedDelegate(QStyledItemDelegate):
	def _get_color_for_char(self, char):
		"""
		Генерирует уникальный и постоянный яркий цвет на основе символа.
		Гарантирует максимальное отличие между цветами.
		"""
		num_colors = 10
		hue_index = ord(char) % num_colors
		hue = hue_index / num_colors

		saturation = 0.9
		value = 0.9
		return QColor.fromHsvF(hue, saturation, value)

	def paint(self, painter, option, index):
		main_window = self.parent().window()
		cell_value = index.data()
		
		# Общая проверка: если значение 'XXX', используем стандартную отрисовку
		if cell_value == 'XXX':
			super().paint(painter, option, index)
			return


		if index.column() == 0:
			painter.save()
			painter.setRenderHint(QPainter.Antialiasing)
			super().paint(painter, option, index)
			cell_value = index.data()
			has_number = any(char.isdigit() for char in cell_value)
			if has_number:
				first_char = cell_value[0]
				color = self._get_color_for_char(first_char)
				painter.setBrush(QBrush(color))
				painter.setPen(Qt.NoPen)
				x_pos = option.rect.x() + 2
				y_pos = option.rect.y()
				painter.drawRoundedRect(x_pos, y_pos + 1, 5, 18, 3, 3)
			painter.restore()

		elif index.column() == 1:
			painter.save()
			painter.setRenderHint(QPainter.Antialiasing)
			super().paint(painter, option, index)
			cell_value = index.data()
			diameter = None
			# Проверяем, не является ли значение 'XXX'
			if cell_value != 'XXX':
				try:
					diameter = float(cell_value.replace(" ", ""))
				except (ValueError, AttributeError):
					pass

			is_in_range = False

			if diameter is not None:
				for color_info in D_COLOR_RANGES:
					min_d, max_d = color_info["range"]
					if min_d <= diameter <= max_d:
						painter.setBrush(QColor(color_info["color"]))
						is_in_range = True
						break

			if not is_in_range:
				painter.setPen(QPen(Qt.transparent))
				painter.setBrush(QColor(0, 0, 0, 0))
			else:
				pen = QPen(QColor(0, 0, 0))
				pen.setWidth(1)
				painter.setPen(pen)

			circle_size = 10
			x_offset = 10
			x_pos = option.rect.right() - x_offset - circle_size
			y_pos = option.rect.y() + (option.rect.height() - circle_size) // 2
			painter.drawEllipse(x_pos, y_pos, circle_size, circle_size)
			painter.restore()

		elif index.column() in [2, 3, 4, 5]:
			painter.save()
			painter.setRenderHint(QPainter.Antialiasing)
			
			original_value = index.data()
			final_text = original_value

			# Обновленная логика для обработки 'XXX'
			if original_value == 'XXX':
				final_text = 'XXX'
			elif main_window.mode != 'Vol':
				try:
					# Определяем ключ словаря на основе номера колонки
					column_map = {
						2: 'EtOH',
						3: 'H2O',
						4: 'NH4OH',
						5: 'TEOS'
					}
					data_key = column_map.get(index.column())
					
					if data_key in main_window.calculated_data[index.row()]:
						value = float(main_window.calculated_data[index.row()][data_key])
						final_text = f"{round(value, 4)}"
					else:
						final_text = original_value # Если ключа нет, оставляем исходное значение

				except (ValueError, IndexError):
					final_text = original_value
			
			# Обновление заголовков таблицы
			if main_window.mode != 'Vol':
				main_window.table_widget.setHorizontalHeaderLabels(main_window.headers_nonvol[main_window.mode])
			else:
				main_window.table_widget.setHorizontalHeaderLabels(main_window.headers_ml)
			
			# Стандартная отрисовка текста
			painter.setFont(option.font)
			if option.state & QtWidgets.QStyle.State_Selected:
				painter.setPen(option.palette.highlightedText().color())
				painter.fillRect(option.rect, option.palette.highlight())
			else:
				painter.setPen(option.palette.text().color())

			painter.drawText(option.rect, Qt.AlignVCenter | Qt.AlignHCenter, final_text)

			# Логика для фиолетового кружка (только для колонки 2)
			if index.column() == 2:
				is_proh = index.data(Qt.UserRole)
				if is_proh:
					pen = QPen(QColor(0, 0, 0))
					pen.setWidth(1)
					painter.setPen(pen)
					painter.setBrush(QColor("#C300FF"))
					square_size = 6
					x_pos = option.rect.x() + (option.rect.width() - square_size) - 2
					y_pos = option.rect.y() + 2
					painter.drawEllipse(x_pos, y_pos, square_size, square_size)

			painter.restore()

		else:
			super(CombinedDelegate, self).paint(painter, option, index)

if __name__ == "__main__":

	app = QApplication(sys.argv)
	
	icon_path = os.path.join(os.path.dirname(__file__), "icon.ico")
	if os.path.exists(icon_path):
		app.setWindowIcon(QIcon(icon_path))
	else:
		print(f"Внимание: Файл иконки '{icon_path}' не найден.")

	window = DataApp()
	window.show()
	sys.exit(app.exec_())