import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import griddata

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QLabel, QComboBox, QSizePolicy,
    QHeaderView, QFrame
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush, QFont
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.colors import ListedColormap, BoundaryNorm
import matplotlib.ticker as mticker

class SilicaNPsApp(QWidget):
    # Новая пользовательская цветовая схема с более насыщенными цветами
    D_COLOR_RANGES = [
        {"range": (170, 190), "color": "#8B008B", "label": "170-190 nm"}, # Dark Magenta
        {"range": (190, 210), "color": "#0000FF", "label": "190-210 nm"}, # Blue
        {"range": (210, 240), "color": "#008000", "label": "210-240 nm"}, # Green
        {"range": (240, 250), "color": "#FFD700", "label": "240-250 nm"}, # Gold
        {"range": (250, 265), "color": "#FF4500", "label": "250-265 nm"}, # OrangeRed
        {"range": (265, 320), "color": "#DC143C", "label": "265-320 nm"}, # Crimson
    ]

    # Фиксированные значения для параметров, которые больше не настраиваются через UI
    FIXED_EXPANSION_FACTOR = 0.02
    FIXED_GRID_RESOLUTION = 200

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Синтез наночастиц SiO2 (анализ данных)")
        self.setGeometry(100, 100, 1200, 800)

        self.data_file = 'data.txt'
        self.data = self._load_data()

        # Переменные для хранения данных интерполяции
        self.xi_1d = None
        self.yi_1d = None
        self.ZI = None
        self.x_param_name = ""
        self.y_param_name = ""
        self.d_param_name = ""

        self._init_ui()
        self._plot_data() # Этот вызов останется для первоначального отображения

    def _load_data(self):
        try:
            parsed_data = []
            with open(self.data_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    parts = line.split(';')
                    record = {}
                    record['ID'] = parts[0].strip()
                    
                    for param in ['D', 'EtOH', 'H2O', 'NH4OH', 'TEOS']:
                        record[param] = np.nan
                    
                    record['is_pr_oh'] = False

                    for item in parts[1:]:
                        if '•' in item:
                            key, value = item.split('•')
                            key = key.strip()
                            value = value.strip()
                            
                            if key == 'PrOH':
                                record['EtOH'] = value
                                record['is_pr_oh'] = True
                            elif key in ['D', 'H2O', 'NH4OH', 'TEOS']:
                                try:
                                    record[key] = float(value)
                                except ValueError:
                                    record[key] = np.nan
                            elif key == 'EtOH':
                                try:
                                    record[key] = float(value)
                                except ValueError:
                                    record[key] = np.nan
                                
                    parsed_data.append(record)

            df = pd.DataFrame(parsed_data)

            if 'ID' in df.columns and df.columns[0] != 'ID':
                cols = ['ID'] + [col for col in df.columns if col != 'ID']
                df = df[cols]
            
            return df
        except FileNotFoundError:
            print(f"File '{self.data_file}' not found. Please ensure it's in the same directory as the script.")
            return pd.DataFrame()
        except Exception as e:
            print(f"Failed to read data file: {e}")
            return pd.DataFrame()

    def _init_ui(self):
        main_layout = QHBoxLayout()

        left_layout = QVBoxLayout()
        
        self.table_widget = QTableWidget()
        
        self._populate_table()

        self.table_widget.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_widget.setSelectionMode(QTableWidget.ExtendedSelection)
        self.table_widget.setFocusPolicy(Qt.StrongFocus)
        left_layout.addWidget(self.table_widget)
        main_layout.addLayout(left_layout, 2)

        self.table_widget.setStyleSheet("""
            QTableWidget::item:selected {
                background-color: #254be6;
                color: white;
            }
            QTableWidget::item:selected:!active {
                background-color: #254be6;
                color: white;
            }
        """)

        right_layout = QVBoxLayout()

        # Параметры X, Y, Цветовая схема, Метод интерполяции
        param_selection_layout = QHBoxLayout()
        param_selection_layout.addWidget(QLabel("X"))
        self.x_param_combo = QComboBox()
        self.param_options = [col for col in self.data.columns if col not in ['ID', 'D', 'is_pr_oh']]
        self.x_param_combo.addItems(self.param_options)
        param_selection_layout.addWidget(self.x_param_combo)

        param_selection_layout.addWidget(QLabel("Y"))
        self.y_param_combo = QComboBox()
        self.y_param_combo.addItems(self.param_options)
        param_selection_layout.addWidget(self.y_param_combo)
        
        param_selection_layout.addWidget(QLabel("Theme"))
        self.cmap_combo = QComboBox()
        self.cmap_options = ['Nanoparticles', 'jet', 'rainbow', 'inferno']
        self.cmap_combo.addItems(self.cmap_options)
        self.cmap_combo.setCurrentText('Nanoparticles')
        param_selection_layout.addWidget(self.cmap_combo)

        param_selection_layout.addWidget(QLabel("Interpolation"))
        self.interp_method_combo = QComboBox()
        self.interp_method_combo.addItems(['linear', 'nearest', 'cubic'])
        self.interp_method_combo.setCurrentText('cubic')
        param_selection_layout.addWidget(self.interp_method_combo)

        right_layout.addLayout(param_selection_layout)
        param_selection_layout.addStretch(1)
        right_layout.addSpacing(10)


        if 'TEOS' in self.param_options:
            self.x_param_combo.setCurrentText('TEOS')
        elif self.param_options:
            self.x_param_combo.setCurrentIndex(0)

        if 'NH4OH' in self.param_options:
            self.y_param_combo.setCurrentText('NH4OH')
        elif self.param_options:
            self.y_param_combo.setCurrentIndex(0)

        self.coord_label = QLabel("[X]: - [Y]: - [D]: -")
        self.coord_label.setAlignment(Qt.AlignCenter)
        self.coord_label.setFont(QFont("Arial", 10, QFont.Bold))
        self.coord_label.setStyleSheet("color: black;")

        self.coord_frame = QFrame()
        self.coord_frame.setFrameShape(QFrame.NoFrame)
        self.coord_frame.setFrameShadow(QFrame.Plain)
        self.coord_frame.setLineWidth(1)
        self.coord_frame.setStyleSheet("""
            QFrame {
                border: none;
                border-radius: 5px;
                background-color: #F8F8F8;
            }
        """)
        self.coord_frame.setFixedSize(250, 30)
        
        coord_frame_layout = QVBoxLayout(self.coord_frame)
        coord_frame_layout.setContentsMargins(5, 2, 5, 2)
        coord_frame_layout.addWidget(self.coord_label)
        coord_frame_layout.setAlignment(self.coord_label, Qt.AlignCenter)
        
        param_selection_layout.insertWidget(param_selection_layout.count() - 1, self.coord_frame)
        
        right_layout.addSpacing(10)

        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        right_layout.addWidget(self.canvas)
        
        main_layout.addLayout(right_layout, 3)
        self.setLayout(main_layout)

        self.canvas.setCursor(Qt.CrossCursor)
        self.canvas.mpl_connect('motion_notify_event', self._on_mouse_move)
        self.canvas.mpl_connect('axes_leave_event', self._on_mouse_leave_axes)

        self.table_widget.itemSelectionChanged.connect(self._plot_data)
        self.x_param_combo.currentIndexChanged.connect(self._plot_data)
        self.y_param_combo.currentIndexChanged.connect(self._plot_data)
        self.cmap_combo.currentIndexChanged.connect(self._plot_data)
        self.interp_method_combo.currentIndexChanged.connect(self._plot_data)

    def _populate_table(self):
        if self.data.empty:
            return

        columns_to_display = [col for col in self.data.columns if col not in ['is_pr_oh']]
        self.table_widget.setColumnCount(len(columns_to_display))
        self.table_widget.setHorizontalHeaderLabels(columns_to_display)
        self.table_widget.setRowCount(self.data.shape[0])

        for i, row in self.data.iterrows():
            display_col_idx = 0
            for j, col_name in enumerate(self.data.columns):
                if col_name == 'is_pr_oh':
                    continue

                value = row[col_name]
                item = QTableWidgetItem(str(value))
                
                if col_name == 'EtOH' and row.get('is_pr_oh', False):
                    item.setBackground(QBrush(QColor(128, 0, 128, 70)))
                    item.setToolTip("Использовался PrOH (пропанол)")
                
                self.table_widget.setItem(i, display_col_idx, item)
                display_col_idx += 1
        
        QTimer.singleShot(0, self._resize_table_columns)

    def _resize_table_columns(self):
        self.table_widget.resizeColumnsToContents()
        self.table_widget.horizontalHeader().setStretchLastSection(True)
        self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        # Устанавливаем режим изменения размера для вертикального заголовка
        self.table_widget.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)

    def _show_message_on_plot(self, message_title, message_body=""):
        if not hasattr(self, 'figure') or self.figure is None:
            return

        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        full_message = message_title
        if message_body:
            full_message += "\n" + message_body

        ax.text(0.5, 0.5, full_message,
                horizontalalignment='center',
                verticalalignment='center',
                transform=ax.transAxes,
                fontsize=16,
                color='gray',
                fontweight='bold',
                linespacing=1.5)
        ax.axis('off')
        self.canvas.draw()

    def _on_mouse_move(self, event):
        if event.inaxes and self.xi_1d is not None and self.yi_1d is not None and self.ZI is not None:
            x_coord = event.xdata
            y_coord = event.ydata

            if x_coord is not None and y_coord is not None:
                if not np.isclose(self.xi_1d.max(), self.xi_1d.min()):
                    idx_x = np.argmin(np.abs(self.xi_1d - x_coord))
                else:
                    idx_x = 0 

                if not np.isclose(self.yi_1d.max(), self.yi_1d.min()):
                    idx_y = np.argmin(np.abs(self.yi_1d - y_coord))
                else:
                    idx_y = 0 

                z_val = np.nan
                if 0 <= idx_y < self.ZI.shape[0] and 0 <= idx_x < self.ZI.shape[1]:
                    z_val = self.ZI[idx_y, idx_x]

                x_text = f"{x_coord:.1f}" if not np.isnan(x_coord) else "-"
                y_text = f"{y_coord:.1f}" if not np.isnan(y_coord) else "-"
                z_text = f"{z_val:.1f}" if not np.isnan(z_val) else "-"

                self.coord_label.setText(f"[{self.x_param_name}]: {x_text} [{self.y_param_name}]: {y_text} [D]: {z_text}")
            else:
                self.coord_label.setText(f"[{self.x_param_name}]: - [{self.y_param_name}]: - [D]: -")
        else:
            self.coord_label.setText(f"[{self.x_param_name}]: - [{self.y_param_name}]: - [D]: -")

    def _on_mouse_leave_axes(self, event):
        self.coord_label.setText(f"[{self.x_param_name}]: - [{self.y_param_name}]: - [D]: -")

    def _plot_data(self):
        if not hasattr(self, 'figure') or self.figure is None:
            return

        self.figure.clear()
        
        # Разделяем фигуру на основной график и место для горизонтальной цветовой шкалы
        # Настраиваем gridspec для минимизации отступов
        # left, right, top, bottom контролируют отступы всего набора subplots от краев фигуры
        # hspace - это расстояние между subplots по вертикали
        # Изменены bottom (меньше отступ снизу)
        gs = self.figure.add_gridspec(nrows=2, ncols=1, height_ratios=[0.967, 0.033], 
                                      hspace=0.2, # Увеличен вертикальный отступ между графиком и цветовой шкалой
                                      left=0.1, right=0.95, top=0.95, bottom=0.1) # Уменьшен отступ снизу
        ax = self.figure.add_subplot(gs[0, 0])
        cax = self.figure.add_subplot(gs[1, 0])
        
        self.canvas.draw()

        if self.data.empty:
            self._show_message_on_plot("Файл данных пуст или не найден.")
            return

        selected_rows = sorted(list(set(index.row() for index in self.table_widget.selectedIndexes())))
        
        if not selected_rows:
            self._show_message_on_plot("Выберите строки для построения диаграммы.")
            return

        filtered_data = self.data.iloc[selected_rows]

        x_param = self.x_param_combo.currentText()
        y_param = self.y_param_combo.currentText()
        d_param = 'D'
        selected_cmap_name = self.cmap_combo.currentText()
        
        expansion_factor = self.FIXED_EXPANSION_FACTOR
        grid_resolution = self.FIXED_GRID_RESOLUTION
        selected_interp_method = self.interp_method_combo.currentText()

        self.x_param_name = x_param
        self.y_param_name = y_param
        self.d_param_name = d_param
        self.coord_label.setText(f"[{self.x_param_name}]: - [{self.y_param_name}]: - [D]: -")

        if not x_param or not y_param:
            self._show_message_on_plot("Ошибка: Не удалось выбрать параметры X или Y.\nПроверьте файл данных.")
            return

        if d_param not in filtered_data.columns or \
           x_param not in filtered_data.columns or \
           y_param not in filtered_data.columns:
            self._show_message_on_plot(f"Ошибка: Не все необходимые столбцы ({d_param}, {x_param}, {y_param}) присутствуют в данных.")
            return

        plot_data_for_numeric = filtered_data.copy()

        numeric_cols_for_plot = [x_param, y_param, d_param]
        
        for col in numeric_cols_for_plot:
            if col == 'EtOH':
                plot_data_for_numeric[col] = pd.to_numeric(
                    plot_data_for_numeric[col].where(~plot_data_for_numeric['is_pr_oh']),
                    errors='coerce'
                )
            else:
                plot_data_for_numeric[col] = pd.to_numeric(plot_data_for_numeric[col], errors='coerce')

        plot_data_numeric = plot_data_for_numeric.dropna(subset=numeric_cols_for_plot)
        
        plot_ids = plot_data_numeric['ID'].values

        if plot_data_numeric.empty:
            self._show_message_on_plot("Недостаточно числовых данных для построения.\n"
                                       "Возможно, все выбранные строки содержат нечисловые значения\n"
                                       "в выбранных параметрах (например, PrOH в EtOH).")
            return

        if len(plot_data_numeric) < 3:
            self._show_message_on_plot("Недостаточно точек (нужно ≥ 3) для интерполяции.\n"
                                       "Выберите больше строк с числовыми значениями.")
            return

        x = plot_data_numeric[x_param].values
        y = plot_data_numeric[y_param].values
        z = plot_data_numeric[d_param].values

        if np.isclose(x.max(), x.min()) or np.isclose(y.max(), y.min()):
            self._show_message_on_plot(f"Недостаточно данных для интерполяции.\n"
                                       f"Параметр '{x_param}' или '{y_param}'\n"
                                       f"имеет постоянное значение для выбранных строк.")
            return
        
        x_range = x.max() - x.min()
        y_range = y.max() - y.min()

        xi_min = x.min() - expansion_factor * x_range if not np.isclose(x_range, 0) else x.min() - 0.05
        xi_max = x.max() + expansion_factor * x_range if not np.isclose(x_range, 0) else x.max() + 0.05
        yi_min = y.min() - expansion_factor * y_range if not np.isclose(y_range, 0) else y.min() - 0.05
        yi_max = y.max() + expansion_factor * y_range if not np.isclose(y_range, 0) else y.max() + 0.05
        
        if np.isclose(x_range, 0) and np.isclose(x.min(), 0):
            xi_min = -0.1
            xi_max = 0.1
        if np.isclose(y_range, 0) and np.isclose(y.min(), 0):
            yi_min = -0.1
            yi_max = 0.1

        self.xi_1d = np.linspace(xi_min, xi_max, grid_resolution)
        self.yi_1d = np.linspace(yi_min, yi_max, grid_resolution)
        
        XI_mesh, YI_mesh = np.meshgrid(self.xi_1d, self.yi_1d)

        try:
            self.ZI = griddata((x, y), z, (XI_mesh, YI_mesh), method=selected_interp_method)
        except Exception as e:
            self._show_message_on_plot(f"Ошибка интерполяции:\n{e}\nВозможно, данные слишком вырожденные.")
            return

        masked_ZI = np.ma.masked_invalid(self.ZI)
        
        cmap_to_use = None
        norm_to_use = None
        cbar_ticks = None
        cbar_tick_labels = None

        if selected_cmap_name == "Nanoparticles":
            colors = [item["color"] for item in self.D_COLOR_RANGES]
            bounds = [self.D_COLOR_RANGES[0]["range"][0]] + [item["range"][1] for item in self.D_COLOR_RANGES]
            print(bounds)
            cmap_to_use = ListedColormap(colors)
            norm_to_use = BoundaryNorm(bounds, cmap_to_use.N)

            cbar_ticks = [(item["range"][0] + item["range"][1]) / 2 for item in self.D_COLOR_RANGES]
            cbar_tick_labels = [item["label"] for item in self.D_COLOR_RANGES]

        else:
            cmap_to_use = selected_cmap_name
            norm_to_use = None
            
        im = ax.imshow(masked_ZI, extent=(xi_min, xi_max, yi_min, yi_max), origin='lower',
                       cmap=cmap_to_use, norm=norm_to_use, aspect='auto', alpha=0.8)

        scatter = ax.scatter(x, y, c=z, cmap=cmap_to_use, norm=norm_to_use, edgecolors='k', s=100, label='Исходные данные', zorder=2)
        
        for i, id_val in enumerate(plot_ids):
            ax.annotate(str(id_val), (x[i], y[i]),
                        textcoords="offset points", xytext=(0,10), ha='center',
                        fontsize=8, color='black', weight='normal')

        # --- Настройка Colorbar на отдельной оси cax ---
        cbar = self.figure.colorbar(im, cax=cax, orientation='horizontal')
        
        if selected_cmap_name == "Nanoparticles":
            cbar.set_ticks(cbar_ticks)
            cbar.set_ticklabels(cbar_tick_labels)
        
        # Изменяем стиль числовых значений на цветовой шкале: шрифт меньше, жирный
        for label in cbar.ax.get_xticklabels():
            label.set_fontsize(8) # Уменьшаем шрифт
            label.set_fontweight('bold') # Делаем жирным

        ax.set_xlabel(f'{x_param} (мл)')
        ax.set_ylabel(f'{y_param} (мл)')
        
        self.canvas.draw()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = SilicaNPsApp()
    window.show()
    sys.exit(app.exec_())