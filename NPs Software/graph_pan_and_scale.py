import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import numpy as np

class PlotWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.figure)
        self.layout = QVBoxLayout()
        self.layout.addWidget(self.canvas)
        self.setLayout(self.layout)

        # Тестовые данные для графика
        x = np.linspace(0, 10, 100)
        y = np.sin(x)
        self.ax.plot(x, y)
        self.ax.set_title("Тестовый график sin(x)")
        self.ax.set_xlabel("X-ось")
        self.ax.set_ylabel("Y-ось")

        self.canvas.draw()

        # Флаги и переменные для перемещения (панорамирования)
        self._pan_active = False
        self._pan_start_x_pixel = None # Будем хранить начальные пиксельные координаты
        self._pan_start_y_pixel = None
        self._pan_x_lim_on_press = None
        self._pan_y_lim_on_press = None

        # Подключаем обработчики событий Matplotlib через mpl_connect
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)
        self.canvas.mpl_connect('scroll_event', self.on_scroll)

    def on_press(self, event):
        # Начинаем панорамирование только при нажатии левой кнопки мыши и если курсор в осях
        if event.button == 1 and event.inaxes == self.ax:
            self._pan_active = True
            # Запоминаем начальные пиксельные координаты
            self._pan_start_x_pixel = event.x
            self._pan_start_y_pixel = event.y
            # Запоминаем текущие лимиты осей
            self._pan_x_lim_on_press = self.ax.get_xlim()
            self._pan_y_lim_on_press = self.ax.get_ylim()

    def on_release(self, event):
        # Заканчиваем панорамирование при отпускании кнопки
        if event.button == 1:
            self._pan_active = False
            self._pan_start_x_pixel = None
            self._pan_start_y_pixel = None
            self._pan_x_lim_on_press = None
            self._pan_y_lim_on_press = None
            self.canvas.draw() # Полная перерисовка в конце для четкости

    def on_motion(self, event):
        # Если панорамирование активно и курсор в осях
        if self._pan_active and event.inaxes == self.ax:
            current_x_pixel = event.x
            current_y_pixel = event.y

            # Проверка на None, если мышь быстро вышла за пределы холста
            if current_x_pixel is None or current_y_pixel is None:
                return

            # Вычисляем смещение в пикселях
            pixel_delta_x = current_x_pixel - self._pan_start_x_pixel
            pixel_delta_y = current_y_pixel - self._pan_start_y_pixel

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
            new_x_lim = (self._pan_x_lim_on_press[0] - delta_x_data, self._pan_x_lim_on_press[1] - delta_x_data)
            new_y_lim = (self._pan_y_lim_on_press[0] - delta_y_data, self._pan_y_lim_on_press[1] - delta_y_data)


            # Устанавливаем новые лимиты
            self.ax.set_xlim(new_x_lim)
            self.ax.set_ylim(new_y_lim)

            self.canvas.draw_idle()

    def on_scroll(self, event):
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
            self.canvas.draw_idle()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("График PyQt5 с точным панорамированием и зумом")
        self.setGeometry(100, 100, 800, 600)

        self.plot_widget = PlotWidget()
        self.setCentralWidget(self.plot_widget)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())