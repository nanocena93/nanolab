import sys
import numpy as np
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.cm as cm  # Импортируем модуль colormaps

# Ваши данные
sample_data = [{'#': 'A0', 'D': '350', 'EtOH': '60', 'H2O': '3', 'NH4OH': '8', 'TEOS': '6'}, 
               {'#': 'A1', 'D': '320', 'EtOH': '75', 'H2O': '3', 'NH4OH': '8', 'TEOS': '6'}, 
               {'#': 'A2', 'D': '90', 'EtOH': '50', 'H2O': '3', 'NH4OH': '2', 'TEOS': '5'}, 
               {'#': 'B0', 'D': '450', 'EtOH': '50', 'H2O': '3', 'NH4OH': '8', 'TEOS': '10'}, 
               {'#': 'B3', 'D': '355', 'EtOH': '50', 'H2O': '3', 'NH4OH': '8', 'TEOS': '6.5'}, 
               {'#': 'B4', 'D': '305', 'EtOH': '50', 'H2O': '3', 'NH4OH': '8', 'TEOS': '4'}, 
               {'#': 'B5', 'D': '300', 'EtOH': '50', 'H2O': '3', 'NH4OH': '8', 'TEOS': '3'}, 
               {'#': 'C0', 'D': '482', 'EtOH': '50', 'H2O': '3', 'NH4OH': '8', 'TEOS': '4'}, 
               {'#': 'D0', 'D': '353', 'EtOH': '50', 'H2O': '6', 'NH4OH': '16', 'TEOS': '8'}, 
               {'#': 'D1', 'D': '346', 'EtOH': '50', 'H2O': '6', 'NH4OH': '16', 'TEOS': '6'}]


class ParallelCoordinatesWidget(QWidget):
    """
    Виджет для отображения графика параллельных координат на основе предоставленных данных.
    """
    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.data = data
        
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        self.layout = QVBoxLayout(self)
        self.layout.addWidget(self.canvas)
        self.axes = self.figure.add_subplot(111)

        self.processed_data, self.labels = self.process_data(self.data)
        self.plot_parallel_coordinates()

    def process_data(self, data):
        """
        Преобразует список словарей в массив NumPy, извлекает метки
        и нормирует данные в диапазоне от -1 до 1.
        """
        if not data:
            return np.array([]), []
            
        keys = [key for key in data[0].keys() if key != '#' and key != 'D']
        keys.append('D')
        
        data_list = []
        for item in data:
            row_data = [float(item[key]) for key in keys]
            data_list.append(row_data)
        
        numpy_data = np.array(data_list)
        normalized_data = self.normalize_data(numpy_data)

        return normalized_data, keys

    def normalize_data(self, data_array):
        """
        Нормирует каждый столбец (параметр) в массиве данных
        в диапазоне от -1 до 1.
        """
        if data_array.size == 0 or data_array.ndim != 2:
            return data_array

        min_vals = data_array.min(axis=0)
        max_vals = data_array.max(axis=0)
        
        range_vals = max_vals - min_vals
        range_vals[range_vals == 0] = 1 

        normalized_array = 2 * (data_array - min_vals) / range_vals - 1
        
        return normalized_array

    def plot_parallel_coordinates(self):
        """
        Строит график параллельных координат, где цвет линии зависит от значения 'D'.
        """
        self.axes.clear() 
        
        num_points, num_dimensions = self.processed_data.shape
        
        
        # Получаем все значения 'D' из исходных данных
        d_values = [float(item['D']) for item in self.data]
        
        # Находим минимальное и максимальное значение D
        min_d = min(d_values)
        max_d = max(d_values)
        
        # Выбираем цветовую карту (например, 'viridis')
        cmap = cm.get_cmap('viridis')
        
        # Строим линии для каждой точки данных
        for i in range(num_points):
            # Нормируем значение 'D' для получения цвета от 0 до 1
            norm_d = (d_values[i] - min_d) / (max_d - min_d) if (max_d - min_d) != 0 else 0
            
            # Получаем цвет из colormap
            line_color = cmap(norm_d)
            
            # Строим линию с вычисленным цветом
            self.axes.plot(self.processed_data[i], alpha=0.7, color=line_color, label=self.data[i]['#'])

        # Настраиваем оси
        self.axes.set_xticks(range(num_dimensions))
        self.axes.set_xticklabels(self.labels)
        
        self.axes.set_ylim(-1.1, 1.1)
        
        self.axes.set_title('График параллельных координат (цвет по значению D)')
        self.axes.set_ylabel('Значение (от -1 до 1)')
        
        self.axes.grid(True)
        
        # Добавляем легенду
        self.axes.legend(title='Образец', loc='upper right', bbox_to_anchor=(1.15, 1))

        self.canvas.draw()


class MainWindow(QMainWindow):
    """
    Главное окно приложения.
    """
    def __init__(self, data):
        super().__init__()
        self.setWindowTitle("График параллельных координат (PyQt5 + Matplotlib)")
        self.setGeometry(100, 100, 800, 600)

        self.central_widget = ParallelCoordinatesWidget(data, self)
        self.setCentralWidget(self.central_widget)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow(sample_data)
    window.show()
    sys.exit(app.exec_())