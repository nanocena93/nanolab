import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import re
import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QSizePolicy, QTabWidget, QLineEdit,
    QMessageBox, QScrollArea, QGroupBox # Добавлено для scrollable info
)
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas, NavigationToolbar2QT as NavigationToolbar

# Импортируем MinMaxScaler
from sklearn.preprocessing import MinMaxScaler

# Ваши данные в строковом формате
data_raw = """
A0; D•350; EtOH•60; H2O•3; NH4OH•8; TEOS•6;
A1; D•320; EtOH•75; H2O•3; NH4OH•8; TEOS•6;
A2; D•90; EtOH•50; H2O•3; NH4OH•2; TEOS•5;
B0; D•450; EtOH•50; H2O•3; NH4OH•8; TEOS•10;
B3; D•355; EtOH•50; H2O•3; NH4OH•8; TEOS•6.5;
B4; D•305; EtOH•50; H2O•3; NH4OH•8; TEOS•4;
B5; D•300; EtOH•50; H2O•3; NH4OH•8; TEOS•3;
C0; D•482; PrOH•50; H2O•3; NH4OH•8; TEOS•4;
D0; D•353; EtOH•50; H2O•6; NH4OH•16; TEOS•8;
D1; D•346; EtOH•50; H2O•6; NH4OH•16; TEOS•6;
D2; D•299; EtOH•50; H2O•6; NH4OH•16; TEOS•4;
D3; D•207; EtOH•50; H2O•6; NH4OH•16; TEOS•2;
D4; D•156; EtOH•50; H2O•6; NH4OH•16; TEOS•1;
T0; D•265; EtOH•70; H2O•3; NH4OH•8; TEOS•1;
T1; D•425; EtOH•70; H2O•3; NH4OH•8; TEOS•10;
T2; D•500; EtOH•65; H2O•3; NH4OH•8; TEOS•11;
T3; D•380; EtOH•55; H2O•3; NH4OH•8; TEOS•6.5;
T4; D•320; EtOH•65; H2O•3; NH4OH•8; TEOS•5.5;
T5; D•420; EtOH•50; H2O•3; NH4OH•8; TEOS•7;
T6; D•280; EtOH•70; H2O•3; NH4OH•8; TEOS•5;
T7; D•300; EtOH•60; H2O•3; NH4OH•8; TEOS•5.5;
T8; D•400; EtOH•60; H2O•3; NH4OH•8; TEOS•6.5;
T9; D•340; EtOH•58; H2O•3; NH4OH•8; TEOS•6;
T10; D•360; EtOH•62; H2O•3; NH4OH•8; TEOS•6;
T11; D•450; EtOH•50; H2O•3; NH4OH•8; TEOS•8;
T12; D•250; EtOH•75; H2O•3; NH4OH•8; TEOS•4.5;
T13; D•550; EtOH•40; H2O•3; NH4OH•8; TEOS•10;
T14; D•120; EtOH•90; H2O•3; NH4OH•8; TEOS•2;
T15; D•700; EtOH•30; H2O•3; NH4OH•8; TEOS•12;
T16; D•80; EtOH•100; H2O•3; NH4OH•8; TEOS•1;
T17; D•450; EtOH•50; H2O•3; NH4OH•8; TEOS•6;
T18; D•280; EtOH•70; H2O•3; NH4OH•8; TEOS•6;
T19; D•300; EtOH•60; H2O•3; NH4OH•8; TEOS•4;
T20; D•500; EtOH•60; H2O•3; NH4OH•8; TEOS•8;
T21; D•400; EtOH•45; H2O•3; NH4OH•8; TEOS•5;
T22; D•300; EtOH•80; H2O•3; NH4OH•8; TEOS•7;
T25; D•550; EtOH•28; H2O•3; NH4OH•8; TEOS•4;
T26; D•620; EtOH•22; H2O•3; NH4OH•8; TEOS•4;
T27; D•600; EtOH•25; H2O•3; NH4OH•8; TEOS•4.5;
T28; D•540; EtOH•25; H2O•3; NH4OH•8; TEOS•3.5;
T29; D•300; EtOH•105; H2O•3; NH4OH•8; TEOS•7;
T30; D•340; EtOH•95; H2O•3; NH4OH•8; TEOS•7;
T31; D•350; EtOH•100; H2O•3; NH4OH•8; TEOS•7.5;
T32; D•290; EtOH•100; H2O•3; NH4OH•8; TEOS•6.5;
TT29; D•300; EtOH•50; H2O•3; NH4OH•2; TEOS•5;
TT30; D•250; EtOH•50; H2O•3; NH4OH•7; TEOS•5;
TT31; D•150; EtOH•50; H2O•3; NH4OH•7; TEOS•9;
H0; D•400; EtOH•60; H2O•5; NH4OH•8; TEOS•6;  
H1; D•480; EtOH•60; H2O•8; NH4OH•8; TEOS•6;  
H2; D•550; EtOH•60; H2O•10; NH4OH•8; TEOS•6; 
H3; D•300; EtOH•60; H2O•1; NH4OH•8; TEOS•6;  

H4; D•380; EtOH•50; H2O•5; NH4OH•8; TEOS•10; 
H5; D•450; EtOH•50; H2O•8; NH4OH•8; TEOS•10; 
H6; D•520; EtOH•50; H2O•10; NH4OH•8; TEOS•10;

H7; D•280; EtOH•70; H2O•5; NH4OH•8; TEOS•1;  
H8; D•350; EtOH•70; H2O•8; NH4OH•8; TEOS•1;  
H9; D•400; EtOH•70; H2O•10; NH4OH•8; TEOS•1; 

H10; D•380; EtOH•50; H2O•9; NH4OH•16; TEOS•8;
H11; D•420; EtOH•50; H2O•12; NH4OH•16; TEOS•8;

H12; D•180; EtOH•50; H2O•1; NH4OH•16; TEOS•4;

H13; D•300; EtOH•50; H2O•4; NH4OH•7; TEOS•5; 
H14; D•380; EtOH•50; H2O•8; NH4OH•7; TEOS•5; 
"""

def parse_data(raw_string):
    """
    Парсит сырые строковые данные в список словарей, исключая записи с PrOH.
    """
    parsed_records = []
    lines = raw_string.strip().split(';\n')
    for line in lines:
        if not line.strip():
            continue
        if "PrOH" in line:
            continue
            
        parts = [p.strip() for p in line.split(';') if p.strip()]
        
        record = {}
        if parts:
            record['#'] = parts[0]
            for item in parts[1:]:
                if '•' in item:
                    key, value = item.split('•')
                    key = key.strip()
                    value = value.strip()
                    try:
                        record[key] = float(value)
                    except ValueError:
                        record[key] = value
        parsed_records.append(record)
    return parsed_records

class ParallelCoordinatesWindow(QMainWindow):
    def __init__(self, df_original):
        super().__init__()
        self.setWindowTitle("График параллельных координат SiO2 NPs (Интерактивный)")
        self.df_original = df_original # Сохраняем оригинальный DataFrame
        
        # Список числовых колонок, которые будут на осях (D, EtOH, H2O, NH4OH, TEOS)
        self.numerical_cols_for_plot = ['D', 'EtOH', 'H2O', 'NH4OH', 'TEOS']

        self.line_objects = [] # Список для хранения объектов Line2D
        self.hovered_line = None
        self.selected_line = None
        self.selected_index = None # Индекс выбранной строки в df_plot_filtered

        self.initUI()
        self.plot_parallel_coordinates() # Первичная отрисовка графика

    def initUI(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget) # Используем QHBoxLayout для разделения на график и инфо

        # --- Левая часть: График ---
        graph_widget = QWidget()
        graph_layout = QVBoxLayout(graph_widget)

        self.figure, self.ax = plt.subplots(figsize=(10, 6))
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self)
        
        graph_layout.addWidget(self.toolbar)
        graph_layout.addWidget(self.canvas)
        
        # Кнопка для обновления графика (пока неактивна для интерактивности)
        # self.update_button = QPushButton("Обновить график")
        # self.update_button.clicked.connect(self.plot_parallel_coordinates)
        # graph_layout.addWidget(self.update_button)

        self.main_layout.addWidget(graph_widget, 4) # Занимает 4/5 ширины

        # --- Правая часть: Информация об эксперименте ---
        info_widget = QGroupBox("Информация об эксперименте")
        info_layout = QVBoxLayout(info_widget)
        
        self.experiment_info_label = QLabel("Наведите курсор или кликните на линию для просмотра деталей.")
        self.experiment_info_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.experiment_info_label.setWordWrap(True) # Включение переноса слов
        self.experiment_info_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding) # Расширяется по вертикали

        # Добавим ScrollArea для информации, если она будет длинной
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.experiment_info_label)
        info_layout.addWidget(scroll_area)
        
        info_widget.setLayout(info_layout)
        self.main_layout.addWidget(info_widget, 1) # Занимает 1/5 ширины

        # --- Подключение интерактивных событий Matplotlib ---
        self.cid_motion = self.figure.canvas.mpl_connect('motion_notify_event', self.on_mouse_motion)
        self.cid_click = self.figure.canvas.mpl_connect('button_press_event', self.on_mouse_click)
        self.cid_leave = self.figure.canvas.mpl_connect('figure_leave_event', self.on_mouse_leave)

    def plot_parallel_coordinates(self):
        self.ax.clear() # Очищаем предыдущий график
        self.line_objects = [] # Сбрасываем список объектов линий

        # Подготовка данных
        df_plot_filtered = self.df_original[self.numerical_cols_for_plot].dropna()

        if df_plot_filtered.empty:
            self.ax.text(0.5, 0.5, "Нет данных для построения графика после фильтрации.",
                         horizontalalignment='center', verticalalignment='center',
                         transform=self.ax.transAxes, fontsize=12, color='red')
            self.canvas.draw()
            return

        # Сохраняем оригинальные D значения для цветовой шкалы
        self.D_values_for_color = df_plot_filtered['D']
        
        # Нормализация данных для осей графика
        scaler = MinMaxScaler()
        df_normalized = df_plot_filtered.copy()
        df_normalized[self.numerical_cols_for_plot] = scaler.fit_transform(df_normalized[self.numerical_cols_for_plot])

        # --- Настройка цвета по диаметру D ---
        self.norm = plt.Normalize(self.D_values_for_color.min(), self.D_values_for_color.max())
        self.cmap = plt.cm.viridis 

        # Определяем оси для графика параллельных координат
        # D всегда будет последней осью для визуализации зависимости
        axes_to_plot = [col for col in self.numerical_cols_for_plot if col != 'D'] + ['D']
        
        # Получаем данные в нужном порядке колонок для каждой строки
        # Сохраняем line_object и соответствующий индекс для интерактивности
        for i, (original_index, row_normalized) in enumerate(df_normalized.iterrows()):
            original_D = self.D_values_for_color.loc[original_index]
            color = self.cmap(self.norm(original_D))
            
            values = row_normalized[axes_to_plot].values
            
            line, = self.ax.plot(range(len(axes_to_plot)), values, color=color, alpha=0.7, lw=1.5, picker=5) # picker для обнаружения клика
            self.line_objects.append((line, original_index)) # Сохраняем объект линии и ее оригинальный индекс

        # Настройка осей и меток
        self.ax.set_xticks(range(len(axes_to_plot)))
        self.ax.set_xticklabels(axes_to_plot, rotation=45, ha='right')
        self.ax.set_ylabel("Нормализованное значение (0-1)")
        self.ax.set_title("График параллельных координат для данных синтеза наночастиц (Нормализованные данные)")
        self.ax.set_ylim(-0.1, 1.1)
        self.ax.grid(True, linestyle='--', alpha=0.6)

        # Добавление цветовой шкалы (colorbar) для D
        sm = plt.cm.ScalarMappable(cmap=self.cmap, norm=self.norm)
        sm.set_array([])
        cbar = self.figure.colorbar(sm, ax=self.ax, orientation='vertical', fraction=0.02, pad=0.02)
        cbar.set_label("Диаметр D, нм (исходные значения)")

        self.figure.tight_layout()
        self.canvas.draw()

    def update_info_display(self, original_index=None):
        if original_index is None:
            self.experiment_info_label.setText("Наведите курсор или кликните на линию для просмотра деталей.")
            return

        experiment_data = self.df_original.loc[original_index]
        info_text = f"<b>Эксперимент: {experiment_data['#']}</b><br>"
        for col in self.df_original.columns:
            if col != '#': # Исключаем ID из подробного списка
                info_text += f"{col}: {experiment_data[col]}<br>"
        self.experiment_info_label.setText(info_text)

    def reset_lines_style(self):
        """Сбрасывает стиль всех линий до дефолтного."""
        for line, _ in self.line_objects:
            line.set_color(self.cmap(self.norm(self.D_values_for_color.loc[line.original_index]))) # Возвращаем исходный цвет
            line.set_linewidth(1.5)
            line.set_alpha(0.7)
            line.set_zorder(1) # Возвращаем z-index
        
        # Если есть выделенная линия, восстанавливаем ее стиль
        if self.selected_line:
            original_D = self.D_values_for_color.loc[self.selected_index]
            self.selected_line.set_color(self.cmap(self.norm(original_D)))
            self.selected_line.set_linewidth(3)
            self.selected_line.set_alpha(1.0)
            self.selected_line.set_zorder(10)

    def on_mouse_motion(self, event):
        """Обработчик движения мыши для подсветки линии."""
        if event.inaxes != self.ax:
            if self.hovered_line:
                # Если курсор ушел с осей, и есть подсвеченная линия
                if self.hovered_line != self.selected_line: # Не сбрасываем, если она же выделена
                    original_D = self.D_values_for_color.loc[self.hovered_line.original_index]
                    self.hovered_line.set_color(self.cmap(self.norm(original_D)))
                    self.hovered_line.set_linewidth(1.5)
                    self.hovered_line.set_alpha(0.7)
                    self.hovered_line.set_zorder(1)
                self.hovered_line = None
                self.update_info_display(self.selected_index) # Обновляем на инфо о выделенной, если есть
                self.canvas.draw_idle()
            return

        found_line = None
        for line, original_index in self.line_objects:
            # Для каждого line_object добавляем атрибут original_index
            line.original_index = original_index 

            contains, _ = line.contains(event)
            if contains:
                found_line = line
                break
        
        if found_line != self.hovered_line:
            if self.hovered_line and self.hovered_line != self.selected_line:
                # Сбрасываем стиль предыдущей подсвеченной линии, если она не выделена
                original_D = self.D_values_for_color.loc[self.hovered_line.original_index]
                self.hovered_line.set_color(self.cmap(self.norm(original_D)))
                self.hovered_line.set_linewidth(1.5)
                self.hovered_line.set_alpha(0.7)
                self.hovered_line.set_zorder(1)

            self.hovered_line = found_line
            if self.hovered_line and self.hovered_line != self.selected_line:
                # Применяем стиль подсветки
                self.hovered_line.set_color('red')
                self.hovered_line.set_linewidth(2.5)
                self.hovered_line.set_alpha(0.9)
                self.hovered_line.set_zorder(5) # Чтобы подсвеченная линия была поверх других
                self.update_info_display(self.hovered_line.original_index)
            elif self.selected_line: # Если навели на выделенную линию
                 self.update_info_display(self.selected_index)
            else: # Если ничего не подсвечено и не выбрано
                self.update_info_display(None)

            self.canvas.draw_idle()

    def on_mouse_click(self, event):
        """Обработчик клика мыши для выделения линии."""
        if event.inaxes != self.ax:
            # Сброс выделения, если кликнули вне осей
            if self.selected_line:
                self.reset_lines_style() # Сбросим все стили, затем перерисуем
                self.selected_line = None
                self.selected_index = None
                self.update_info_display(None)
                self.canvas.draw_idle()
            return
        
        # Если клик на линии
        for line, original_index in self.line_objects:
            contains, _ = line.contains(event)
            if contains:
                if self.selected_line == line: # Если кликнули на уже выделенную линию, снять выделение
                    self.selected_line = None
                    self.selected_index = None
                    self.reset_lines_style()
                    self.update_info_display(None)
                else: # Выделить новую линию
                    self.reset_lines_style() # Сбросить все предыдущие стили
                    self.selected_line = line
                    self.selected_index = original_index
                    self.selected_line.set_color('blue') # Цвет выделения
                    self.selected_line.set_linewidth(3)
                    self.selected_line.set_alpha(1.0)
                    self.selected_line.set_zorder(10) # Выделенная линия поверх всего
                    self.update_info_display(self.selected_index)
                self.canvas.draw_idle()
                return
        
        # Если клик не на линии, сбросить выделение
        if self.selected_line:
            self.reset_lines_style()
            self.selected_line = None
            self.selected_index = None
            self.update_info_display(None)
            self.canvas.draw_idle()

    def on_mouse_leave(self, event):
        """Обработчик ухода мыши с области фигуры."""
        if self.hovered_line and self.hovered_line != self.selected_line:
            # Сбрасываем стиль подсвеченной линии, если она не выделена
            original_D = self.D_values_for_color.loc[self.hovered_line.original_index]
            self.hovered_line.set_color(self.cmap(self.norm(original_D)))
            self.hovered_line.set_linewidth(1.5)
            self.hovered_line.set_alpha(0.7)
            self.hovered_line.set_zorder(1)
            self.hovered_line = None
            self.update_info_display(self.selected_index) # Обновляем на инфо о выделенной
            self.canvas.draw_idle()

if __name__ == "__main__":
    app = QApplication(sys.argv)

    try:
        from sklearn.preprocessing import MinMaxScaler
    except ImportError:
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Critical)
        msg_box.setText("Ошибка: Библиотека 'scikit-learn' не найдена.")
        msg_box.setInformativeText("Для нормализации данных необходима 'scikit-learn'.\n"
                                   "Пожалуйста, установите ее: pip install scikit-learn")
        msg_box.setWindowTitle("Ошибка установки")
        msg_box.exec_()
        sys.exit(1)

    records = parse_data(data_raw)

    all_keys = set()
    for record in records:
        all_keys.update(record.keys())

    df_data = []
    for record in records:
        row = {key: record.get(key) for key in sorted(list(all_keys))}
        df_data.append(row)

    df_parsed = pd.DataFrame(df_data)

    expected_numerical_cols = ['D', 'EtOH', 'H2O', 'NH4OH', 'TEOS']
    for col in expected_numerical_cols:
        if col in df_parsed.columns:
            df_parsed[col] = pd.to_numeric(df_parsed[col], errors='coerce')

    if 'PrOH' in df_parsed.columns: # Хотя уже исключено на этапе парсинга, это для надежности
        df_parsed = df_parsed.drop(columns=['PrOH'])

    main_window = ParallelCoordinatesWindow(df_parsed)
    main_window.show()
    sys.exit(app.exec_())