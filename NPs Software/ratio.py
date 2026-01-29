import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QTableWidget, QTableWidgetItem, QComboBox, QLabel)
from PyQt5.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import pandas as pd
import re

class DataViewerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Data Viewer and Plotter")
        self.setGeometry(100, 100, 1200, 700) # Увеличим размер окна для лучшей видимости

        self.data = self.load_data("data.txt")
        self.headers = list(self.data.columns) # Заголовки для комбобоксов

        self.init_ui()
        self.populate_table()
        self.update_plot() # Изначально строим график

    def load_data(self, filename):
        """
        Загружает данные из файла и парсит их.
        Учитывает "D•XXX" как NaN и преобразует числовые значения.
        """
        parsed_data = []
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                parts = [p.strip() for p in line.strip().split(';') if p.strip()]
                row_data = {}
                if parts:
                    # Первый элемент - это ID или имя строки (например, A0)
                    row_data['ID'] = parts[0]
                    for item in parts[1:]:
                        if '•' in item:
                            key, value = item.split('•', 1)
                            key = key.strip()
                            value = value.strip()
                            if value.upper() == 'XXX':
                                row_data[key] = float('nan') # Обработка XXX как NaN
                            else:
                                try:
                                    row_data[key] = float(value)
                                except ValueError:
                                    row_data[key] = value # Если не число, оставляем как строку
                        else:
                            # Обработка случаев, когда нет '•', если это необходимо
                            pass
                if row_data:
                    parsed_data.append(row_data)

        df = pd.DataFrame(parsed_data)
        # Убедимся, что все колонки, кроме 'ID', являются числовыми, если это возможно
        for col in df.columns:
            if col != 'ID':
                df[col] = pd.to_numeric(df[col], errors='coerce')
        return df

    def init_ui(self):
        """Инициализирует пользовательский интерфейс."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)

        # Левая часть: Таблица
        self.table_widget = QTableWidget()
        self.table_widget.setSelectionBehavior(QTableWidget.SelectRows) # Выбор строк
        self.table_widget.itemSelectionChanged.connect(self.update_plot) # Обновление графика при выборе

        main_layout.addWidget(self.table_widget, 2) # Таблица занимает 2/3 ширины

        # Правая часть: Управление графиком и сам график
        right_layout = QVBoxLayout()

        # Селекторы параметров
        selectors_layout = QHBoxLayout()

        self.param1_label = QLabel("Параметр X (Делитель):")
        selectors_layout.addWidget(self.param1_label)
        self.param1_selector = QComboBox()
        # Добавляем все заголовки, кроме 'ID' и 'D', для выбора параметров
        self.param1_selector.addItems([h for h in self.headers if h not in ['ID', 'D']])
        self.param1_selector.currentIndexChanged.connect(self.update_plot)
        selectors_layout.addWidget(self.param1_selector)

        self.param2_label = QLabel("Параметр Y (Делимое):")
        selectors_layout.addWidget(self.param2_label)
        self.param2_selector = QComboBox()
        self.param2_selector.addItems([h for h in self.headers if h not in ['ID', 'D']])
        # Устанавливаем значение по умолчанию, чтобы избежать деления на 0 при первом запуске
        if 'EtOH' in self.headers and 'H2O' in self.headers:
            self.param1_selector.setCurrentText('EtOH')
            self.param2_selector.setCurrentText('H2O')
        self.param2_selector.currentIndexChanged.connect(self.update_plot)
        selectors_layout.addWidget(self.param2_selector)

        right_layout.addLayout(selectors_layout)

        # График
        self.figure, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.figure)
        right_layout.addWidget(self.canvas, 3) # График занимает 3/5 высоты

        main_layout.addLayout(right_layout, 3) # Правая часть (график и селекторы) занимает 3/3 ширины

    def populate_table(self):
        """Заполняет QTableWidget данными из DataFrame."""
        if self.data.empty:
            return

        self.table_widget.setRowCount(self.data.shape[0])
        self.table_widget.setColumnCount(self.data.shape[1])
        self.table_widget.setHorizontalHeaderLabels(self.data.columns.tolist())

        for row_idx, row_data in self.data.iterrows():
            for col_idx, col_name in enumerate(self.data.columns):
                value = row_data[col_name]
                if pd.isna(value):
                    item = QTableWidgetItem("XXX") # Отображаем NaN как XXX
                else:
                    item = QTableWidgetItem(str(value))
                self.table_widget.setItem(row_idx, col_idx, item)

    def update_plot(self):
        """
        Обновляет график на основе выбранных строк в таблице и выбранных параметров.
        График представляет зависимость D от отношения выбранных параметров.
        """
        selected_rows_indices = sorted(list(set(index.row() for index in self.table_widget.selectedIndexes())))

        if not selected_rows_indices:
            # Если ничего не выбрано, используем все строки
            data_to_plot = self.data
        else:
            data_to_plot = self.data.iloc[selected_rows_indices]

        param1_name = self.param1_selector.currentText()
        param2_name = self.param2_selector.currentText()

        self.ax.clear()

        if param1_name in data_to_plot.columns and param2_name in data_to_plot.columns and 'D' in data_to_plot.columns:
            # Отфильтруем строки, где любой из параметров NaN или param1_name равен 0
            filtered_data = data_to_plot.dropna(subset=[param1_name, param2_name, 'D'])
            filtered_data = filtered_data[filtered_data[param1_name] != 0]

            if not filtered_data.empty:
                x_values = filtered_data[param2_name] / filtered_data[param1_name]
                y_values = filtered_data['D']
                labels = filtered_data['ID']

                self.ax.plot(x_values, y_values, 'o-') # Точки и линии
                self.ax.set_xlabel(f'{param2_name} / {param1_name}')
                self.ax.set_ylabel('D')
                self.ax.set_title(f'Зависимость D от {param2_name}/{param1_name}')
                self.ax.grid(True)

                # Добавляем метки для каждой точки
                for i, label in enumerate(labels):
                    self.ax.annotate(label, (x_values.iloc[i], y_values.iloc[i]), textcoords="offset points", xytext=(0,5), ha='center')
            else:
                self.ax.text(0.5, 0.5, "Нет данных для построения графика", horizontalalignment='center', verticalalignment='center', transform=self.ax.transAxes)
        else:
            self.ax.text(0.5, 0.5, "Выберите параметры для построения графика", horizontalalignment='center', verticalalignment='center', transform=self.ax.transAxes)

        self.canvas.draw()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    viewer = DataViewerApp()
    viewer.show()
    sys.exit(app.exec_())