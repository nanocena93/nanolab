import sys
import os
import re  # Добавлен модуль для работы с регулярными выражениями
import numpy as np
import pandas as pd
from scipy.integrate import trapezoid as trapz
from scipy.ndimage import gaussian_filter1d
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QLineEdit, QFileDialog, QGroupBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QSplitter, QComboBox, QSlider, QButtonGroup, QRadioButton,
    QCheckBox, QMessageBox, QStyle, QStyleOptionSlider, QFrame, QDoubleSpinBox,
    QTreeWidget, QTreeWidgetItem, QAbstractItemView, QDialog, QTextEdit, QGridLayout
)
from PyQt5.QtCore import Qt, pyqtSignal, QRect
from PyQt5.QtGui import QColor, QPainter, QBrush, QCursor, QKeySequence
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.ticker as ticker

# --- CONSTANTS & STYLES ---
SLIDER_QSS = """
QSlider::groove:horizontal { border: 1px solid #bbb; background: #e0e0e0; height: 5px; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #2974ff; border-radius: 2px; }
QSlider::handle:horizontal { background: #444; border: 1px solid #444; width: 10px; height: 10px; margin: -4px 0; border-radius: 5px; }

QSlider::groove:vertical { border: 1px solid #bbb; background: #e0e0e0; width: 5px; border-radius: 2px; }
QSlider::add-page:vertical { background: #2974ff; border-radius: 2px; }
QSlider::handle:vertical { background: #444; border: 1px solid #444; height: 10px; width: 10px; margin: 0 -4px; border-radius: 5px; }
"""

TRANS = {
    'load_box': {'ru': 'Загрузка петель', 'en': 'Load Loops'},
    'btn_load': {'ru': '➕Добавить', 'en': '➕Add Files'},
    'ctrl_box': {'ru': 'Управление', 'en': 'Controls'},
    'show_all': {'ru': 'Все', 'en': 'All'},
    'lock_sel': {'ru': '🔒 Блок', 'en': '🔒 Lock'},
    'sel_loop': {'ru': '<b>Выбор (Target):</b>', 'en': '<b>Target Loop:</b>'},
    'apply_all': {'ru': '>> Влиять на все петли', 'en': '>> Affect all loops'},
    'show_avg': {'ru': 'Средняя кривая', 'en': 'Average Curve'},
    'show_ln': {'ru': 'Линии Hc/ms', 'en': 'Lines Hc/ms'},
    'show_rng': {'ru': 'Авто диапазон', 'en': 'Auto Range'},
    'show_cut': {'ru': 'Cutoff линия', 'en': 'Cutoff Line'},
    'show_aux': {'ru': 'Вспомогательные линии', 'en': 'Auxiliary Lines'},
    'rng_lbl': {'ru': 'Диапазон Авто-Наклон (%)', 'en': 'Auto-Slope Range (%)'},
    'btn_auto': {'ru': 'Авто-Наклон', 'en': 'Auto-Slope'},
    'btn_cy': {'ru': 'Центр Y', 'en': 'Center Y'},
    'btn_man': {'ru': 'Ручной наклон (Click)', 'en': 'Manual (Click)'},
    'btn_del': {'ru': 'Удалить точки', 'en': 'Delete points'},
    'cut_lbl': {'ru': 'Интегр. Cutoff (%)', 'en': 'Integ. Cutoff (%)'},
    'smooth_lbl': {'ru': 'Сглаживание', 'en': 'Smooth'},
    'slope_tit': {'ru': '<b>НАКЛОН</b>', 'en': '<b>SLOPE</b>'},
    'drift_tit': {'ru': '<b>ДРЕЙФ</b>', 'en': '<b>DRIFT</b>'},
    'yshift_tit': {'ru': '<b>СДВИГ Y</b>', 'en': '<b>Y-SHIFT</b>'},
    'sens': {'ru': 'Чувств.', 'en': 'Sens.'},
    'reset_view': {'ru': '🔄 Сброс вида', 'en': '🔄 Reset View'},
    'save_plot': {'ru': '💾 Сохранить график', 'en': '💾 Save Plot'},
    'corr_lbl': {'ru': 'Корректированные петли:', 'en': 'Corrected loops:'},
    'par_lbl': {'ru': 'Параметры:', 'en': 'Parameters:'},
    'ani_lbl': {'ru': 'Анизотропия:', 'en': 'Anisotropy:'},
    'btn_exp': {'ru': 'Экспорт', 'en': 'Export'},
    'btn_sort': {'ru': 'Сортировать', 'en': 'Sort'},
    'help_tit': {'ru': 'Справка', 'en': 'Help'}
}

COLORS = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

# --- KEYWORD LISTS FOR RECOGNITION ---
# Множества для быстрого поиска (все в нижнем регистре)
IP_ALIASES = {'ip', 'inplane', 'inpl', 'inp'}
OOP_ALIASES = {'op', 'pp', 'oop', 'outofplane'}

# --- CUSTOM WIDGETS ---
class ScientificDoubleSpinBox(QDoubleSpinBox):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setDecimals(10)
        self.setRange(-1e12, 1e12)
        self.setKeyboardTracking(False)

    def textFromValue(self, value):
        if 0 < abs(value) < 1e-4:
            return f"{value:.4e}"
        return f"{value:.6f}"

    def valueFromText(self, text):
        try:
            return float(text)
        except ValueError:
            return 0.0

class RangeSlider(QSlider):
    rangeChanged = pyqtSignal(int, int)

    def __init__(self, *args):
        super().__init__(*args)
        self._low = self.minimum()
        self._high = self.maximum()
        self.pressed_control = None
        self.setMouseTracking(True)

    def low(self):
        return self._low

    def setLow(self, low):
        self._low = max(self.minimum(), min(low, self._high))
        self.update()

    def high(self):
        return self._high

    def setHigh(self, high):
        self._high = max(self._low, min(high, self.maximum()))
        self.update()
        
    h_w, h_h = 12, 12 # Ширина и высота ползунка

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        
        # Получаем прямоугольник "желоба"
        # QStyle.SC_SliderGroove — это область, по которой движется ползунок. 
        # Она не включает место для самого ползунка в крайних точках!
        gr = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)

        # Draw Groove
        painter.setPen(QColor("#bbb"))
        painter.setBrush(QColor("#e0e0e0"))
        # Рисуем "желоб" по всей области gr
        painter.drawRoundedRect(gr, 2, 2) 

        rang = self.maximum() - self.minimum()
        if rang == 0: return

        # --- КОРРЕКЦИЯ ДЛЯ ПРАВИЛЬНОГО ОТОБРАЖЕНИЯ ПОЛЗУНКОВ ---
        
        # Запас, равный половине ширины ползунка
        handle_offset = self.h_w // 2 
        
        # Эффективная ширина для движения центра ползунка. 
        # Она должна быть меньше ширины "желоба" на ширину одного ползунка.
        w_eff = gr.width() - 2 * handle_offset 
        
        # Начальная точка для вычисления позиций центров ползунков
        x_start = gr.x() + handle_offset 
        
        # Вычисление позиций центров ползунков относительно скорректированной области
        pos_l = x_start + int(((self._low - self.minimum()) / rang) * w_eff)
        pos_h = x_start + int(((self._high - self.minimum()) / rang) * w_eff)
        
        # -----------------------------------------------------------

        # Draw Selected Range (Рисование выделенного диапазона)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#2974ff"))
        if pos_h > pos_l:
            # Для рисования диапазона используем те же скорректированные позиции
            painter.drawRoundedRect(QRect(pos_l, gr.y(), pos_h - pos_l, gr.height()), 2, 2)

        # Draw Handles (Рисование ползунков)
        painter.setBrush(QColor("#444"))
        painter.setPen(QColor("#444"))
        
        cy = gr.center().y() # Центр по вертикали

        # Создаем прямоугольники для ползунков вокруг их центров (pos_l и pos_h)
        self.rect_l = QRect(pos_l - handle_offset, cy - self.h_h // 2, self.h_w, self.h_h)
        self.rect_h = QRect(pos_h - handle_offset, cy - self.h_h // 2, self.h_w, self.h_h)
        
        painter.drawRoundedRect(self.rect_l, 5, 5) # Рисуем левый ползунок
        painter.drawRoundedRect(self.rect_h, 5, 5) # Рисуем правый ползунок

    def mousePressEvent(self, event):
        if hasattr(self, 'rect_l') and self.rect_l.contains(event.pos()):
            self.pressed_control = "low"
        elif hasattr(self, 'rect_h') and self.rect_h.contains(event.pos()):
            self.pressed_control = "high"
        else:
            v = self.p2v(event.pos().x())
            if abs(v - self._low) < abs(v - self._high):
                self.setLow(v)
                self.pressed_control = "low"
            else:
                self.setHigh(v)
                self.pressed_control = "high"
            self.rangeChanged.emit(self._low, self._high)

    def mouseMoveEvent(self, ev):
        if self.pressed_control:
            v = self.p2v(ev.pos().x())
            if self.pressed_control == "low":
                self.setLow(v)
            else:
                self.setHigh(v)
            self.rangeChanged.emit(self._low, self._high)

    def mouseReleaseEvent(self, ev):
        self.pressed_control = None
        self.update()

    def p2v(self, x):
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        gr = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
        return int(self.minimum() + ((x - gr.x()) * (self.maximum() - self.minimum()) / gr.width()))

class CopyTableWidget(QTableWidget):
    def keyPressEvent(self, event):
        if event.matches(QKeySequence.Copy):
            self.copy_selection()
        else:
            super().keyPressEvent(event)

    def copy_selection(self):
        selection = self.selectedRanges()
        if not selection: return
        rows = sorted(list(set(r for sel in selection for r in range(sel.topRow(), sel.bottomRow() + 1))))
        cols = sorted(list(set(c for sel in selection for c in range(sel.leftColumn(), sel.rightColumn() + 1))))
        text_table = ""
        for r in rows:
            row_data = []
            for c in cols:
                item = self.item(r, c)
                row_data.append(item.text() if item else "")
            text_table += "\t".join(row_data) + "\n"
        QApplication.clipboard().setText(text_table.strip())

# --- DATA MODEL ---
class LoopData:
    def __init__(self, filepath, type_label='unknown', color_idx=0, orig_idx=0):
        self.filepath = filepath
        self.filename = os.path.basename(filepath)
        
        # New type detection logic applied immediately
        self.loop_type = self.detect_type() 
        
        self.color_idx = color_idx
        self.orig_idx = orig_idx
        self.visible = True
        self.locked = False
        self.df = None
        # User Parameters
        self.area_val = 1.0
        self.thick_val = 10.0
        # Corrections
        self.slope_auto = 0.0
        self.slope_manual = 0.0
        self.drift_val = 0.0
        self.y_offset = 0.0
        self.y_shift_manual = 0.0
        # Analysis Params
        self.param_cutoff = 100
        self.param_smooth = 10
        self.param_approx_l = 70
        self.param_approx_h = 100
        # Coercivity
        self.manual_hc_active = False
        self.Hc_left = 0.0
        self.Hc_right = 0.0
        self.Hc_left_val = 0.0
        self.Hc_right_val = 0.0
        # Calculated
        self.ms_raw = 1e-5
        self.max_field = 10000.0
        self.ms = 0.0
        self.mr = 0.0
        self.Ms = 0.0
        self.Mr = 0.0
        self.Ha = 0.0
        self.S_box = 0.0
        self.S_under = 0.0
        self.S_above = 0.0
        self.H_integ_limit = 0.0
        self.avg_full_x = None
        self.avg_full_y = None

    def detect_type(self):
        """
        Определяет тип петли (ip/oop) на основе имени файла.
        Разбивает имя по разделителям и ищет ключевые слова.
        """
        # Убираем расширение и приводим к нижнему регистру
        name_lower = os.path.splitext(self.filename)[0].lower()
        
        # Разбиваем на токены по _, -, точке или пробелу
        tokens = re.split(r'[_\-\.\s]', name_lower)
        
        # 1. Проверяем точные совпадения токенов (приоритет)
        for t in tokens:
            if t in IP_ALIASES:
                return 'ip'
            if t in OOP_ALIASES:
                return 'oop'
                
        # 2. Если токены не сработали, ищем подстроки (на всякий случай)
        for tag in IP_ALIASES:
            if tag in name_lower:
                return 'ip'
        for tag in OOP_ALIASES:
            if tag in name_lower:
                return 'oop'
                
        return 'unknown'

    def load(self):
        try:
            with open(self.filepath, 'r', encoding='utf-8', errors='ignore') as f:
                hr = next((i for i, l in enumerate(f) if "Field(Oe)" in l and "Moment(emu)" in l), None)
            if hr is None: raise ValueError
            self.df = pd.read_csv(self.filepath, skiprows=hr, sep='\t', engine='python')
            self.df.columns = [c.strip() for c in self.df.columns]
            self.df = self.df[['Field(Oe)', 'Moment(emu)']].dropna()
            self.df = self.df.apply(pd.to_numeric, errors='coerce').dropna().reset_index(drop=True)

            if not self.df.empty:
                self.ms_raw = np.max(np.abs(self.df['Moment(emu)'].values))
                self.max_field = np.max(np.abs(self.df['Field(Oe)'].values))
                if self.max_field == 0: self.max_field = 10000
                if self.ms_raw == 0: self.ms_raw = 1e-5
                self.Hc_left_val = -self.max_field * 0.1
                self.Hc_right_val = self.max_field * 0.1
        except:
            self.df = None
            self.ms_raw = 1e-5

    def get_volume_cm3(self, area_unit, thick_unit):
        s_input = self.area_val
        if area_unit == "mm²": s_cm2 = s_input / 100.0
        elif area_unit == "m²": s_cm2 = s_input * 10000.0
        else: s_cm2 = s_input 

        h_input = self.thick_val
        if thick_unit == "Å": h_cm = h_input * 1e-8
        elif thick_unit == "nm": h_cm = h_input * 1e-7
        elif thick_unit == "μm": h_cm = h_input * 1e-4
        elif thick_unit == "mm": h_cm = h_input * 1e-1
        else: h_cm = h_input 
        return s_cm2 * h_cm

    def get_m_corr(self):
        if self.df is None: return np.array([])
        H = self.df['Field(Oe)'].values
        m_raw = self.df['Moment(emu)'].values
        m = m_raw - (H * (self.slope_auto + self.slope_manual))
        if abs(self.drift_val) > 1e-15:
            m -= np.linspace(0, 1, len(m)) * self.drift_val
        return m - self.y_offset - self.y_shift_manual

# --- MAIN WINDOW ---
class VSMMaster(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cur_lang = "ru"
        self.setWindowTitle("VSM Master v7.9 [Far Eastern Federal University, Thin Film Laboratory]")
        self.resize(1600, 950)
        self.setStyleSheet(SLIDER_QSS) 

        # State
        self.loops = []
        self.colors = COLORS
        self.align_mode = False
        self.delete_mode = False
        self.align_target_loop = None
        self.align_points = []
        self.slider_active = False 
        self.ax1_lims = None
        self.ax2_lims = None
        self.force_reset = False
        self.syncing_ui = False
        self.current_target_loop = None
        self.mult_slope = 1e-8
        self.mult_drift = 1e-5
        self.mult_y = 1e-5
        self.sort_state = False

        self.init_ui()
        self.retranslate_ui()

    def tr_txt(self, key):
        return TRANS.get(key, {}).get(self.cur_lang, key)

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # Splitter for Top Section
        self.split = QSplitter(Qt.Horizontal)

        # Build Panels
        self.left_panel = self.setup_left_panel()
        self.center_panel = self.setup_center_panel()
        self.right_panel = self.setup_right_panel()

        self.split.addWidget(self.left_panel)
        self.split.addWidget(self.center_panel)
        self.split.addWidget(self.right_panel)
        self.split.setStretchFactor(0, 0)
        self.split.setStretchFactor(1, 0)
        self.split.setStretchFactor(2, 1)

        self.bottom_panel = self.setup_bottom_panel()
        main_layout.addWidget(self.split, 10)
        main_layout.addWidget(self.bottom_panel, 6)
        
        self.split.setSizes([380, 300, 1000])

    def setup_left_panel(self):
        left_widget = QWidget()
        left_widget.setFixedWidth(380)
        left_layout = QVBoxLayout(left_widget)

        # 1. Load Group
        self.gb1 = QGroupBox()
        l1 = QVBoxLayout(self.gb1)
        h_load = QHBoxLayout()
        h_load.setSpacing(2) 

        # Keep inputs for compatibility, but logic is now auto-detect
        self.tag1 = QLineEdit("ip")
        self.tag1.setPlaceholderText("IP tag")
        self.tag1.setMaximumWidth(40)
        self.tag2 = QLineEdit("pp")
        self.tag2.setPlaceholderText("PP tag")
        self.tag2.setMaximumWidth(40)

        h_load.addWidget(QLabel("IP:"))
        h_load.addWidget(self.tag1)
        h_load.addSpacing(10) 
        h_load.addWidget(QLabel("PP:"))
        h_load.addWidget(self.tag2)
        l1.addLayout(h_load)

        # 2. Controls Group
        self.gb2 = QGroupBox()
        l2 = QVBoxLayout(self.gb2)
        h_r1 = QHBoxLayout()
        self.chk_all = QCheckBox()
        self.chk_all.setChecked(True)
        self.chk_all.clicked.connect(self.toggle_all_loops)
        
        self.bt_lock = QPushButton()
        self.bt_lock.setFixedWidth(80)
        self.bt_lock.clicked.connect(self.toggle_lock_selected_btn)

        self.bt_load = QPushButton()
        self.bt_load.setFixedWidth(80)
        self.bt_load.clicked.connect(self.load_files)

        h_r1.addWidget(self.chk_all)
        h_r1.addWidget(self.bt_lock)
        h_r1.addWidget(self.bt_load)
        l2.addLayout(h_r1)

        # Tree Widget
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["V", "L", "T", "File"])
        self.tree.setColumnWidth(0, 30)
        self.tree.setColumnWidth(1, 30)
        self.tree.setColumnWidth(2, 30)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.itemSelectionChanged.connect(self.sync_combo_from_tree)
        l2.addWidget(self.tree, 1)

        # Apply All Checkbox
        self.chk_apply_all = QCheckBox()
        self.chk_apply_all.setStyleSheet("color: darkred; font-weight: bold")
        self.chk_apply_all.setChecked(True)
        l2.addWidget(self.chk_apply_all)
        l2.addSpacing(5)

        # Plot Settings Grid
        self.chk_quad = QCheckBox()
        self.chk_quad.setChecked(True)
        self.chk_quad.stateChanged.connect(self.update_plots)

        self.chk_ln = QCheckBox()
        self.chk_ln.setChecked(True)
        self.chk_ln.stateChanged.connect(self.update_plots)

        self.chk_approx = QCheckBox()
        self.chk_approx.setChecked(True)
        self.chk_approx.stateChanged.connect(self.update_plots)

        self.chk_cut_line = QCheckBox()
        self.chk_cut_line.setChecked(True)
        self.chk_cut_line.stateChanged.connect(self.update_plots)
        
        # Checkbox for auxiliary lines
        self.chk_aux_lines = QCheckBox()
        self.chk_aux_lines.setChecked(True)
        self.chk_aux_lines.stateChanged.connect(self.update_plots)

        grid_opts = QGridLayout()
        grid_opts.setContentsMargins(0,0,0,0)
        grid_opts.addWidget(self.chk_quad, 0, 0)
        grid_opts.addWidget(self.chk_ln, 0, 1)
        grid_opts.addWidget(self.chk_approx, 1, 0)
        grid_opts.addWidget(self.chk_cut_line, 1, 1)
        grid_opts.addWidget(self.chk_aux_lines, 2, 0, 1, 2)
        l2.addLayout(grid_opts)

        # Auto Range Sliders
        self.lbl_rng = QLabel()
        self.sli_approx = RangeSlider(Qt.Horizontal)
        self.sli_approx.setRange(0, 100)
        self.sli_approx.setLow(70)
        self.sli_approx.setHigh(100)
        self.sli_approx.rangeChanged.connect(self.ui_param_changed)
        l2.addWidget(self.lbl_rng)
        l2.addWidget(self.sli_approx)

        # Auto/Center Buttons
        h_auto = QHBoxLayout()
        self.bt_auto = QPushButton()
        self.bt_cy = QPushButton()
        self.bt_auto.clicked.connect(self.auto_align)
        self.bt_cy.clicked.connect(self.auto_center_y)
        h_auto.addWidget(self.bt_auto)
        h_auto.addWidget(self.bt_cy)
        l2.addLayout(h_auto)

        # Manual/Delete Buttons
        h_man = QHBoxLayout()
        self.bt_man = QPushButton()
        self.bt_del = QPushButton()
        self.bt_man.setCheckable(True)
        self.bt_man.clicked.connect(self.tog_man)
        self.bt_del.setCheckable(True)
        self.bt_del.clicked.connect(self.tog_del)
        h_man.addWidget(self.bt_man)
        h_man.addWidget(self.bt_del)
        l2.addLayout(h_man)

        # Cutoff and Smooth Sliders
        self.lbl_cut = QLabel()
        self.sli_cutoff = QSlider(Qt.Horizontal)
        self.sli_cutoff.setRange(5, 100)
        self.sli_cutoff.setValue(100)
        self.sli_cutoff.valueChanged.connect(self.ui_param_changed)
        l2.addWidget(self.lbl_cut)
        l2.addWidget(self.sli_cutoff)

        self.lbl_smooth = QLabel()
        self.sli_smooth = QSlider(Qt.Horizontal)
        self.sli_smooth.setRange(0, 100)
        self.sli_smooth.setValue(10)
        self.sli_smooth.valueChanged.connect(self.ui_param_changed)
        l2.addWidget(self.lbl_smooth)
        l2.addWidget(self.sli_smooth)

        # left_layout.addWidget(self.gb1)
        left_layout.addWidget(self.gb2)
        return left_widget

    def setup_center_panel(self):
        mid = QWidget()
        mid.setMaximumWidth(270)
        mlay = QHBoxLayout(mid)

        def create_slider_col(lbl_w, lbl_sens, sb, sl, mult_sl, slot_type, slot_slide, slot_mult):
            fr = QFrame()
            fl = QVBoxLayout(fr)
            fl.setContentsMargins(2, 2, 2, 2)
            fl.addWidget(lbl_w, 0, Qt.AlignCenter)
            sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
            sb.editingFinished.connect(slot_type)
            fl.addWidget(sb)
            sl.setRange(-10000, 10000)
            sl.valueChanged.connect(slot_slide)
            sl.sliderPressed.connect(self.sl_press)
            sl.sliderReleased.connect(self.sl_release)
            fl.addWidget(sl, 1, Qt.AlignHCenter)
            fl.addWidget(lbl_sens, 0, Qt.AlignCenter)
            mult_sl.setRange(1, 100)
            mult_sl.setValue(50)
            mult_sl.valueChanged.connect(slot_mult)
            fl.addWidget(mult_sl)
            return fr

        self.lbl_tit_s = QLabel()
        self.lbl_sens_s = QLabel("Sens.")
        self.sb_slope = ScientificDoubleSpinBox()
        self.vs_slope = QSlider(Qt.Vertical)
        self.hs_mult_s = QSlider(Qt.Horizontal)

        self.lbl_tit_d = QLabel()
        self.lbl_sens_d = QLabel("Sens.")
        self.sb_drift = ScientificDoubleSpinBox()
        self.vs_drift = QSlider(Qt.Vertical)
        self.hs_mult_d = QSlider(Qt.Horizontal)

        self.lbl_tit_y = QLabel()
        self.lbl_sens_y = QLabel("Sens.")
        self.sb_y = ScientificDoubleSpinBox()
        self.vs_y = QSlider(Qt.Vertical)
        self.hs_mult_y = QSlider(Qt.Horizontal)

        mlay.addWidget(create_slider_col(
            self.lbl_tit_s, self.lbl_sens_s, self.sb_slope, self.vs_slope, self.hs_mult_s,
            self.on_slope_typed, self.manual_slope_slide, self.upd_mult_slope
        ))
        mlay.addWidget(create_slider_col(
            self.lbl_tit_d, self.lbl_sens_d, self.sb_drift, self.vs_drift, self.hs_mult_d,
            self.on_drift_typed, self.manual_drift_slide, self.upd_mult_drift
        ))
        mlay.addWidget(create_slider_col(
            self.lbl_tit_y, self.lbl_sens_y, self.sb_y, self.vs_y, self.hs_mult_y,
            self.on_y_typed, self.manual_y_slide, self.upd_mult_y
        ))
        return mid

    def setup_right_panel(self):
        right = QWidget()
        r_lay = QVBoxLayout(right)

        # Toolbar
        h_tool_box = QHBoxLayout()
        self.fig = Figure()
        self.can = FigureCanvas(self.fig)
        self.can.mpl_connect('button_press_event', self.on_clk) 
        self.ax1 = self.fig.add_subplot(121)
        self.ax2 = self.fig.add_subplot(122)
        self.fig.subplots_adjust(left=0.08, right=0.98, top=0.95, bottom=0.15, wspace=0.42)
        
        self.tool = NavigationToolbar(self.can, self)
        h_tool_box.addWidget(self.tool)
        h_tool_box.addStretch()

        self.bt_reset = QPushButton()
        self.bt_reset.clicked.connect(self.reset_view_and_recalc)
        h_tool_box.addWidget(self.bt_reset)
        
        # Save Plot Button
        self.bt_save_plot = QPushButton()
        self.bt_save_plot.clicked.connect(self.save_plot)
        h_tool_box.addWidget(self.bt_save_plot)

        h_tool_box.addSpacing(20)
        self.bt_lang_ru = QPushButton("ru")
        self.bt_lang_ru.setFixedWidth(30)
        self.bt_lang_ru.clicked.connect(lambda: self.set_lang('ru'))

        self.bt_lang_us = QPushButton("en")
        self.bt_lang_us.setFixedWidth(30)
        self.bt_lang_us.clicked.connect(lambda: self.set_lang('en'))

        self.bt_help = QPushButton("?")
        self.bt_lang_us.setFixedWidth(30)
        self.bt_help.clicked.connect(self.show_help)

        h_tool_box.addWidget(self.bt_lang_ru)
        h_tool_box.addWidget(self.bt_lang_us)
        h_tool_box.addSpacing(5)
        h_tool_box.addWidget(self.bt_help)

        r_lay.addLayout(h_tool_box)
        r_lay.addWidget(self.can)

        # Hc Sliders
        hc_box = QHBoxLayout()
        self.sb_hc_l = QDoubleSpinBox()
        self.sb_hc_l.setRange(-1e9, 0)
        self.sb_hc_l.setDecimals(1)
        self.sb_hc_l.setFixedWidth(80)

        self.sb_hc_r = QDoubleSpinBox()
        self.sb_hc_r.setRange(0, 1e9)
        self.sb_hc_r.setDecimals(1)
        self.sb_hc_r.setFixedWidth(80)

        self.sl_hc = RangeSlider(Qt.Horizontal)
        self.sl_hc.setRange(-1000, 1000)

        self.sb_hc_l.editingFinished.connect(self.on_hc_spin_edit)
        self.sb_hc_r.editingFinished.connect(self.on_hc_spin_edit)
        self.sl_hc.rangeChanged.connect(self.on_hc_slider_move)

        hc_box.addWidget(QLabel("Hc Left:"))
        hc_box.addWidget(self.sb_hc_l)
        hc_box.addWidget(self.sl_hc, 1)
        hc_box.addWidget(QLabel("Hc Right:"))
        hc_box.addWidget(self.sb_hc_r)
        r_lay.addLayout(hc_box)

        return right

    def setup_bottom_panel(self):
        bot = QWidget()
        bl = QVBoxLayout(bot)
        bl.setSpacing(5)

        # Row 1: Axis selection
        row1 = QHBoxLayout()
        self.lbl_corr = QLabel()
        self.lbl_corr.setStyleSheet("font-weight: bold")
        self.lbl_yax = QLabel("Y-Axis:")
        self.rb_m = QRadioButton("m")
        self.rb_M = QRadioButton("M")
        self.rb_arb = QRadioButton("arb.")
        self.rb_m.setChecked(True)

        g_ax = QButtonGroup(self)
        g_ax.addButton(self.rb_m)
        g_ax.addButton(self.rb_M)
        g_ax.addButton(self.rb_arb)
        self.rb_m.toggled.connect(lambda: self.recalc(True, True))
        self.rb_M.toggled.connect(lambda: self.recalc(True, True))
        self.rb_arb.toggled.connect(lambda: self.recalc(True, True))

        row1.addWidget(self.lbl_corr)
        row1.addSpacing(10)
        row1.addWidget(self.lbl_yax)
        row1.addWidget(self.rb_m)
        row1.addWidget(self.rb_M)
        row1.addWidget(self.rb_arb)
        row1.addStretch()

        self.bt_exp_loops = QPushButton()
        self.bt_exp_loops.clicked.connect(self.export_processed_loops)
        row1.addWidget(self.bt_exp_loops)

        # Row 2: Parameters
        row2 = QHBoxLayout()
        self.lbl_par = QLabel()
        self.lbl_par.setStyleSheet("font-weight: bold")
        row2.addWidget(self.lbl_par)
        row2.addSpacing(10)

        row2.addWidget(QLabel("Meas system:"))
        self.rb_cgs = QRadioButton("СГС")
        self.rb_cgs.setChecked(True)
        self.rb_si = QRadioButton("СИ")
        g_sys = QButtonGroup(self)
        g_sys.addButton(self.rb_cgs)
        g_sys.addButton(self.rb_si)
        self.rb_cgs.toggled.connect(lambda: self.recalc(True))
        row2.addWidget(self.rb_cgs)
        row2.addWidget(self.rb_si)

        row2.addSpacing(10)
        row2.addWidget(QLabel("Format:"))
        self.rb_std = QRadioButton("decimal")
        self.rb_std.setChecked(True)
        self.rb_sci = QRadioButton("scientific")
        g_fmt = QButtonGroup(self)
        g_fmt.addButton(self.rb_std)
        g_fmt.addButton(self.rb_sci)
        self.rb_std.toggled.connect(lambda: self.recalc(True))
        row2.addWidget(self.rb_std)
        row2.addWidget(self.rb_sci)

        row2.addSpacing(10)
        self.cb_S = QComboBox()
        self.cb_S.addItems(["mm²", "cm²", "m²"])
        self.cb_h = QComboBox()
        self.cb_h.addItems(["Å", "nm", "μm", "mm", "cm"])
        self.cb_h.setCurrentIndex(1)
        self.cb_V = QComboBox()
        self.cb_V.addItems(["nm³", "cm³", "m³"])
        self.cb_V.setCurrentIndex(1)
        for c in [self.cb_S, self.cb_h, self.cb_V]:
            c.currentIndexChanged.connect(lambda: self.recalc(True))

        row2.addWidget(QLabel("S:"))
        row2.addWidget(self.cb_S)
        row2.addWidget(QLabel("h:"))
        row2.addWidget(self.cb_h)
        row2.addWidget(QLabel("V:"))
        row2.addWidget(self.cb_V)

        row2.addSpacing(10)
        self.bt_sort = QPushButton()
        self.bt_sort.clicked.connect(self.sort_loops)
        row2.addWidget(self.bt_sort)

        row2.addStretch()
        self.bt_exp1 = QPushButton()
        self.bt_exp1.clicked.connect(lambda: self.export(self.t1))
        row2.addWidget(self.bt_exp1)

        # Main Table
        self.t1 = CopyTableWidget()
        self.t1.setColumnCount(15)
        self.t1.itemChanged.connect(self.t1_edit)
        self.t1.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.t1.setColumnWidth(0, 400)
        for i in range(1, 15):
             self.t1.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        self.t1.verticalHeader().setDefaultSectionSize(25)
        
        # --- ИЗМЕНЕНИЕ: Скрытие столбцов S_box (12), S_under (13), S_above (14) ---
        self.t1.hideColumn(12) # Скрытие столбца S_box
        self.t1.hideColumn(13) # Скрытие столбца S_under
        self.t1.hideColumn(14) # Скрытие столбца S_above
        # --------------------------------------------------------------------------

        # Row 3: Anisotropy
        row3 = QHBoxLayout()
        self.lbl_ani = QLabel()
        self.lbl_ani.setStyleSheet("font-weight: bold")
        row3.addWidget(self.lbl_ani)
        row3.addStretch()

        self.bt_exp2 = QPushButton()
        self.bt_exp2.clicked.connect(lambda: self.export(self.t2))
        row3.addWidget(self.bt_exp2)

        self.t2 = CopyTableWidget()
        self.t2.setColumnCount(4)
        self.t2.setMaximumHeight(100)
        self.t2.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.t2.verticalHeader().setDefaultSectionSize(22)

        bl.addLayout(row1)
        bl.addLayout(row2)
        bl.addWidget(self.t1)
        bl.addLayout(row3)
        bl.addWidget(self.t2)
        return bot

    def set_lang(self, l):
        self.cur_lang = l
        self.retranslate_ui()

    def retranslate_ui(self):
        # self.gb1.setTitle(self.tr_txt('load_box'))
        self.bt_load.setText(self.tr_txt('btn_load'))
        # self.gb2.setTitle(self.tr_txt('ctrl_box'))
        self.chk_all.setText(self.tr_txt('show_all'))
        self.bt_lock.setText(self.tr_txt('lock_sel'))
        self.chk_apply_all.setText(self.tr_txt('apply_all'))
        self.chk_quad.setText(self.tr_txt('show_avg'))
        self.chk_ln.setText(self.tr_txt('show_ln'))
        self.chk_approx.setText(self.tr_txt('show_rng'))
        self.chk_cut_line.setText(self.tr_txt('show_cut'))
        self.chk_aux_lines.setText(self.tr_txt('show_aux'))
        self.lbl_rng.setText(self.tr_txt('rng_lbl'))
        self.bt_auto.setText(self.tr_txt('btn_auto'))
        self.bt_cy.setText(self.tr_txt('btn_cy'))
        self.bt_man.setText(self.tr_txt('btn_man'))
        self.bt_del.setText(self.tr_txt('btn_del'))
        self.lbl_cut.setText(self.tr_txt('cut_lbl'))
        self.lbl_smooth.setText(self.tr_txt('smooth_lbl'))
        self.lbl_tit_s.setText(self.tr_txt('slope_tit'))
        self.lbl_sens_s.setText(self.tr_txt('sens'))
        self.lbl_tit_d.setText(self.tr_txt('drift_tit'))
        self.lbl_sens_d.setText(self.tr_txt('sens'))
        self.lbl_tit_y.setText(self.tr_txt('yshift_tit'))
        self.lbl_sens_y.setText(self.tr_txt('sens'))
        self.bt_reset.setText(self.tr_txt('reset_view'))
        self.bt_save_plot.setText(self.tr_txt('save_plot'))
        self.lbl_corr.setText(self.tr_txt('corr_lbl'))
        self.lbl_par.setText(self.tr_txt('par_lbl'))
        self.lbl_ani.setText(self.tr_txt('ani_lbl'))
        self.bt_exp_loops.setText(self.tr_txt('btn_exp'))
        self.bt_exp1.setText(self.tr_txt('btn_exp'))
        self.bt_exp2.setText(self.tr_txt('btn_exp'))
        self.bt_sort.setText(self.tr_txt('btn_sort'))

        self.rb_cgs.setText("СГС" if self.cur_lang == 'ru' else "CGS")
        self.rb_si.setText("СИ" if self.cur_lang == 'ru' else "SI")
        self.update_tbl_headers()

    # --- LOGIC METHODS ---
    def sort_loops(self):
        self.sort_state = not self.sort_state
        if self.sort_state:
            # Sort by Loop Type (IP first, then OOP, then unknown) and then by filename
            def sk(l):
                type_score = 0 if l.loop_type == 'ip' else (1 if l.loop_type == 'oop' else 2)
                return (type_score, l.filename.lower())
            self.loops.sort(key=sk)
        else:
            self.loops.sort(key=lambda x: x.orig_idx)
            
        self.syncing_ui = True
        self.tree.clear()
        for l in self.loops:
            self.add_tree_item(l)
        self.syncing_ui = False
        self.update_target_selection_in_ui()
        self.recalc(True) 

    def update_hc_slider_range(self, l):
        if not l or l.max_field == 0: return
        mx = int(l.max_field)
        self.sl_hc.blockSignals(True)
        self.sl_hc.setRange(-mx, mx) 
        self.sl_hc.setLow(int(l.Hc_left_val if l.manual_hc_active else -l.Hc_left))
        self.sl_hc.setHigh(int(l.Hc_right_val if l.manual_hc_active else l.Hc_right))
        self.sl_hc.blockSignals(False)

    def on_hc_slider_move(self, low, high):
        l = self.get_current_target()
        if not l: return
        self.syncing_ui = True
        l.manual_hc_active = True 
        l.Hc_left_val = low
        l.Hc_right_val = high
        self.sb_hc_l.setValue(low)
        self.sb_hc_r.setValue(high)
        self.syncing_ui = False
        self.recalc(True)

    def on_hc_spin_edit(self):
        l = self.get_current_target()
        if not l or self.syncing_ui: return
        l.manual_hc_active = True
        l.Hc_left_val = self.sb_hc_l.value()
        l.Hc_right_val = self.sb_hc_r.value()
        self.update_hc_slider_range(l)
        self.recalc(True)

    def make_centered_checkbox(self, checked, slot):
        w = QWidget()
        l = QHBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setAlignment(Qt.AlignCenter)
        cb = QCheckBox()
        cb.setChecked(checked)
        cb.clicked.connect(slot)
        l.addWidget(cb)
        return w, cb

    def make_centered_radio(self, checked, slot):
        w = QWidget()
        l = QHBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setAlignment(Qt.AlignCenter)
        rb = QRadioButton()
        rb.setChecked(checked)
        rb.clicked.connect(slot)
        l.addWidget(rb)
        return w, rb

    def add_tree_item(self, l):
        it = QTreeWidgetItem(self.tree)
        # Display type hint in filename column or use color to distinguish?
        # Let's append type to filename in Tree for clarity
        disp_name = f"[{l.loop_type.upper()}] {l.filename}"
        it.setText(3, disp_name)
        it.setForeground(3, QBrush(QColor(self.colors[l.color_idx % len(self.colors)])))
        it.setData(0, Qt.UserRole, l)
        
        w_v, cb_v = self.make_centered_checkbox(l.visible, lambda: self.on_vis_changed(l, cb_v))
        self.tree.setItemWidget(it, 0, w_v)
        
        w_l, cb_l = self.make_centered_checkbox(l.locked, lambda: self.on_lock_changed(l, cb_l))
        self.tree.setItemWidget(it, 1, w_l)
        
        is_target = (l == self.current_target_loop)
        w_t, rb_t = self.make_centered_radio(is_target, lambda: self.on_target_radio_clicked(l))
        self.tree.setItemWidget(it, 2, w_t)

    def on_vis_changed(self, l, cb):
        l.visible = cb.isChecked()
        self.recalc(True)

    def on_lock_changed(self, l, cb):
        l.locked = cb.isChecked()
        self.recalc(True)

    def on_target_radio_clicked(self, l):
        self.current_target_loop = l
        self.update_target_selection_in_ui()
        self.target_changed()

    def update_target_selection_in_ui(self):
        self.syncing_ui = True
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            l = it.data(0, Qt.UserRole)
            w = self.tree.itemWidget(it, 2)
            if w:
                rb = w.findChild(QRadioButton)
                if rb:
                    rb.setChecked(l == self.current_target_loop)
        self.syncing_ui = False

    def load_files(self):
        fs, _ = QFileDialog.getOpenFileNames(self, "Files", "", "(*.txt *.csv *.dat)")
        if not fs: return
        existing_paths = set(l.filepath for l in self.loops)
        fs.sort()
        added_count = 0
        current_total = len(self.loops)

        for i, f in enumerate(fs):
            if f in existing_paths: continue 
            new_idx = current_total + i
            l = LoopData(f, 'unknown', new_idx, new_idx)
            l.load()
            if l.df is not None:
                self.loops.append(l)
                if self.current_target_loop is None:
                    self.current_target_loop = l
                self.add_tree_item(l)
                added_count += 1
        
        if added_count > 0:
            self.update_target_selection_in_ui()
            self.target_changed()
            self.recalc(True, True)

    def assign_colors_by_tags(self):
        for i, l in enumerate(self.loops):
            l.color_idx = i // 2

    def sync_tree_colors(self):
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            l = item.data(0, Qt.UserRole)
            if l:
                col = QColor(self.colors[l.color_idx % len(self.colors)])
                item.setForeground(3, QBrush(col))

    def recalc(self, table=False, reset_view=False):
        if reset_view: 
             self.ax1_lims = None
             self.ax2_lims = None
             self.force_reset = True
        
        self.assign_colors_by_tags()
        self.sync_tree_colors()

        S_u = self.cb_S.currentText()
        h_u = self.cb_h.currentText()

        for l in self.loops:
            if l.df is None: continue
            H = l.df['Field(Oe)'].values
            m = l.get_m_corr()
            
            l.H_integ_limit = l.max_field * (l.param_cutoff / 100.0)
            s = l.param_smooth / 5.0
            
            idx_mx, idx_mn = np.argmax(H), np.argmin(H)
            if idx_mx < idx_mn:
                bd = np.arange(idx_mx, idx_mn + 1)
                ba = np.concatenate((np.arange(idx_mn, len(H)), np.arange(0, idx_mx + 1)))
            else:
                ba = np.arange(idx_mn, idx_mx + 1)
                bd = np.concatenate((np.arange(idx_mx, len(H)), np.arange(0, idx_mn + 1)))

            if len(bd) > 2 and len(ba) > 2:
                Hd, Md = H[bd], m[bd]
                Ha_vals, Ma = H[ba], m[ba]

                com_H = np.linspace(max(min(Hd), min(Ha_vals)), min(max(Hd), max(Ha_vals)), 500)
                sorted_Hd_idx = np.argsort(Hd)
                sorted_Ha_idx = np.argsort(Ha_vals)
                md_int = np.interp(com_H, Hd[sorted_Hd_idx], Md[sorted_Hd_idx])
                ma_int = np.interp(com_H, Ha_vals[sorted_Ha_idx], Ma[sorted_Ha_idx])

                M_av = (md_int + ma_int) / 2
                if s > 0:
                    M_av = gaussian_filter1d(M_av, s)
                
                l.avg_full_x = com_H
                l.avg_full_y = M_av

                if com_H[0] < com_H[-1]:
                    l.mr = abs(np.interp(0, com_H, M_av))
                else:
                    l.mr = abs(np.interp(0, np.flip(com_H), np.flip(M_av)))
                
                idx_t = np.argmin(np.abs(com_H - l.H_integ_limit))
                l.ms = abs(l.avg_full_y[idx_t]) if len(com_H) > idx_t and com_H[idx_t] >= 0 else np.max(np.abs(m))
            else: 
                l.avg_full_x = None
                l.ms = np.max(np.abs(m))
                l.mr = 0.0

            if l.ms == 0: l.ms = 1e-12
            vol = l.get_volume_cm3(S_u, h_u)
            l.Ms = l.ms / vol if vol > 1e-15 else 0

            # Hc calculation
            c = []
            for i in range(len(m) - 1):
                if np.sign(m[i]) != np.sign(m[i+1]) and (m[i+1] - m[i]) != 0:
                    c.append(H[i] - m[i] * (H[i+1] - H[i]) / (m[i+1] - m[i]))
            n = [x for x in c if x < 0]
            p = [x for x in c if x > 0]
            l.Hc_left = abs(np.mean(n)) if n else 0
            l.Hc_right = abs(np.mean(p)) if p else 0

            if not l.manual_hc_active:
                l.Hc_left_val = -l.Hc_left
                l.Hc_right_val = l.Hc_right

            if l.avg_full_x is not None:
                msk = (l.avg_full_x >= 0) & (l.avg_full_x <= l.H_integ_limit)
                xi, yi = l.avg_full_x[msk], l.avg_full_y[msk]
                if len(xi) > 2:
                    l.S_under = trapz(yi, xi)
                    l.S_box = l.ms * xi[-1]
                    l.S_above = l.S_box - l.S_under
                    l.Ha = (2.0 * l.S_above / l.ms)
                else:
                    l.Ha = 0

        cur = self.get_current_target()
        if cur and not self.syncing_ui:
             self.syncing_ui = True
             self.update_hc_slider_range(cur)
             self.sb_hc_l.setValue(cur.Hc_left_val)
             self.sb_hc_r.setValue(cur.Hc_right_val)
             self.syncing_ui = False

        if table: self.upd_tbl()
        self.update_plots()
        self.force_reset = False

    def get_yaxis_factor(self, l):
        is_si = self.rb_si.isChecked()
        is_M = self.rb_M.isChecked()
        is_arb = self.rb_arb.isChecked()
        vol_u = self.cb_V.currentText()
        
        if is_arb:
            return (1.0 / l.ms) if l.ms != 0 else 1.0
        if is_M:
             v = l.get_volume_cm3(self.cb_S.currentText(), self.cb_h.currentText())
             if v <= 0: return 1.0
             v_target = v
             if not is_si:
                  if vol_u == "nm³": v_target = v * 1e21
                  elif vol_u == "m³": v_target = v * 1e-6
                  return 1.0 / v_target
             else:
                 return 1e-3 / (v * 1e-6)
        else:
            return 1e-3 if is_si else 1.0

    def update_plots(self):
        if not self.force_reset:
            try:
                if self.ax1.get_navigate():
                   lx, ly = self.ax1.get_xlim(), self.ax1.get_ylim()
                   if not (lx == (0, 1) and ly == (0, 1)): self.ax1_lims = (lx, ly)
                if self.ax2.get_navigate():
                   lx, ly = self.ax2.get_xlim(), self.ax2.get_ylim()
                   if not (lx == (0, 1) and ly == (0, 1)): self.ax2_lims = (lx, ly)
            except: pass
        else:
            self.ax1_lims = None
            self.ax2_lims = None

        self.ax1.clear()
        self.ax2.clear()
        
        # Set Titles for Ax1 (IP) and Ax2 (OOP/PP)
        self.ax1.set_title("In-Plane (IP)", fontsize=10, color='gray')
        self.ax2.set_title("Out-of-Plane (PP)", fontsize=10, color='gray')

        is_si = self.rb_si.isChecked()
        fH = 79.577 if is_si else 1.0
        ux = "H (A/m)" if is_si else "H (Oe)"

        is_M = self.rb_M.isChecked()
        is_arb = self.rb_arb.isChecked()
        vol_u = self.cb_V.currentText()
        if is_arb:
            uy = "M (arb.)"
        elif is_M:
            uy = f"M ({'A/m' if is_si else 'emu/' + vol_u})"
        else:
            uy = f"m ({'Am²' if is_si else 'emu'})"

        targs = [l for l in self.loops if l.visible and l.df is not None]
        for l in targs:
            # Automatic distribution: IP to ax1, OOP to ax2
            # Fallback for unknown: if tag2 field is used and matches, use old logic, else default to ax1
            if l.loop_type == 'ip':
                ax = self.ax1
            elif l.loop_type == 'oop':
                ax = self.ax2
            else:
                # Fallback: check manual tags if user typed something
                if self.tag2.text() and self.tag2.text().lower() in l.filename.lower():
                    ax = self.ax2
                else:
                    ax = self.ax1 # Default to Left
            
            col = self.colors[l.color_idx % 10]
            X = l.df['Field(Oe)'].values * fH
            m_c = l.get_m_corr()
            fY = self.get_yaxis_factor(l)
            Y = m_c * fY
            
            ax.plot(X, Y, c=col, lw=1.5)
            
            if self.chk_aux_lines.isChecked():
                if self.chk_quad.isChecked() and l.avg_full_x is not None:
                    qx = l.avg_full_x * fH
                    qy = l.avg_full_y * fY
                    ax.plot(qx, qy, c='k', lw=1, ls='--')

                if self.chk_ln.isChecked():
                    hcl = abs(l.Hc_left_val) * fH
                    hcr = abs(l.Hc_right_val) * fH
                    ax.axvline(-hcl, c='m' if l.manual_hc_active else col, ls=':', alpha=0.6)
                    ax.axvline(hcr, c='m' if l.manual_hc_active else col, ls=':', alpha=0.6)
                    y_ms = l.ms * fY
                    ax.axhline(y_ms, c=col, ls='--', alpha=0.3)
                    ax.axhline(-y_ms, c=col, ls='--', alpha=0.3)

                if self.chk_approx.isChecked():
                    lim = l.max_field * fH
                    ax.axvline(lim * l.param_approx_l / 100.0, c=col, lw=1, alpha=0.2)
                    ax.axvline(lim * l.param_approx_h / 100.0, c=col, lw=1, alpha=0.2)
                    ax.axvline(-lim * l.param_approx_l / 100.0, c=col, lw=1, alpha=0.2)
                    ax.axvline(-lim * l.param_approx_h / 100.0, c=col, lw=1, alpha=0.2)

                if self.chk_cut_line.isChecked() and l.H_integ_limit > 0:
                    cut = l.H_integ_limit * fH
                    ax.axvline(cut, c='r', ls='-.', lw=1.5, alpha=0.5)

        for ax in [self.ax1, self.ax2]: 
            ax.set_xlabel(ux)
            ax.set_ylabel(uy)
            ax.tick_params(direction='in')
            ax.grid(True, alpha=0.3)
            ax.axhline(0, c='k')
            ax.axvline(0, c='k')

        if self.ax1_lims:
            self.ax1.set_xlim(self.ax1_lims[0])
            self.ax1.set_ylim(self.ax1_lims[1])
        if self.ax2_lims:
            self.ax2.set_xlim(self.ax2_lims[0])
            self.ax2.set_ylim(self.ax2_lims[1])
            
        self.ax1.ticklabel_format(axis='y', style='sci', scilimits=(0, 0))
        self.ax2.ticklabel_format(axis='y', style='sci', scilimits=(0, 0))
            

        self.can.draw()

    def update_tbl_headers(self):
        si = self.rb_si.isChecked()
        uH = "A/m" if si else "Oe"
        um = "Am²" if si else "emu"
        vu = self.cb_V.currentText()
        uM = "A/m" if si else f"emu/{vu}"
        uE = f"J/{vu}" if si else f"erg/{vu}"

        h1 = [
            "File", "S", "h", f"V ({vu})", 
            f"Hc_L ({uH})", f"Hc_R ({uH})", f"Hc ({uH})",
            f"ms ({um})", f"mr ({um})", f"Ms ({uM})", f"Mr ({uM})", 
            f"Ha ({uH})", "S_box", "S_und", "S_abv"
        ]
        self.t1.setHorizontalHeaderLabels(h1)
        self.t2.setHorizontalHeaderLabels(["Pair", f"Heff ({uH})", f"Ku ({uE})", f"Keff ({uE})"])

    def upd_tbl(self):
        self.update_tbl_headers()
        vis = [l for l in self.loops if l.visible]
        self.t1.blockSignals(True)
        self.t1.setRowCount(len(vis))
        
        si = self.rb_si.isChecked()
        kH = 79.577 if si else 1.0

        for i, l in enumerate(vis):
            fn = ("[🔒] " if l.locked else "") + l.filename
            self.t1.setItem(i, 0, QTableWidgetItem(fn))
            self.t1.item(i, 0).setForeground(QBrush(QColor(self.colors[l.color_idx % 10])))
            
            self.t1.setItem(i, 1, QTableWidgetItem(str(l.area_val)))
            self.t1.setItem(i, 2, QTableWidgetItem(str(l.thick_val)))
            
            v_cm3 = l.get_volume_cm3(self.cb_S.currentText(), self.cb_h.currentText())
            vu = self.cb_V.currentText()
            v_disp = v_cm3
            if vu == "nm³": v_disp *= 1e21
            elif vu == "m³": v_disp *= 1e-6
            self.t1.setItem(i, 3, QTableWidgetItem(self.nm(v_disp)))

            hcl = abs(l.Hc_left_val)
            hcr = abs(l.Hc_right_val)
            hca = (hcl + hcr) / 2
            
            ms_d = l.ms
            mr_d = l.mr
            if si:
                ms_d *= 1e-3
                mr_d *= 1e-3
            
            if si:
               Ms_d = ms_d / (v_cm3 * 1e-6) if v_cm3 > 1e-15 else 0
               Mr_d = mr_d / (v_cm3 * 1e-6) if v_cm3 > 1e-15 else 0
            else:
               Ms_d = l.ms / v_disp if v_disp > 1e-25 else 0
               Mr_d = l.mr / v_disp if v_disp > 1e-25 else 0
            
            vals = [hcl * kH, hcr * kH, hca * kH, ms_d, mr_d, Ms_d, Mr_d, l.Ha * kH, l.S_box, l.S_under, l.S_above]
            for j, v in enumerate(vals):
                self.t1.setItem(i, 4 + j, QTableWidgetItem(self.nm(v)))
            
            bg = QBrush(QColor(245, 245, 245)) if l.locked else QBrush(QColor(255, 255, 255))
            for c in range(15):
                it = self.t1.item(i, c)
                if it: 
                    it.setBackground(bg)
                    if l.locked and c in [1, 2]:
                        it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        self.t1.blockSignals(False)

        # Calculate Pairs - Now based on Detected Loop Type
        g1 = [l for l in self.loops if l.visible and (l.loop_type == 'oop' or (self.tag2.text() and self.tag2.text().lower() in l.filename.lower()))]
        g2 = [l for l in self.loops if l.visible and (l.loop_type == 'ip' or (self.tag1.text() and self.tag1.text().lower() in l.filename.lower()))]
        
        self.t2.setRowCount(0)
        
        mu0 = 4 * np.pi * 1e-7 if si else 1.0

        for i in range(min(len(g1), len(g2))):
            pp, ip = g1[i], g2[i]
            Heff = (ip.Ha - pp.Ha) * kH
            
            v_pp = pp.get_volume_cm3(self.cb_S.currentText(), self.cb_h.currentText())
            Ms_pp_cgs = pp.ms / v_pp if v_pp > 0 else 0
            
            if si:
                 Ms_si = Ms_pp_cgs * 1000
                 Hk_si = (ip.Ha - pp.Ha) * 79.577
                 Ku = 0.5 * mu0 * Ms_si * Hk_si
                 Keff = Ku - 0.5 * mu0 * Ms_si**2
                 vol_u = self.cb_V.currentText()
                 if vol_u == "cm³":
                     Ku /= 1e6
                     Keff /= 1e6
                 elif vol_u == "nm³":
                     Ku /= 1e27
                     Keff /= 1e27
            else:
                 Hk_oe = ip.Ha - pp.Ha
                 Ku = 0.5 * Ms_pp_cgs * Hk_oe
                 Keff = Ku - 2 * np.pi * Ms_pp_cgs**2
                 vol_u = self.cb_V.currentText()
                 if vol_u == "m³":
                     Ku *= 1e6
                     Keff *= 1e6
                 elif vol_u == "nm³":
                     Ku *= 1e-21
                     Keff *= 1e-21
            
            r = self.t2.rowCount()
            self.t2.insertRow(r)
            self.t2.setItem(r, 0, QTableWidgetItem(f"{pp.filename[:6]}|{ip.filename[:6]}"))
            self.t2.setItem(r, 1, QTableWidgetItem(self.nm(Heff)))
            self.t2.setItem(r, 2, QTableWidgetItem(self.nm(Ku)))
            self.t2.setItem(r, 3, QTableWidgetItem(self.nm(Keff)))

    def show_help(self):
        d = QDialog(self)
        d.setWindowTitle(self.tr_txt('help_tit'))
        d.resize(600, 400)
        l = QVBoxLayout(d)
        t = QTextEdit()
        t.setReadOnly(True)
        txt = """<h3>VSM Master Help (v7.9)</h3>
        <ul>
        <li><b>Recognition:</b> Filenames with 'IP', 'inplane' -> Left Graph. 'PP', 'OOP', 'outofplane' -> Right Graph.</li>
        <li><b>Manual Slope:</b> Click 'Manual', then click 2 points on graph to adjust slope.</li>
        <li><b>Del Pts:</b> Click 'Del Pts', then click on graph point to remove it.</li>
        <li><b>Zoom:</b> Auto-zoom updates only on file load. Manual zoom is preserved until 'Reset View'.</li>
        <li><b>Auxiliary Lines:</b> Toggle check box to hide/show analysis lines (average, cutoff, etc).</li>
        <li><b>Save Plot:</b> Use the button next to Reset View to save the image as PNG.</li>
        </ul>""" if self.cur_lang == 'en' else """<h3>Справка VSM Master (v7.9)</h3>
        <ul>
        <li><b>Распознавание:</b> Файлы с 'IP', 'inplane' -> Левый график. 'PP', 'OOP', 'outofplane' -> Правый график.</li>
        <li><b>Ручной Наклон:</b> Нажмите 'Ручной', затем кликните 2 точки на графике.</li>
        <li><b>Удаление:</b> Нажмите 'Удалить', затем кликайте по точкам на графике.</li>
        <li><b>Зум:</b> Масштаб сохраняется при переключении галочек. Сброс кнопкой 'Сброс вида'.</li>
        <li><b>Вспом. линии:</b> Чекбокс скрывает/показывает линии анализа.</li>
        <li><b>Сохранить график:</b> Кнопка рядом со сбросом вида сохраняет картинку в PNG.</li>
        </ul>"""
        t.setHtml(txt)
        l.addWidget(t)
        d.exec_()

    def ui_param_changed(self):
        if self.syncing_ui: return
        for l in self.get_affected_loops(): 
            l.param_cutoff = self.sli_cutoff.value()
            l.param_smooth = self.sli_smooth.value()
            l.param_approx_l = self.sli_approx.low()
            l.param_approx_h = self.sli_approx.high()
        self.recalc(True)

    def get_current_target(self):
        return self.current_target_loop

    def target_changed(self):
        l = self.get_current_target()
        if not l or self.syncing_ui: return
        self.syncing_ui = True
        self.sli_approx.setLow(l.param_approx_l)
        self.sli_approx.setHigh(l.param_approx_h)
        self.sli_cutoff.setValue(l.param_cutoff)
        self.sli_smooth.setValue(l.param_smooth)
        
        self.sb_slope.setValue(l.slope_manual)
        self.sb_drift.setValue(l.drift_val)
        self.sb_y.setValue(l.y_shift_manual)
        self.resync_slider_pos("slope", l)
        self.resync_slider_pos("drift", l)
        self.resync_slider_pos("y", l)
        
        self.sb_hc_l.setValue(l.Hc_left_val)
        self.sb_hc_r.setValue(l.Hc_right_val)
        self.update_hc_slider_range(l)
        self.syncing_ui = False

    def sync_combo_from_tree(self):
        pass

    def toggle_all_loops(self):
        s = self.chk_all.isChecked()
        self.syncing_ui = True
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            l = it.data(0, Qt.UserRole)
            if l:
                l.visible = s
                w = self.tree.itemWidget(it, 0)
                if w:
                    cb = w.findChild(QCheckBox)
                    if cb: cb.setChecked(s)
        self.syncing_ui = False
        self.recalc(True)

    def toggle_lock_selected_btn(self):
        self.syncing_ui = True
        for it in self.tree.selectedItems():
            l = it.data(0, Qt.UserRole)
            if l:
                l.locked = not l.locked
                w = self.tree.itemWidget(it, 1)
                if w:
                    cb = w.findChild(QCheckBox)
                    if cb: cb.setChecked(l.locked)
        self.syncing_ui = False
        self.recalc(True)

    def get_affected_loops(self): 
        cur = self.get_current_target()
        if self.chk_apply_all.isChecked():
            return [l for l in self.loops if not l.locked and l.visible]
        else:
            return [cur] if cur and not cur.locked else []

    def rs(self, m, l):
        if not l: return
        k = l.ms_raw * (self.mult_slope if m == "slope" else self.mult_drift if m == "drift" else self.mult_y)
        sl = self.vs_slope if m == "slope" else self.vs_drift if m == "drift" else self.vs_y
        v = l.slope_manual if m == "slope" else l.drift_val if m == "drift" else l.y_shift_manual
        
        if k != 0:
            sl.blockSignals(True)
            sl.setValue(int(v / k))
            sl.blockSignals(False)

    def resync_slider_pos(self, m, l):
        self.rs(m, l)

    def upd_mult_slope(self, v):
        self.mult_slope = 10**(np.log10(1e-6) + (v / 100) * -4)
        self.rs("slope", self.get_current_target())

    def upd_mult_drift(self, v):
        self.mult_drift = 10**(np.log10(1e-3) + (v / 100) * -4)
        self.rs("drift", self.get_current_target())

    def upd_mult_y(self, v):
        self.mult_y = 10**(np.log10(1e-3) + (v / 100) * -4)
        self.rs("y", self.get_current_target())

    def manual_slope_slide(self, v): self.app_sl('slope', v)
    def manual_drift_slide(self, v): self.app_sl('drift', v)
    def manual_y_slide(self, v): self.app_sl('y', v)

    def app_sl(self, m, v):
        if self.syncing_ui: return
        t = self.get_affected_loops()
        k = self.mult_slope if m == "slope" else self.mult_drift if m == "drift" else self.mult_y
        for l in t: 
            val = v * (l.ms_raw * k)
            if m == "slope": l.slope_manual = val
            elif m == "drift": l.drift_val = val
            else: l.y_shift_manual = val
        if t: 
            sb = self.sb_slope if m == "slope" else self.sb_drift if m == "drift" else self.sb_y
            sb.blockSignals(True)
            sb.setValue(t[0].slope_manual if m == "slope" else t[0].drift_val if m == "drift" else t[0].y_shift_manual)
            sb.blockSignals(False)
            self.recalc()

    def on_slope_typed(self): self.app_ty('slope', self.sb_slope.value())
    def on_drift_typed(self): self.app_ty('drift', self.sb_drift.value())
    def on_y_typed(self): self.app_ty('y', self.sb_y.value())

    def app_ty(self, m, v):
        for l in self.get_affected_loops(): 
            if m == "slope": l.slope_manual = v
            elif m == "drift": l.drift_val = v
            else: l.y_shift_manual = v
        self.recalc(True)
        self.rs(m, self.get_current_target())

    def auto_align(self): 
        for l in self.get_affected_loops():
            H = l.df['Field(Oe)'].values
            m = l.df['Moment(emu)'].values
            hm = np.max(np.abs(H))
            mp = (H > hm * l.param_approx_l / 100) & (H < hm * l.param_approx_h / 100)
            mn = (H < -hm * l.param_approx_l / 100) & (H > -hm * l.param_approx_h / 100)
            if sum(mp) > 2 and sum(mn) > 2:
                l.slope_auto = (np.polyfit(H[mp], m[mp], 1)[0] + np.polyfit(H[mn], m[mn], 1)[0]) / 2
                l.slope_manual = 0
        self.recalc(True)

    def auto_center_y(self):
        for l in self.get_affected_loops():
            m = l.get_m_corr() + l.y_offset
            l.y_offset = (np.max(m) + np.min(m)) / 2
            l.y_shift_manual = 0
        self.recalc(True)

    def tog_man(self): self.inter_mode(1)
    def tog_del(self): self.inter_mode(2)

    def inter_mode(self, m):
        self.align_mode = (m == 1 and self.bt_man.isChecked())
        self.delete_mode = (m == 2 and self.bt_del.isChecked())
        if self.align_mode:
            self.bt_del.setChecked(False)
            self.align_points = []
        if self.delete_mode:
            self.bt_man.setChecked(False)
        self.align_target_loop = self.get_current_target()
        if not self.align_target_loop or self.align_target_loop.locked:
            self.align_mode = False
            self.delete_mode = False
            self.bt_man.setChecked(False)
            self.bt_del.setChecked(False)
        QApplication.setOverrideCursor(
            QCursor(Qt.CrossCursor) if (self.align_mode or self.delete_mode) else QCursor(Qt.ArrowCursor)
        )

    def on_clk(self, ev):
        if not self.align_target_loop or ev.inaxes is None: return
        l = self.align_target_loop
        fH = 79.577 if self.rb_si.isChecked() else 1.0
        
        if self.align_mode:
             self.align_points.append((ev.xdata, ev.ydata))
             ev.inaxes.plot(ev.xdata, ev.ydata, 'rx')
             self.can.draw()
             if len(self.align_points) == 2:
                 p1, p2 = self.align_points
                 fY = self.get_yaxis_factor(l) 
                 raw_x1, raw_y1 = p1[0] / fH, p1[1] / fY
                 raw_x2, raw_y2 = p2[0] / fH, p2[1] / fY
                 d_m = raw_y2 - raw_y1
                 d_h = raw_x2 - raw_x1
                 if d_h != 0:
                     l.slope_manual += (d_m / d_h)
                     self.sb_slope.setValue(l.slope_manual)
                     self.resync_slider_pos("slope", l)
                     self.recalc(True)
                 self.inter_mode(0)
                 self.bt_man.setChecked(False)

        elif self.delete_mode:
            disp_H = l.df['Field(Oe)'].values * fH
            idx = np.argmin(np.abs(disp_H - ev.xdata))
            l.df.drop(l.df.index[idx], inplace=True)
            l.df.reset_index(drop=True, inplace=True)
            self.recalc(True)

    def save_plot(self):
        f, _ = QFileDialog.getSaveFileName(self, self.tr_txt('save_plot'), "", "PNG Files (*.png);;All Files (*)")
        if f:
            try:
                self.fig.savefig(f)
                QMessageBox.information(self, "Success", f"Plot saved to {f}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not save plot: {str(e)}")

    def export_processed_loops(self):
        d = QFileDialog.getExistingDirectory(self, "Dir")
        if not d: return
        si = self.rb_si.isChecked()
        vu = self.cb_V.currentText()
        unit_M = "A/m" if si else f"emu/{vu}"
        cnt = 0
        for l in self.loops:
            if l.visible:
                H = l.df['Field(Oe)'].values
                m_corr = l.get_m_corr()
                if l.avg_full_x is not None and len(l.avg_full_x) > 0:
                    m_avg_interp = np.interp(H, l.avg_full_x, l.avg_full_y)
                else:
                    m_avg_interp = np.zeros_like(H)
                
                v_cm3 = l.get_volume_cm3(self.cb_S.currentText(), self.cb_h.currentText())
                v_disp = v_cm3
                if vu == "nm³": v_disp *= 1e21
                elif vu == "m³": v_disp *= 1e-6
                
                if si:
                    factor = (1e-3) / (v_cm3 * 1e-6) if v_cm3 > 1e-25 else 0
                    M_corr = m_corr * factor
                    M_avg = m_avg_interp * factor
                else:
                    div = v_disp if v_disp > 1e-25 else 1.0
                    M_corr = m_corr / div
                    M_avg = m_avg_interp / div

                ms_safe = l.ms if l.ms != 0 else 1.0
                Marb = m_corr / ms_safe
                Marb_avg = m_avg_interp / ms_safe

                N = len(H)
                data = {
                    'H (Oe)': H,
                    'm_corr (emu)': m_corr,
                    'm_avg (emu)': m_avg_interp,
                    f'M_corr ({unit_M})': M_corr,
                    f'M_avg ({unit_M})': M_avg,
                    'Marb': Marb,
                    'Marb_avg': Marb_avg,
                    'H_integ (Oe)': np.full(N, l.H_integ_limit),
                    'S_box': np.full(N, l.S_box),
                    'S_und': np.full(N, l.S_under),
                    'S_abv': np.full(N, l.S_above),
                    'Ha (Oe)': np.full(N, l.Ha)
                }
                df_out = pd.DataFrame(data)
                save_path = os.path.join(d, f"{os.path.splitext(l.filename)[0]}_processed.txt")
                df_out.to_csv(save_path, sep='\t', index=False)
                cnt += 1
        QMessageBox.information(self, "Done", f"Exported {cnt} files.")

    def export(self, t):
        f, _ = QFileDialog.getSaveFileName(self, "Save", "", "Text Files (*.txt);;All Files (*)")
        if not f: return
        try:
            with open(f, 'w', encoding='utf-8') as fo:
                headers = []
                for c in range(t.columnCount()):
                    it = t.horizontalHeaderItem(c)
                    headers.append(it.text().replace('\n', ' ') if it else f"Col{c}")
                fo.write('\t'.join(headers) + '\n')
                for r in range(t.rowCount()):
                    row_data = []
                    for c in range(t.columnCount()):
                        it = t.item(r, c)
                        txt = it.text() if it else ""
                        row_data.append(txt)
                    fo.write('\t'.join(row_data) + '\n')
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def t1_edit(self, it):
        if self.syncing_ui: return
        r = it.row()
        c = it.column()
        fn = self.t1.item(r, 0).text().replace("[🔒] ", "")
        val = it.text()
        l = next((x for x in self.loops if x.filename == fn), None)
        if l and not l.locked and c in [1, 2]:
            try:
                v = float(val)
                setattr(l, 'area_val' if c == 1 else 'thick_val', v)
                self.recalc(True)
            except:
                pass

    def reset_view_and_recalc(self):
        self.view_limits = None
        self.recalc(True, True)

    def sl_press(self):
        self.slider_active = True

    def sl_release(self):
        self.slider_active = False
        self.recalc(True)

    def nm(self, v): 
        if self.rb_sci.isChecked():
            return f"{v:.4e}"
        if v == 0:
            return "0.0000"
        if abs(v) < 1e-4 or abs(v) > 1e5:
            return f"{v:.4e}"
        return f"{v:.6f}"

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = VSMMaster()
    win.show()
    sys.exit(app.exec_())