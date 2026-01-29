import sys
import cv2
import numpy as np
import pyvista as pv
from pyvistaqt import QtInteractor
from PyQt5 import QtWidgets, QtCore

class LSM3DVisualizer(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pro Python LSM Visualizer")
        self.resize(1280, 720)

        self.image = None
        self.h = None
        self.w = None
        
        self.init_ui()

    def init_ui(self):
        # Основной виджет и слой
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        layout = QtWidgets.QHBoxLayout(central_widget)

        # --- Панель управления (Слева) ---
        controls_group = QtWidgets.QGroupBox("Настройки рельефа")
        controls_layout = QtWidgets.QVBoxLayout(controls_group)
        
        self.btn_load = QtWidgets.QPushButton("📂 Загрузить PNG-скан")
        self.btn_load.setStyleSheet("font-weight: bold; height: 30px;")
        self.btn_load.clicked.connect(self.load_file)
        controls_layout.addWidget(self.btn_load)

        controls_layout.addSpacing(20)

        # Слайдеры вкладов каналов
        self.sliders = {}
        channels = [('Красный (X)', 'Red'), ('Зеленый (Y)', 'Green'), ('Синий (Z/Ref)', 'Blue')]
        for label_text, key in channels:
            controls_layout.addWidget(QtWidgets.QLabel(f"Вклад {label_text}:"))
            slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
            slider.setRange(-200, 200) # Позволяем отрицательные вклады для инверсии фазы
            slider.setValue(100 if key == 'Blue' else 20) 
            slider.valueChanged.connect(self.update_mesh)
            controls_layout.addWidget(slider)
            self.sliders[key] = slider

        controls_layout.addSpacing(10)
        
        controls_layout.addWidget(QtWidgets.QLabel("Общий масштаб высоты (Z):"))
        self.slider_z_scale = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.slider_z_scale.setRange(0, 500)
        self.slider_z_scale.setValue(50)
        self.slider_z_scale.valueChanged.connect(self.update_mesh)
        controls_layout.addWidget(self.slider_z_scale)

        self.check_invert = QtWidgets.QCheckBox("Инвертировать рельеф")
        self.check_invert.stateChanged.connect(self.update_mesh)
        controls_layout.addWidget(self.check_invert)

        controls_layout.addStretch()
        
        # Инфо-блок
        self.info_label = QtWidgets.QLabel("Загрузите изображение для начала")
        self.info_label.setWordWrap(True)
        controls_layout.addWidget(self.info_label)

        layout.addWidget(controls_group, stretch=1)

        # --- Окно 3D визуализации (Справа) ---
        self.plotter_frame = QtWidgets.QFrame()
        plotter_layout = QtWidgets.QVBoxLayout(self.plotter_frame)
        self.plotter = QtInteractor(self.plotter_frame)
        plotter_layout.addWidget(self.plotter.interactor)
        
        # Добавляем callback для восстановления ViewUp после каждого кадра
        def fix_view_up():
            self.plotter.camera.SetViewUp(0, 0, 1)
        
        self.plotter.iren.add_observer('RenderEvent', lambda obj, event: fix_view_up())
        
        layout.addWidget(self.plotter_frame, stretch=4)

    def load_file(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Выбрать скан микроскопа", "", "Images (*.png *.jpg *.tif)"
        )
        if path:
            # Загружаем изображение
            img = cv2.imread(path)
            if img is None:
                return
            
            # Конвертируем в RGB и нормализуем
            self.image = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            
            h, w, _ = self.image.shape
            self.info_label.setText(f"Разрешение: {w}x{h}\nКаналы: RGB 32-bit")

            # Сохраняем размеры для использования в update_mesh
            self.h = h
            self.w = w
            
            self.update_mesh(reset_camera=True)

    def update_mesh(self, reset_camera=False):
        if self.image is None:
            return

        # Получаем коэффициенты
        wr = self.sliders['Red'].value() / 100.0
        wg = self.sliders['Green'].value() / 100.0
        wb = self.sliders['Blue'].value() / 100.0
        scale = self.slider_z_scale.value() / 10.0

        # Рассчитываем высоту из каналов RGB
        h_map = (self.image[:,:,0] * wr + 
                 self.image[:,:,1] * wg + 
                 self.image[:,:,2] * wb)
        
        if self.check_invert.isChecked():
            h_map = h_map.max() - h_map

        z_data = h_map * scale

        # Создаем сетку вершин напрямую
        # points - массив координат (N, 3), где N = w*h
        x_coords = np.arange(self.w)
        y_coords = np.arange(self.h)
        xx, yy = np.meshgrid(x_coords, y_coords, indexing='xy')
        
        # Собираем координаты в единый массив точек
        points = np.column_stack([xx.ravel(), yy.ravel(), z_data.ravel()])
        
        # Создаем triangulation вручную - стандартная сетка прямоугольников
        faces = []
        for y in range(self.h - 1):
            for x in range(self.w - 1):
                # Индексы четырех вершин квада
                v0 = y * self.w + x
                v1 = y * self.w + x + 1
                v2 = (y + 1) * self.w + x + 1
                v3 = (y + 1) * self.w + x
                
                # Два треугольника из квада
                faces.append([3, v0, v1, v3])
                faces.append([3, v1, v2, v3])
        
        # Создаем poly data
        grid = pv.PolyData(points, faces)
        
        # Добавляем цвета (напрямую из изображения)
        colors = self.image.reshape(-1, 3)
        grid.point_data['colors'] = colors

        # Рендеринг
        cam_pos = self.plotter.camera_position
        
        self.plotter.clear()
        self.plotter.add_mesh(
            grid, 
            scalars='colors', 
            rgb=True, 
            show_edges=False, 
            smooth_shading=True,
            interpolation='pbr',
            metallic=0.5,
            roughness=0.5
        )
        
        self.plotter.enable_eye_dome_lighting()
        
        if reset_camera:
            self.plotter.reset_camera()
            # Фиксируем ось Z вертикально
            cam = self.plotter.camera
            cam.SetViewUp(0, 0, 1)
        else:
            cam = self.plotter.camera
            cam.SetViewUp(0, 0, 1)
            self.plotter.camera_position = cam_pos

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    # Установка стиля (опционально)
    app.setStyle("Fusion")
    
    window = LSM3DVisualizer()
    window.show()
    sys.exit(app.exec_())