import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QLineEdit, QMainWindow)
from PyQt5.QtGui import QPainter, QPen, QColor, QMouseEvent
from PyQt5.QtCore import Qt, QPoint, pyqtSignal

class DrawingCanvas(QWidget):
    """
    Виджет для рисования, который отслеживает клики мыши
    и отображает соединенные линии.
    """
    points_changed = pyqtSignal() 

    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = []
        self.setMinimumSize(400, 400) 
        self.setStyleSheet("background-color: white; border: 1px solid black;")

    def mousePressEvent(self, event: QMouseEvent):
        """
        Обрабатывает клик мыши:
        - Левый клик: добавляет точку.
        - Правый клик: удаляет последнюю точку.
        """
        if event.button() == Qt.LeftButton:
            self.points.append(event.pos())
            self.points_changed.emit() 
            self.update()
        elif event.button() == Qt.RightButton:
            if self.points:
                self.points.pop()
                self.points_changed.emit() 
                self.update()

    def paintEvent(self, event):
        """Отрисовывает все точки и линии."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        pen_line = QPen(QColor(0, 0, 0), 2, Qt.SolidLine)
        painter.setPen(pen_line)

        if len(self.points) > 1:
            for i in range(len(self.points) - 1):
                painter.drawLine(self.points[i], self.points[i+1])

        pen_point = QPen(QColor(255, 0, 0), 5, Qt.SolidLine)
        painter.setPen(pen_point)
        
        for point in self.points:
            painter.drawPoint(point)
            
    def clear_points(self):
        """Очищает список точек."""
        self.points = []
        self.points_changed.emit() 
        self.update()


class CoordinateGeneratorApp(QMainWindow):
    """
    Основное окно приложения, управляющее UI и логикой преобразования координат.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt5 Line Drawing & Coordinate Generator (with Offset)")
        self.setGeometry(100, 100, 800, 600)
        
        # Диапазоны по умолчанию
        self.x_range = (0, 400)
        self.y_range = (0, 400)
        # Смещение по умолчанию
        self.x_offset = 0 
        self.y_offset = 0

        # Настройка главного макета
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # --- Создание всех виджетов ---
        control_panel = QVBoxLayout()
        control_widget = QWidget()
        control_widget.setLayout(control_panel)
        control_widget.setFixedWidth(300)

        # Поля для ввода диапазона X
        control_panel.addWidget(QLabel("Диапазон X (мин, макс):"))
        self.x_min_input = QLineEdit("0")
        self.x_max_input = QLineEdit("400")
        x_range_layout = QHBoxLayout()
        x_range_layout.addWidget(self.x_min_input)
        x_range_layout.addWidget(self.x_max_input)
        control_panel.addLayout(x_range_layout)

        # Поля для ввода диапазона Y
        control_panel.addWidget(QLabel("Диапазон Y (мин, макс):"))
        self.y_min_input = QLineEdit("0")
        self.y_max_input = QLineEdit("400")
        y_range_layout = QHBoxLayout()
        y_range_layout.addWidget(self.y_min_input)
        y_range_layout.addWidget(self.y_max_input)
        control_panel.addLayout(y_range_layout)
        
        # 🌟 НОВЫЕ ПОЛЯ для СМЕЩЕНИЯ (OFFSET) X и Y
        control_panel.addWidget(QLabel("Смещение X и Y:"))
        self.x_offset_input = QLineEdit("0")
        self.y_offset_input = QLineEdit("0")
        offset_layout = QHBoxLayout()
        offset_layout.addWidget(QLabel("X:"))
        offset_layout.addWidget(self.x_offset_input)
        offset_layout.addWidget(QLabel("Y:"))
        offset_layout.addWidget(self.y_offset_input)
        control_panel.addLayout(offset_layout)
        # 🌟 КОНЕЦ НОВЫХ ПОЛЕЙ
        
        # Кнопка очистки
        clear_button = QPushButton("Очистить поле")
        clear_button.clicked.connect(self.clear_canvas_and_code)
        control_panel.addWidget(clear_button)

        control_panel.addStretch(1)

        # Поле для вывода кода
        control_panel.addWidget(QLabel("Координатный код (SEQ,x1,y1;x2,y2;...):"))
        self.code_output = QLineEdit()
        self.code_output.setReadOnly(True)
        control_panel.addWidget(self.code_output)

        main_layout.addWidget(control_widget)

        # --- Правая часть: Поле для рисования ---
        self.drawing_canvas = DrawingCanvas(self) 
        main_layout.addWidget(self.drawing_canvas)
        
        # --- Инициализация и привязка событий ---
        
        # Привязка сигнала холста
        self.drawing_canvas.points_changed.connect(self.update_coordinate_code)

        # Привязываем события изменения текста для обновления диапазона
        self.x_min_input.textChanged.connect(self.update_parameters)
        self.x_max_input.textChanged.connect(self.update_parameters)
        self.y_min_input.textChanged.connect(self.update_parameters)
        self.y_max_input.textChanged.connect(self.update_parameters)
        
        # 🌟 Привязываем события изменения текста для обновления смещения
        self.x_offset_input.textChanged.connect(self.update_parameters)
        self.y_offset_input.textChanged.connect(self.update_parameters)
        # 🌟 Заменяем update_ranges на более общий update_parameters
        
        self.update_parameters() 


    def update_parameters(self):
        """
        Обновляет внутренние диапазоны X, Y и смещения X, Y из полей ввода
        и вызывает обновление координатного кода.
        """
        try:
            # Обновление диапазонов
            x_min = int(self.x_min_input.text())
            x_max = int(self.x_max_input.text())
            y_min = int(self.y_min_input.text())
            y_max = int(self.y_max_input.text())
            self.x_range = (x_min, x_max)
            self.y_range = (y_min, y_max)
            
            # 🌟 Обновление смещений
            self.x_offset = int(self.x_offset_input.text())
            self.y_offset = int(self.y_offset_input.text())

        except ValueError:
            # Игнорируем ошибку, если в полях ввода не целые числа
            return
        
        # Обновляем код, используя новые параметры
        self.update_coordinate_code()

    def clear_canvas_and_code(self):
        """Очищает холст и поле вывода кода."""
        self.drawing_canvas.clear_points()

    def transform_coordinates(self, point: QPoint) -> tuple[int, int]:
        """
        Преобразует экранные координаты (пиксели) в заданный
        координатный диапазон с учетом инверсии оси Y и СМЕЩЕНИЯ.
        """
        canvas_width = self.drawing_canvas.width()
        canvas_height = self.drawing_canvas.height()
        px = point.x()
        py = point.y()
        x_min, x_max = self.x_range
        y_min, y_max = self.y_range

        if canvas_width <= 0 or canvas_height <= 0:
            return 0, 0

        # --- Преобразование X ---
        transformed_x = x_min + (x_max - x_min) * px / canvas_width
        # 🌟 Применение смещения X
        final_x = transformed_x + self.x_offset

        # --- Преобразование Y (с инверсией) ---
        inverted_py = canvas_height - py 
        transformed_y = y_min + (y_max - y_min) * inverted_py / canvas_height
        # 🌟 Применение смещения Y
        final_y = transformed_y + self.y_offset

        # Возвращаем целые числа
        return round(final_x), round(final_y)

    def update_coordinate_code(self):
        """
        Генерирует и отображает координатный код на основе
        текущих точек, диапазонов и смещений.
        """
        points = self.drawing_canvas.points 
        
        if not points:
            self.code_output.setText("SEQ,")
            return

        transformed_coords = [self.transform_coordinates(p) for p in points]
        coord_string = ";".join(f"{x},{y}" for x, y in transformed_coords)
        final_code = f"SEQ,{coord_string}"
        
        self.code_output.setText(final_code)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = CoordinateGeneratorApp()
    window.show()
    sys.exit(app.exec_())