import sys
import math
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel, QFrame, QButtonGroup, QSizePolicy,
    QCheckBox, QColorDialog
)
from PyQt5.QtGui import QPainter, QPen, QColor, QPalette, QPainterPath, QLinearGradient
from PyQt5.QtCore import Qt, QPointF, QRectF

# --- Класс для генерации фрактала ---
class FractalGenerator:
    """
    Класс для генерации фракталов на основе заданного "ростка".
    """
    def __init__(self):
        self.sprout_points = []
        self.sprout_edges = []
        self.root_index = -1
        self.tip_indices = set()
        self.iteration_data = []

    def set_sprout_data(self, points: list[QPointF], edges: list[tuple], root_idx: int, tip_indices: set):
        self.sprout_points = points
        self.sprout_edges = edges
        self.root_index = root_idx
        self.tip_indices = tip_indices

    def generate(self, iterations: int, user_scale_factor: float, base_thickness: float, gradient_thickness_enabled: bool, color_mode_enabled: bool, line_color: QColor) -> list[list[dict]]:
        if self.root_index == -1 or not self.tip_indices or not self.sprout_edges:
            return []

        self.iteration_data = []
        
        # Список цветов для итераций
        colors = [
            QColor(255, 105, 180),  # Розовый
            QColor(255, 140, 0),    # Оранжевый
            QColor(255, 255, 0),    # Желтый
            QColor(50, 205, 50),    # Лайм
            QColor(0, 191, 255),    # Голубой
            QColor(138, 43, 226),   # Сиреневый
        ]

        # Первая итерация: сам росток
        current_parts = [
            {'points': self.sprout_points,
             'edges': self.sprout_edges,
             'tip_indices': self.tip_indices,
             'root_index': self.root_index,
             'current_scale_factor': 1.0,
             'current_thickness': base_thickness}
        ]

        # Определяем начальные цвета для первой итерации
        start_color_first_iter = line_color
        end_color_first_iter = colors[0] if color_mode_enabled else line_color

        initial_sprout_data = self._calculate_segment_attributes(
            sprout_points=current_parts[0]['points'],
            sprout_edges=current_parts[0]['edges'],
            start_point_idx=current_parts[0]['root_index'],
            start_thickness=base_thickness,
            scale_factor=user_scale_factor,
            gradient_thickness_enabled=gradient_thickness_enabled,
            start_color=start_color_first_iter,
            end_color_next_iter=end_color_first_iter,
            color_mode_enabled=color_mode_enabled
        )
        self.iteration_data.append(initial_sprout_data)

        for i in range(iterations - 1):
            next_parts = []
            iteration_polygons = []
            
            # Определяем цвета для текущей и следующей итерации
            current_iter_color = colors[i % len(colors)]
            next_iter_color = colors[(i + 1) % len(colors)] if (i + 1) < len(colors) else current_iter_color

            for part in current_parts:
                for tip_idx in part['tip_indices']:
                    parent_branch_start = None
                    for s_idx, e_idx in part['edges']:
                        if e_idx == tip_idx:
                            parent_branch_start = part['points'][s_idx]
                            break

                    if parent_branch_start is None:
                        continue

                    parent_tip_point = part['points'][tip_idx]

                    new_scale_factor = part['current_scale_factor'] * user_scale_factor
                    
                    final_thickness_of_parent = self._get_final_thickness_for_tip(self.iteration_data[i], parent_tip_point)
                    final_color_of_parent = self._get_final_color_for_tip(self.iteration_data[i], parent_tip_point)

                    next_base_thickness = final_thickness_of_parent
                    next_base_color = final_color_of_parent

                    new_sprout_data = self._transform_sprout(
                        self.sprout_points,
                        self.sprout_edges,
                        self.root_index,
                        self.tip_indices,
                        parent_tip_point,
                        parent_branch_start,
                        new_scale_factor
                    )

                    if new_sprout_data:
                        new_sprout_data['current_scale_factor'] = new_scale_factor
                        new_sprout_data['current_thickness'] = next_base_thickness
                        next_parts.append(new_sprout_data)
                        
                        segment_data = self._calculate_segment_attributes(
                            sprout_points=new_sprout_data['points'],
                            sprout_edges=new_sprout_data['edges'],
                            start_point_idx=new_sprout_data['root_index'],
                            start_thickness=next_base_thickness,
                            scale_factor=user_scale_factor,
                            gradient_thickness_enabled=gradient_thickness_enabled,
                            start_color=next_base_color,
                            end_color_next_iter=next_iter_color,
                            color_mode_enabled=color_mode_enabled
                        )
                        iteration_polygons.extend(segment_data)

            current_parts = next_parts
            if iteration_polygons:
                self.iteration_data.append(iteration_polygons)

        return self.iteration_data

    def _get_final_thickness_for_tip(self, line_data_list, tip_point):
        """
        Ищет конечную толщину линии, которая заканчивается в заданной точке.
        Используется для передачи толщины от родительской ветки к дочерней.
        """
        for line_data in line_data_list:
            if line_data['p2'] == tip_point:
                return line_data['end_thickness']
        return 0
    
    def _get_final_color_for_tip(self, line_data_list, tip_point):
        """
        Ищет конечный цвет линии, которая заканчивается в заданной точке.
        """
        for line_data in line_data_list:
            if line_data['p2'] == tip_point:
                return line_data['end_color']
        return QColor()

    def _calculate_segment_attributes(self, sprout_points: list[QPointF], sprout_edges: list[tuple], start_point_idx: int, start_thickness: float, scale_factor: float, gradient_thickness_enabled: bool, start_color: QColor, end_color_next_iter: QColor, color_mode_enabled: bool) -> list[dict]:
        """
        Рекурсивно обходит росток, вычисляя градиентную толщину и цвет для каждого сегмента.
        """
        segment_data = []
        adj = {i: [] for i in range(len(sprout_points))}
        for s, e in sprout_edges:
            adj[s].append(e)

        queue = [(start_point_idx, start_thickness, start_color)]
        visited = {start_point_idx}

        while queue:
            current_idx, current_thickness, current_color = queue.pop(0)

            children_edges = [(s, e) for s, e in sprout_edges if s == current_idx]
            
            num_segments = len(sprout_edges) # Это не совсем корректно, лучше посчитать реальное количество
            branch_index = 0

            for s_idx, e_idx in children_edges:
                if e_idx not in visited:
                    p1 = sprout_points[s_idx]
                    p2 = sprout_points[e_idx]

                    # Вычисление толщины
                    next_thickness = current_thickness
                    if gradient_thickness_enabled:
                        next_thickness = current_thickness * scale_factor

                    # Вычисление цвета
                    next_color = current_color
                    if color_mode_enabled and len(sprout_edges) > 0:
                        # Пропорциональный градиент по количеству сегментов
                        # Используем round(), чтобы получить целые числа для QColor
                        next_color = QColor(
                            int(round(current_color.red() + (end_color_next_iter.red() - current_color.red()) / len(sprout_edges))),
                            int(round(current_color.green() + (end_color_next_iter.green() - current_color.green()) / len(sprout_edges))),
                            int(round(current_color.blue() + (end_color_next_iter.blue() - current_color.blue()) / len(sprout_edges)))
                        )

                    segment_data.append(self._get_line_data(p1, p2, current_thickness, next_thickness, current_color, next_color))
                    queue.append((e_idx, next_thickness, next_color))
                    visited.add(e_idx)

        return segment_data

    def _transform_sprout(self, sprout_points, sprout_edges, root_index, tip_indices, parent_tip_point, parent_branch_start, scale_factor):
        """
        Трансформирует росток, выравнивая его по родительской ветке.
        """
        sprout_root_point = sprout_points[root_index]

        # Вычисляем углы родительской ветки
        dx_parent = parent_tip_point.x() - parent_branch_start.x()
        dy_parent = parent_tip_point.y() - parent_branch_start.y()
        parent_branch_angle = math.degrees(math.atan2(-dy_parent, dx_parent))

        rotation_angle = parent_branch_angle

        transformed_points = []
        angle_rad = math.radians(rotation_angle)
        cos_angle = math.cos(angle_rad)
        sin_angle = math.sin(angle_rad)

        for point in sprout_points:
            translated_x = point.x() - sprout_root_point.x()
            translated_y = point.y() - sprout_root_point.y()

            rotated_x = translated_x * sin_angle - translated_y * cos_angle
            rotated_y = translated_x * cos_angle + translated_y * sin_angle

            scaled_x = rotated_x * scale_factor
            scaled_y = rotated_y * scale_factor

            final_point = QPointF(scaled_x + parent_tip_point.x(), scaled_y + parent_tip_point.y())
            transformed_points.append(final_point)

        new_sprout_data = {
            'points': transformed_points,
            'edges': sprout_edges,
            'tip_indices': tip_indices,
            'root_index': root_index
        }
        return new_sprout_data

    def _get_line_data(self, p1: QPointF, p2: QPointF, start_thickness: float, end_thickness: float, start_color: QColor, end_color: QColor) -> dict:
        """
        Возвращает словарь с данными о линии, включая начальную и конечную точки, толщины и цвета.
        """
        return {
            'p1': p1,
            'p2': p2,
            'start_thickness': start_thickness,
            'end_thickness': end_thickness,
            'start_color': start_color,
            'end_color': end_color
        }

# --- Виджет для отображения фрактала ---
class FractalViewWidget(QWidget):
    """
    Виджет для отрисовки сгенерированного фрактала.
    """
    def __init__(self, background_color: QColor, line_color: QColor, parent=None):
        super().__init__(parent)
        self.fractal_parts = []
        self.message = "Нарисуйте росток слева и выберите корешок и кончики"
        self.color_mode = False
        self.gradient_thickness_enabled = False
        self.background_color = background_color
        self.line_color = line_color
        self.set_background_color(self.background_color)

    def set_fractal_parts(self, parts: list[list[dict]], message: str = None):
        self.fractal_parts = parts
        self.message = message
        self.update()

    def set_color_mode(self, checked):
        self.color_mode = checked
        self.update()

    def set_gradient_thickness_enabled(self, checked):
        self.gradient_thickness_enabled = checked
        self.update()

    def set_background_color(self, color: QColor):
        """Устанавливает цвет фона."""
        self.background_color = color
        palette = self.palette()
        palette.setColor(QPalette.Background, self.background_color)
        self.setPalette(palette)
        self.update()

    def set_line_color(self, color: QColor):
        """Устанавливает базовый цвет линий."""
        self.line_color = color
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.fillRect(self.rect(), self.background_color)

        bounding_rect = QRectF()
        if self.fractal_parts:
            for iteration_lines_data in self.fractal_parts:
                for line_data in iteration_lines_data:
                    p1 = line_data['p1']
                    p2 = line_data['p2']
                    if bounding_rect.isNull():
                        bounding_rect = QRectF(p1, p2).normalized()
                    else:
                        bounding_rect = bounding_rect.united(QRectF(p1, p2).normalized())

            if not bounding_rect.isNull():
                target_rect = self.rect().adjusted(10, 10, -10, -10)
                scale_x = target_rect.width() / bounding_rect.width() if bounding_rect.width() > 0 else 1
                scale_y = target_rect.height() / bounding_rect.height() if bounding_rect.height() > 0 else 1
                scale_factor = min(scale_x, scale_y) * 0.9

                painter.translate(self.rect().center())
                painter.scale(scale_factor, scale_factor)
                painter.translate(-bounding_rect.center())

        if self.fractal_parts:
            for iteration_lines_data in self.fractal_parts:
                for line_data in iteration_lines_data:
                    p1 = line_data['p1']
                    p2 = line_data['p2']
                    start_thickness = line_data['start_thickness']
                    end_thickness = line_data['end_thickness']
                    
                    start_color = line_data['start_color']
                    end_color = line_data['end_color']
                    
                    if self.gradient_thickness_enabled or self.color_mode:
                        self._draw_gradient_line(painter, p1, p2, start_thickness, end_thickness, start_color, end_color, self.color_mode)
                    else:
                        thickness = (start_thickness + end_thickness) / 2
                        current_color = start_color
                        painter.setPen(QPen(current_color, thickness, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                        painter.drawLine(p1, p2)

                    # Рисуем кружок на корешке
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(start_color)
                    painter.drawEllipse(p1, start_thickness / 2, start_thickness / 2)

                    # Рисуем кружок на конце
                    painter.setBrush(end_color)
                    painter.drawEllipse(p2, end_thickness / 2, end_thickness / 2)
        else:
            if self.message:
                font = painter.font()
                font.setPixelSize(20)
                painter.setFont(font)
                if self.background_color.lightnessF() < 0.5:
                    painter.setPen(QPen(QColor(200, 200, 200)))
                else:
                    painter.setPen(QPen(QColor(100, 100, 100)))
                painter.drawText(self.rect(), Qt.AlignCenter, self.message)

    def _draw_gradient_line(self, painter: QPainter, p1: QPointF, p2: QPointF, start_thickness: float, end_thickness: float, start_color: QColor, end_color: QColor, gradient_color_enabled: bool):
        """
        Отрисовывает линию с градиентной толщиной и/или градиентным цветом.
        """
        if p1 == p2:
            return

        vec = p2 - p1
        length = math.sqrt(vec.x()**2 + vec.y()**2)
        if length == 0: return

        unit_vec = QPointF(vec.x() / length, vec.y() / length)
        perp_vec = QPointF(-unit_vec.y(), unit_vec.x())

        path = QPainterPath()

        p1_left = p1 - perp_vec * (start_thickness / 2)
        p1_right = p1 + perp_vec * (start_thickness / 2)

        p2_left = p2 - perp_vec * (end_thickness / 2)
        p2_right = p2 + perp_vec * (end_thickness / 2)

        path.moveTo(p1_left)
        path.lineTo(p2_left)
        path.lineTo(p2_right)
        path.lineTo(p1_right)
        path.closeSubpath()

        if gradient_color_enabled:
            gradient = QLinearGradient(p1, p2)
            gradient.setColorAt(0, start_color)
            gradient.setColorAt(1, end_color)
            painter.setBrush(gradient)
        else:
            painter.setBrush(start_color)
        
        painter.setPen(Qt.NoPen)
        painter.drawPath(path)

# --- Виджет для редактора "ростка" ---
class SproutEditorWidget(QWidget):
    """
    Виджет для создания, редактирования и удаления геометрии "ростка".
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = []
        self.edges = []
        self.root_index = -1
        self.tip_indices = set()
        self.mode = "add"

        self.last_added_point_index = -1
        self.moving_point_index = -1
        self.generation_callback = None

        self.setMouseTracking(True)
        self.setMinimumSize(200, 200)

        # Возвращен белый цвет фона для редактора
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.Background, QColor(255, 255, 255))
        self.setPalette(palette)
        
    def set_generation_callback(self, callback):
        self.generation_callback = callback

    def clear_sprout(self):
        self.points = []
        self.edges = []
        self.root_index = -1
        self.tip_indices = set()
        self.last_added_point_index = -1
        self.update()
        if self.generation_callback:
            self.generation_callback()

    def set_mode(self, mode):
        self.mode = mode
        self.last_added_point_index = -1
        self.update()
        if self.generation_callback:
            self.generation_callback()

    def mousePressEvent(self, event):
        pos = event.pos()
        point_index = self.get_closest_point_index(pos)

        if event.button() == Qt.LeftButton:
            if self.mode == "add":
                if point_index != -1:
                    self.last_added_point_index = point_index
                else:
                    new_point_index = len(self.points)
                    self.points.append(pos)

                    if self.last_added_point_index != -1:
                        self.edges.append((self.last_added_point_index, new_point_index))

                    self.last_added_point_index = new_point_index

            elif self.mode == "root":
                if point_index != -1:
                    self.root_index = point_index

            elif self.mode == "tip":
                if point_index != -1:
                    if point_index in self.tip_indices:
                        self.tip_indices.remove(point_index)
                    else:
                        self.tip_indices.add(point_index)

            elif self.mode == "move":
                if point_index != -1:
                    self.moving_point_index = point_index

        elif event.button() == Qt.RightButton:
            if point_index != -1:
                self.delete_point(point_index)

        self.update()
        if self.generation_callback:
            self.generation_callback()

    def mouseMoveEvent(self, event):
        if self.moving_point_index != -1:
            self.points[self.moving_point_index] = event.pos()
            self.update()
            if self.generation_callback:
                self.generation_callback()

    def mouseReleaseEvent(self, event):
        self.moving_point_index = -1
        if self.generation_callback:
            self.generation_callback()

    def delete_point(self, index_to_delete):
        self.edges = [(start, end) for start, end in self.edges
                      if start != index_to_delete and end != index_to_delete]

        self.points.pop(index_to_delete)

        self.edges = [(start if start < index_to_delete else start - 1, end if end < index_to_delete else end - 1)
                      for start, end in self.edges]

        if self.root_index > index_to_delete:
            self.root_index -= 1
        elif self.root_index == index_to_delete:
            self.root_index = -1

        new_tip_indices = set()
        for idx in self.tip_indices:
            if idx < index_to_delete:
                new_tip_indices.add(idx)
            elif idx > index_to_delete:
                new_tip_indices.add(idx - 1)
        self.tip_indices = new_tip_indices

        self.last_added_point_index = -1
        self.update()
        if self.generation_callback:
            self.generation_callback()

    def get_closest_point_index(self, pos):
        if not self.points:
            return -1

        min_dist_sq = float('inf')
        closest_index = -1

        for i, point in enumerate(self.points):
            dist_sq = (point.x() - pos.x())**2 + (point.y() - pos.y())**2
            if dist_sq < min_dist_sq and dist_sq < 50:
                min_dist_sq = dist_sq
                closest_index = i
        return closest_index

    def get_sprout_data(self) -> (list, list, int, set):
        return self.points, self.edges, self.root_index, self.tip_indices

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        painter.setPen(QPen(Qt.black, 2))
            
        for start_idx, end_idx in self.edges:
            if 0 <= start_idx < len(self.points) and 0 <= end_idx < len(self.points):
                painter.drawLine(self.points[start_idx], self.points[end_idx])

        for i, point in enumerate(self.points):
            color = Qt.blue
            if i == self.root_index:
                color = Qt.darkGreen
            elif i in self.tip_indices:
                color = Qt.red

            painter.setBrush(color)
            painter.drawEllipse(point, 5, 5)

        if self.mode == "add" and self.last_added_point_index != -1:
            painter.setPen(QPen(Qt.gray, 1, Qt.DashLine))
            painter.drawLine(self.points[self.last_added_point_index], self.mapFromGlobal(self.cursor().pos()))

# --- Виджет с кнопками режимов ---
class SproutSettingsWidget(QWidget):
    def __init__(self, sprout_editor, parent=None):
        super().__init__(parent)
        self.sprout_editor = sprout_editor

        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout = QVBoxLayout(frame)

        modes_layout = QHBoxLayout()
        self.button_group = QButtonGroup(self)

        self.add_button = QPushButton("Ветки")
        self.add_button.setCheckable(True)
        self.add_button.setChecked(True)
        self.button_group.addButton(self.add_button, 0)

        self.root_button = QPushButton("Корешок")
        self.root_button.setCheckable(True)
        self.button_group.addButton(self.root_button, 1)

        self.tip_button = QPushButton("Кончики")
        self.tip_button.setCheckable(True)
        self.button_group.addButton(self.tip_button, 2)

        self.move_button = QPushButton("Переместить")
        self.move_button.setCheckable(True)
        self.button_group.addButton(self.move_button, 3)

        self.button_group.buttonClicked[int].connect(self.on_mode_button_clicked)

        modes_layout.addWidget(self.add_button)
        modes_layout.addWidget(self.root_button)
        modes_layout.addWidget(self.tip_button)
        modes_layout.addWidget(self.move_button)

        layout.addLayout(modes_layout)

        clear_button = QPushButton("Очистить росток")
        clear_button.clicked.connect(self.sprout_editor.clear_sprout)
        layout.addWidget(clear_button)

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(frame)

    def on_mode_button_clicked(self, id):
        if id == 0:
            self.sprout_editor.set_mode("add")
        elif id == 1:
            self.sprout_editor.set_mode("root")
        elif id == 2:
            self.sprout_editor.set_mode("tip")
        elif id == 3:
            self.sprout_editor.set_mode("move")

# --- Главное окно приложения ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Генератор фракталов")
        self.setGeometry(100, 100, 1000, 600)

        self.iterations = 5
        self.scale_factor = 0.5
        self.base_thickness = 2
        # --- ИЗМЕНЕНО: Начальные цвета вынесены в __init__ ---
        self.initial_bg_color = QColor(0, 0, 0)
        self.initial_line_color = QColor(255, 255, 255)
        
        self.fractal_generator = FractalGenerator()
        self.setup_ui()

    def update_iterations(self, value):
        self.iterations = value
        self.iterations_label.setText(str(value))
        self.generate_fractal()

    def update_scale_factor(self, value):
        self.scale_factor = value / 100.0
        self.scale_label.setText(f"{self.scale_factor:.2f}")
        self.generate_fractal()

    def update_base_thickness(self, value):
        self.base_thickness = value
        self.thickness_label.setText(str(value))
        self.generate_fractal()

    def toggle_color_mode(self, checked):
        self.fractal_view.set_color_mode(checked)
        self.generate_fractal()

    def toggle_gradient_thickness(self, checked):
        self.fractal_view.set_gradient_thickness_enabled(checked)
        self.generate_fractal()
    
    def choose_background_color(self):
        """Открывает диалог выбора цвета для фона и обновляет цветной квадрат."""
        color = QColorDialog.getColor(self.fractal_view.background_color, self, "Выбрать цвет фона")
        if color.isValid():
            self.fractal_view.set_background_color(color)
            self.bg_color_square.setStyleSheet(f"background-color: {color.name()}; border: 1px solid gray;")
            self.generate_fractal()

    def choose_line_color(self):
        """Открывает диалог выбора цвета для линий и обновляет цветной квадрат."""
        color = QColorDialog.getColor(self.fractal_view.line_color, self, "Выбрать цвет линии")
        if color.isValid():
            self.fractal_view.set_line_color(color)
            self.line_color_square.setStyleSheet(f"background-color: {color.name()}; border: 1px solid gray;")
            self.generate_fractal()

    def generate_fractal(self):
        points, edges, root_index, tip_indices = self.sprout_editor.get_sprout_data()

        if not edges:
            self.fractal_view.set_fractal_parts([], "Пожалуйста, нарисуйте хотя бы одну ветку.")
            return

        if root_index == -1 and not tip_indices:
            self.fractal_view.set_fractal_parts([], "Пожалуйста, выберите корешок и кончики для ростка.")
            return

        if root_index == -1:
            self.fractal_view.set_fractal_parts([], "Пожалуйста, выберите корешок ростка.")
            return

        if not tip_indices:
            self.fractal_view.set_fractal_parts([], "Пожалуйста, выберите хотя бы один кончик.")
            return

        self.fractal_generator.set_sprout_data(points, edges, root_index, tip_indices)

        fractal_parts = self.fractal_generator.generate(
            self.iterations,
            self.scale_factor,
            self.base_thickness,
            self.gradient_thickness_checkbox.isChecked(),
            self.color_checkbox.isChecked(),
            self.fractal_view.line_color
        )
        self.fractal_view.set_fractal_parts(fractal_parts)

    def setup_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)

        left_panel = QVBoxLayout()
        sprout_editor_frame = QFrame()
        sprout_editor_frame.setFrameShape(QFrame.StyledPanel)
        sprout_editor_frame.setStyleSheet("background-color: white;")
        sprout_editor_layout = QVBoxLayout(sprout_editor_frame)
        sprout_editor_layout.setContentsMargins(0, 0, 0, 0)

        self.sprout_editor = SproutEditorWidget()
        self.sprout_editor.set_generation_callback(self.generate_fractal)
        self.sprout_editor.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)

        sprout_editor_layout.addWidget(self.sprout_editor)
        left_panel.addWidget(sprout_editor_frame, 1)

        sprout_settings = SproutSettingsWidget(self.sprout_editor)
        left_panel.addWidget(sprout_settings)

        settings_frame = QFrame()
        settings_frame.setFrameShape(QFrame.StyledPanel)
        settings_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        settings_layout = QVBoxLayout(settings_frame)

        settings_layout.addWidget(QLabel("Параметры генерации"), alignment=Qt.AlignCenter)

        # --- Итерации ---
        iterations_layout = QHBoxLayout()
        iterations_layout.addWidget(QLabel("Итерации:"))
        self.iterations_slider = QSlider(Qt.Horizontal)
        self.iterations_slider.setRange(0, 30)
        self.iterations_slider.setValue(self.iterations)
        self.iterations_slider.setTickInterval(5)
        self.iterations_slider.setTickPosition(QSlider.TicksBelow)

        slider_style = """
        QSlider::groove:horizontal {
            border: 1px solid #999999;
            height: 8px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0.0 #81c784, stop:0.25 #81c784, stop:0.35 #ff8a65, stop:0.5 #d32f2f);
            margin: 2px 0;
            border-radius: 4px;
        }
        QSlider::handle:horizontal {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #b4b4b4, stop:1 #8f8f8f);
            border: 1px solid #5c5c5c;
            width: 18px;
            margin: -5px 0;
            border-radius: 4px;
        }
        """
        self.iterations_slider.setStyleSheet(slider_style)

        self.iterations_slider.valueChanged.connect(self.update_iterations)
        self.iterations_label = QLabel(str(self.iterations))
        iterations_layout.addWidget(self.iterations_slider)
        iterations_layout.addWidget(self.iterations_label)
        settings_layout.addLayout(iterations_layout)

        # --- Масштаб ---
        scale_layout = QHBoxLayout()
        scale_layout.addWidget(QLabel("Масштаб:"))
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(0, 100)
        self.scale_slider.setValue(50)
        scale_slider_style = """
        QSlider::groove:horizontal {
            border: 1px solid #999999;
            height: 8px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #d32f2f, stop:0.45 #ffffff, stop:0.55 #ffffff, stop:1.0 #81c784);
            margin: 2px 0;
            border-radius: 4px;
        }
        QSlider::handle:horizontal {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #b4b4b4, stop:1 #8f8f8f);
            border: 1px solid #5c5c5c;
            width: 18px;
            margin: -5px 0;
            border-radius: 4px;
        }
        """
        self.scale_slider.setStyleSheet(scale_slider_style)
        self.scale_slider.valueChanged.connect(self.update_scale_factor)
        self.scale_label = QLabel(f"{self.scale_factor:.2f}")
        scale_layout.addWidget(self.scale_slider)
        scale_layout.addWidget(self.scale_label)
        settings_layout.addLayout(scale_layout)

        # --- Базовая толщина ---
        thickness_layout = QHBoxLayout()
        thickness_layout.addWidget(QLabel("Толщина:"))
        self.thickness_slider = QSlider(Qt.Horizontal)
        self.thickness_slider.setRange(1, 50)
        self.thickness_slider.setValue(self.base_thickness)
        self.thickness_slider.valueChanged.connect(self.update_base_thickness)
        self.thickness_label = QLabel(str(self.base_thickness))
        thickness_layout.addWidget(self.thickness_slider)
        thickness_layout.addWidget(self.thickness_label)
        settings_layout.addLayout(thickness_layout)

        # --- Цветной режим ---
        self.color_checkbox = QCheckBox("Градиентный цвет")
        self.color_checkbox.stateChanged.connect(self.toggle_color_mode)
        settings_layout.addWidget(self.color_checkbox)

        # --- Градиентная толщина ---
        self.gradient_thickness_checkbox = QCheckBox("Градиентная толщина")
        self.gradient_thickness_checkbox.stateChanged.connect(self.toggle_gradient_thickness)
        settings_layout.addWidget(self.gradient_thickness_checkbox)
        
        # --- КНОПКИ С ЦВЕТНЫМИ КВАДРАТАМИ ---
        color_buttons_layout = QHBoxLayout()

        bg_color_layout = QHBoxLayout()
        self.choose_bg_color_button = QPushButton("Цвет фона")
        self.choose_bg_color_button.clicked.connect(self.choose_background_color)
        self.bg_color_square = QLabel()
        self.bg_color_square.setFixedSize(20, 20)
        bg_color_layout.addWidget(self.choose_bg_color_button)
        bg_color_layout.addWidget(self.bg_color_square)

        line_color_layout = QHBoxLayout()
        self.choose_line_color_button = QPushButton("Цвет линии")
        self.choose_line_color_button.clicked.connect(self.choose_line_color)
        self.line_color_square = QLabel()
        self.line_color_square.setFixedSize(20, 20)
        line_color_layout.addWidget(self.choose_line_color_button)
        line_color_layout.addWidget(self.line_color_square)

        color_buttons_layout.addLayout(bg_color_layout)
        color_buttons_layout.addLayout(line_color_layout)
        settings_layout.addLayout(color_buttons_layout)

        left_panel.addWidget(settings_frame)

        right_panel = QVBoxLayout()
        fractal_view_frame = QFrame()
        fractal_view_frame.setFrameShape(QFrame.StyledPanel)
        fractal_view_frame.setStyleSheet("background-color: black;")
        fractal_view_layout = QVBoxLayout(fractal_view_frame)
        fractal_view_layout.setContentsMargins(0, 0, 0, 0)

        # --- ИЗМЕНЕНО: FractalViewWidget создается с начальными цветами ---
        self.fractal_view = FractalViewWidget(self.initial_bg_color, self.initial_line_color)
        self.fractal_view.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        fractal_view_layout.addWidget(self.fractal_view)

        right_panel.addWidget(fractal_view_frame, 1)

        main_layout.addLayout(left_panel, 1)
        main_layout.addLayout(right_panel, 2)
        
        # --- ИЗМЕНЕНО: Установка стилей для квадратиков после создания fractal_view ---
        self.bg_color_square.setStyleSheet(f"background-color: {self.fractal_view.background_color.name()}; border: 1px solid gray;")
        self.line_color_square.setStyleSheet(f"background-color: {self.fractal_view.line_color.name()}; border: 1px solid gray;")

        self.generate_fractal()

# --- Точка входа в приложение ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())