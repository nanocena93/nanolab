import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget, QSlider, QLabel,
                             QHBoxLayout, QSizePolicy, QSpacerItem, QComboBox, QGroupBox, QGridLayout)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

class GrayScottWorker(QThread):
    update_signal = pyqtSignal(np.ndarray)

    def __init__(self, size=256, params=None):
        super().__init__()
        self.size = size
        self.running = False
        self.params = params or {'F': 0.035, 'k': 0.06, 'Du': 0.16, 'Dv': 0.08, 'delay': 1, 'time_step': 1.0}

        self.U = np.ones((self.size, self.size), dtype=np.float32)
        self.V = np.zeros((self.size, self.size), dtype=np.float32)

    def run(self):
        self.running = True
        while self.running:
            self.step()
            self.update_signal.emit(self.U)
            self.msleep(self.params['delay'])

    def set_initial_state(self, V_initial):
        self.U = np.ones((self.size, self.size), dtype=np.float32)
        self.V = V_initial.copy()

    def set_params(self, params):
        self.params = params

    def laplacian(self, grid):
        return (
            np.roll(grid, 1, axis=0) +
            np.roll(grid, -1, axis=0) +
            np.roll(grid, 1, axis=1) +
            np.roll(grid, -1, axis=1) - 4 * grid
        )

    def step(self):
        reaction = self.U * self.V**2
        
        laplacian_U = self.laplacian(self.U)
        laplacian_V = self.laplacian(self.V)
        
        d_U = self.params['Du'] * laplacian_U - reaction + self.params['F'] * (1 - self.U)
        d_V = self.params['Dv'] * laplacian_V + reaction - (self.params['k'] + self.params['F']) * self.V
        
        self.U += self.params['time_step'] * d_U
        self.V += self.params['time_step'] * d_V
        
        self.U = np.clip(self.U, 0, 1)
        self.V = np.clip(self.V, 0, 1)

    def stop(self):
        self.running = False


class BZWorker(QThread):
    update_signal = pyqtSignal(np.ndarray)

    def __init__(self, size=256, params=None):
        super().__init__()
        self.size = size
        self.running = False
        self.params = params or {'delay': 1, 'time_step': 1.0}
        
        self.quiescent = 0  # Покой (зеленый)
        self.excited = 1    # Возбуждение (красный)
        self.refractory = 2 # Огнеупорность (синий)

        self.grid = np.zeros((self.size, self.size), dtype=np.int8)

    def run(self):
        self.running = True
        while self.running:
            self.step()
            # Конвертируем состояния в цвета для Matplotlib
            color_grid = np.zeros((self.size, self.size, 3))
            color_grid[self.grid == self.quiescent] = [0, 1, 0]  # Зеленый
            color_grid[self.grid == self.excited] = [1, 0, 0]  # Красный
            color_grid[self.grid == self.refractory] = [0, 0, 1]  # Синий
            self.update_signal.emit(color_grid)
            self.msleep(self.params['delay'])

    def set_initial_state(self, grid_initial):
        self.grid = grid_initial.copy()

    def set_params(self, params):
        self.params = params

    def step(self):
        new_grid = self.grid.copy()
        for i in range(self.size):
            for j in range(self.size):
                state = self.grid[i, j]
                
                if state == self.quiescent:
                    # Подсчет возбужденных соседей (с обертыванием краев)
                    excited_neighbors = (
                        self.grid[(i + 1) % self.size, j] == self.excited) + \
                        (self.grid[(i - 1) % self.size, j] == self.excited) + \
                        (self.grid[i, (j + 1) % self.size] == self.excited) + \
                        (self.grid[i, (j - 1) % self.size] == self.excited)
                    
                    if excited_neighbors >= 1:
                        new_grid[i, j] = self.excited
                
                elif state == self.excited:
                    new_grid[i, j] = self.refractory
                    
                elif state == self.refractory:
                    # Огнеупорность длится несколько шагов
                    # Простое правило: переходим в покой через 1 шаг
                    new_grid[i, j] = self.quiescent
        
        self.grid = new_grid

    def stop(self):
        self.running = False

# ---

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.updateGeometry()

        self.im = None
        self.drawing = False
        self.on_draw_callback = None
        self.grid_size = 256
        self.initial_grid = np.zeros((self.grid_size, self.grid_size), dtype=np.float32)
        
        self.mpl_connect('button_press_event', self.on_press)
        self.mpl_connect('button_release_event', self.on_release)
        self.mpl_connect('motion_notify_event', self.on_motion)
        
        self.axes.set_xticks([])
        self.axes.set_yticks([])
        self.axes.set_title("Нарисуйте стартовую сцену")
        self.im = self.axes.imshow(self.initial_grid, cmap='viridis', animated=True, vmin=0, vmax=1)
        self.draw_idle()

    def on_press(self, event):
        if event.button == 1:
            self.drawing = True
            self.draw_pixel(event.xdata, event.ydata)

    def on_release(self, event):
        if event.button == 1:
            self.drawing = False

    def on_motion(self, event):
        if self.drawing:
            self.draw_pixel(event.xdata, event.ydata)

    def draw_pixel(self, x, y):
        if x is not None and y is not None:
            ix, iy = int(round(x)), int(round(y))
            if 0 <= ix < self.grid_size and 0 <= iy < self.grid_size:
                self.initial_grid[iy, ix] = 1.0 # Рисуем на стартовой сетке
                self.im.set_array(self.initial_grid)
                self.draw_idle()
    
    def plot_grid(self, grid):
        self.axes.set_title("Симуляция")
        self.im.set_array(grid)
        self.draw_idle()
    
    def clear_grid(self):
        self.initial_grid = np.zeros((self.grid_size, self.grid_size), dtype=np.float32)
        self.axes.set_title("Нарисуйте стартовую сцену")
        self.im.set_array(self.initial_grid)
        self.draw_idle()
        return self.initial_grid

# ---

class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.title = 'Симуляция реакций'
        self.left = 100
        self.top = 100
        self.width = 1000
        self.height = 800
        
        self.worker = None
        self.current_simulation = 'Gray-Scott'
        
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle(self.title)
        self.setGeometry(self.left, self.top, self.width, self.height)

        self.main_widget = QWidget(self)
        self.setCentralWidget(self.main_widget)
        
        main_layout = QHBoxLayout(self.main_widget)
        
        # Левая часть: интерфейс управления
        controls_layout = QVBoxLayout()
        controls_layout.setAlignment(Qt.AlignTop)
        
        # Выбор симуляции
        self.sim_selector = QComboBox()
        self.sim_selector.addItem('Gray-Scott (Реакция-Диффузия)')
        self.sim_selector.addItem('Belousov-Zhabotinsky (Клеточный автомат)')
        self.sim_selector.currentIndexChanged.connect(self.switch_simulation)
        controls_layout.addWidget(QLabel("Выберите симуляцию:"))
        controls_layout.addWidget(self.sim_selector)
        
        # Группа для параметров Gray-Scott
        self.gs_params_group = QGroupBox("Параметры Gray-Scott")
        gs_layout = QGridLayout()
        self.gs_params_group.setLayout(gs_layout)
        
        # Ползунки для Gray-Scott
        self.gs_sliders = {}
        gs_labels = ['F', 'k', 'Du', 'Dv']
        gs_ranges = [(0, 100), (0, 100), (0, 100), (0, 100)]
        gs_values = [35, 60, 16, 8]
        gs_multipliers = [1000.0, 1000.0, 100.0, 100.0]
        
        for i, (label, (min_val, max_val), val, mult) in enumerate(zip(gs_labels, gs_ranges, gs_values, gs_multipliers)):
            slider_label = QLabel(f"{label}: {val/mult:.3f}")
            slider = QSlider(Qt.Horizontal)
            slider.setRange(min_val, max_val)
            slider.setValue(val)
            slider.valueChanged.connect(lambda value, l=label, m=mult: self.update_gs_params(value, l, m))
            self.gs_sliders[label] = slider
            gs_layout.addWidget(slider_label, i, 0)
            gs_layout.addWidget(slider, i, 1)
        
        controls_layout.addWidget(self.gs_params_group)
        
        # Группа для параметров BZ (в будущем)
        self.bz_params_group = QGroupBox("Параметры BZ")
        self.bz_params_group.setLayout(QVBoxLayout())
        self.bz_params_group.setEnabled(False) # Пока нет настраиваемых параметров для БЗ
        controls_layout.addWidget(self.bz_params_group)
        
        # Группа для общих параметров
        common_params_group = QGroupBox("Общие параметры")
        common_layout = QGridLayout()
        common_params_group.setLayout(common_layout)
        
        # Ползунок для скорости
        self.speed_label = QLabel("Задержка (мс): 1")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 100)
        self.speed_slider.setValue(1)
        self.speed_slider.valueChanged.connect(self.update_common_params)
        common_layout.addWidget(self.speed_label, 0, 0)
        common_layout.addWidget(self.speed_slider, 0, 1)

        # Ползунок для шага времени (только для Грея-Скотта)
        self.time_step_label = QLabel("Шаг времени: 1.0")
        self.time_step_slider = QSlider(Qt.Horizontal)
        self.time_step_slider.setRange(1, 10)
        self.time_step_slider.setValue(10)
        self.time_step_slider.valueChanged.connect(self.update_common_params)
        common_layout.addWidget(self.time_step_label, 1, 0)
        common_layout.addWidget(self.time_step_slider, 1, 1)
        
        controls_layout.addWidget(common_params_group)
        
        # Инструкция для пользователя
        self.instruction_label = QLabel("Нарисуйте стартовую сцену, зажав левую кнопку мыши.")
        self.instruction_label.setAlignment(Qt.AlignCenter)
        controls_layout.addWidget(self.instruction_label)
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        self.btn_start = QPushButton('Старт')
        self.btn_start.clicked.connect(self.start_simulation)
        buttons_layout.addWidget(self.btn_start)

        self.btn_stop = QPushButton('Стоп')
        self.btn_stop.clicked.connect(self.stop_simulation)
        self.btn_stop.setEnabled(False)
        buttons_layout.addWidget(self.btn_stop)
        
        self.btn_clear = QPushButton('Очистить')
        self.btn_clear.clicked.connect(self.clear_canvas)
        buttons_layout.addWidget(self.btn_clear)
        
        controls_layout.addLayout(buttons_layout)
        controls_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))

        main_layout.addLayout(controls_layout)
        
        # Правая часть: холст для симуляции
        self.canvas = MplCanvas(self)
        main_layout.addWidget(self.canvas, 1)

    def switch_simulation(self, index):
        self.stop_simulation()
        self.current_simulation = self.sim_selector.currentText().split(' ')[0]
        self.gs_params_group.setEnabled(self.current_simulation == 'Gray-Scott')
        self.bz_params_group.setEnabled(self.current_simulation == 'Belousov-Zhabotinsky')
        self.time_step_slider.setEnabled(self.current_simulation == 'Gray-Scott')
        self.time_step_label.setText("Шаг времени: " + ("1.0" if self.current_simulation == 'Gray-Scott' else "Недоступно"))
        self.clear_canvas()

    def update_gs_params(self, value, label, multiplier):
        val = value / multiplier
        self.gs_params_group.findChild(QLabel, '').setText(f"{label}: {val:.3f}")
        if self.worker and self.worker.isRunning() and isinstance(self.worker, GrayScottWorker):
            self.worker.params[label] = val

    def update_common_params(self):
        delay = self.speed_slider.value()
        time_step = self.time_step_slider.value() / 10.0
        
        self.speed_label.setText(f"Задержка (мс): {delay}")
        self.time_step_label.setText(f"Шаг времени: {time_step:.1f}")

        if self.worker and self.worker.isRunning():
            self.worker.set_params({'delay': delay, 'time_step': time_step})

    def clear_canvas(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
            self.worker = None
        self.canvas.clear_grid()
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.instruction_label.setText("Нарисуйте стартовую сцену, зажав левую кнопку мыши.")

    def start_simulation(self):
        if self.worker is None or not self.worker.isRunning():
            self.btn_start.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.btn_clear.setEnabled(False)
            self.instruction_label.setText("Симуляция запущена.")
            
            common_params = {'delay': self.speed_slider.value(), 'time_step': self.time_step_slider.value() / 10.0}

            if self.current_simulation == 'Gray-Scott':
                gs_params = {label: slider.value() / mult for label, slider, mult in zip(
                    ['F', 'k', 'Du', 'Dv'],
                    [self.gs_sliders['F'], self.gs_sliders['k'], self.gs_sliders['Du'], self.gs_sliders['Dv']],
                    [1000.0, 1000.0, 100.0, 100.0]
                )}
                params = {**gs_params, **common_params}
                self.worker = GrayScottWorker(params=params)
                self.worker.set_initial_state(self.canvas.initial_grid)
            
            elif self.current_simulation == 'Belousov-Zhabotinsky':
                params = common_params
                self.worker = BZWorker(params=params)
                # БЗ использует 0 и 1 для состояний, нужно преобразовать
                bz_initial_state = (self.canvas.initial_grid > 0).astype(np.int8)
                self.worker.set_initial_state(bz_initial_state)

            self.worker.update_signal.connect(self.canvas.plot_grid)
            self.worker.start()

    def stop_simulation(self):
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.btn_clear.setEnabled(True)
            self.instruction_label.setText("Симуляция остановлена. Нарисуйте новую сцену или нажмите 'Старт'.")

    def closeEvent(self, event):
        self.stop_simulation()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = App()
    ex.show()
    sys.exit(app.exec_())