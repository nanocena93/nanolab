import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QSplitter,
                             QHBoxLayout, QVBoxLayout, QLabel, QMenu, QAction,
                             QInputDialog)
from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import QPainter, QPen, QColor, QBrush, QMouseEvent, QKeyEvent

# --- Класс для представления сокета ---
class NodeSocket:
    def __init__(self, parent_node, is_input, index):
        self.parent_node = parent_node
        self.is_input = is_input
        self.index = index
        self.color = QColor(255, 255, 255)
        self.connections = []

    def get_pos(self):
        """Вычисляет позицию сокета на ноде."""
        if self.is_input:
            x = self.parent_node.pos.x()
            y = self.parent_node.pos.y() + 20 + self.index * 20
        else:
            x = self.parent_node.pos.x() + self.parent_node.size[0]
            y = self.parent_node.pos.y() + 20 + self.index * 20
        return QPointF(x, y)

# --- Класс для представления связи ---
class NodeConnection:
    def __init__(self, from_socket, to_socket):
        self.from_socket = from_socket
        self.to_socket = to_socket

# --- Класс для представления параметра ноды ---
class NodeParameter:
    def __init__(self, name, value):
        self.name = name
        self.value = value

# --- Класс для представления ноды ---
class Node:
    def __init__(self, name, x, y):
        self.name = name
        self.pos = QPointF(x, y)
        self.size = (150, 60)
        self.is_selected = False
        self.color = QColor(100, 100, 100)
        self.parameters = []
        
        self.inputs = [NodeSocket(self, is_input=True, index=0)]
        self.outputs = [NodeSocket(self, is_input=False, index=0)]
        
        # Задаем сокеты и параметры в зависимости от типа ноды
        if name == "Росток":
            self.inputs = []
            self.parameters.append(NodeParameter("Длина", 50))
            self.parameters.append(NodeParameter("Толщина", 2))
        elif name == "Рост":
            self.parameters.append(NodeParameter("Прирост", 20))
            self.parameters.append(NodeParameter("Изгиб", 0))
        elif name == "Разветвление":
            self.parameters.append(NodeParameter("Угол", 45))
            self.parameters.append(NodeParameter("Шанс", 0.5))
            self.outputs.append(NodeSocket(self, is_input=False, index=1))
        elif name == "Деформация":
            self.parameters.append(NodeParameter("Сила", 1.0))
        elif name == "Листья":
            self.parameters.append(NodeParameter("Плотность", 10))
        elif name == "Цветы":
            self.parameters.append(NodeParameter("Размер", 15))
        elif name == "Объединение":
            self.inputs.append(NodeSocket(self, is_input=True, index=1))
        elif name == "Результат":
            self.outputs = []

# --- Класс для нодового редактора ---
class NodeEditorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.nodes = []
        self.connections = []
        self.selected_node = None
        self.drag_start_pos = QPointF()
        self.drag_socket = None
        self.drag_line_pos = None

    def paintEvent(self, event):
        """Отрисовка всех нод, сокетов и связей."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        painter.fillRect(self.rect(), QColor(240, 240, 240))
        
        # Рисуем связи
        painter.setPen(QPen(QColor(150, 150, 150), 3))
        for conn in self.connections:
            start_pos = conn.from_socket.get_pos()
            end_pos = conn.to_socket.get_pos()
            painter.drawLine(start_pos, end_pos)

        # Рисуем линию при перетаскивании сокета
        if self.drag_socket and self.drag_line_pos:
            painter.setPen(QPen(QColor(255, 255, 0), 2))
            painter.drawLine(self.drag_socket.get_pos(), self.drag_line_pos)

        # Рисуем ноды
        for node in self.nodes:
            pen_color = QColor(255, 255, 0) if node.is_selected else QColor(200, 200, 200)
            painter.setPen(QPen(pen_color, 2 if node.is_selected else 1))
            painter.setBrush(node.color)
            
            x, y, w, h = int(node.pos.x()), int(node.pos.y()), int(node.size[0]), int(node.size[1])
            painter.drawRect(x, y, w, h)
            
            painter.setPen(QPen(Qt.white))
            painter.drawText(x + 10, y + 15, node.name)
            
            # Рисуем параметры
            for i, param in enumerate(node.parameters):
                painter.setPen(QPen(QColor(25, 25, 25))) # Цвет для текста
                text = f"{param.name}: {param.value}"
                painter.drawText(x + 10, y + 40 + i * 20, text)
            
            # Рисуем сокеты
            for socket in node.inputs + node.outputs:
                socket_pos = socket.get_pos()
                painter.setPen(QPen(QColor(200, 200, 200)))
                painter.setBrush(QBrush(socket.color))
                painter.drawEllipse(int(socket_pos.x()) - 5, int(socket_pos.y()) - 5, 10, 10)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.selected_node = None
            self.drag_socket = None

            for node in self.nodes:
                for socket in node.inputs + node.outputs:
                    socket_pos = socket.get_pos()
                    if QRectF(socket_pos.x() - 5, socket_pos.y() - 5, 10, 10).contains(event.pos()):
                        self.drag_socket = socket
                        self.drag_line_pos = event.pos()
                        self.update()
                        return
            
            for node in self.nodes:
                if QRectF(node.pos.x(), node.pos.y(), node.size[0], node.size[1]).contains(event.pos()):
                    self.selected_node = node
                    node.is_selected = True
                    self.drag_start_pos = event.pos() - node.pos
                else:
                    node.is_selected = False
            self.update()

        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.pos())
    
    def mouseMoveEvent(self, event: QMouseEvent):
        if self.selected_node and event.buttons() == Qt.LeftButton:
            self.selected_node.pos = event.pos() - self.drag_start_pos
            self.update()
        
        if self.drag_socket:
            self.drag_line_pos = event.pos()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if self.drag_socket:
            for node in self.nodes:
                for socket in node.inputs + node.outputs:
                    socket_pos = socket.get_pos()
                    if QRectF(socket_pos.x() - 5, socket_pos.y() - 5, 10, 10).contains(event.pos()):
                        if self.drag_socket.is_input != socket.is_input and self.drag_socket.parent_node != socket.parent_node:
                            is_already_connected = False
                            for conn in self.connections:
                                if (conn.from_socket == self.drag_socket and conn.to_socket == socket) or \
                                   (conn.to_socket == self.drag_socket and conn.from_socket == socket):
                                    is_already_connected = True
                                    break
                            
                            if not is_already_connected:
                                new_connection = NodeConnection(self.drag_socket, socket) if not self.drag_socket.is_input else NodeConnection(socket, self.drag_socket)
                                self.connections.append(new_connection)
                                self.drag_socket.connections.append(new_connection)
                                socket.connections.append(new_connection)

        self.drag_start_pos = QPointF()
        self.drag_socket = None
        self.drag_line_pos = None
        self.update()

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Delete or event.key() == Qt.Key_Backspace:
            if self.selected_node:
                self.nodes.remove(self.selected_node)
                self.connections = [conn for conn in self.connections if conn.from_socket.parent_node != self.selected_node and conn.to_socket.parent_node != self.selected_node]
                self.selected_node = None
                self.update()
    
    def show_context_menu(self, position):
        context_menu = QMenu(self)

        # Подменю для создания нод
        create_node_menu = QMenu("Создать ноду", self)
        node_types = ["Росток", "Рост", "Разветвление", "Деформация", 
                      "Листья", "Цветы", "Объединение", "Результат"]
        for node_type in node_types:
            action = QAction(node_type, self)
            action.triggered.connect(lambda checked, name=node_type: self.create_node_at_pos(name, position))
            create_node_menu.addAction(action)
        context_menu.addMenu(create_node_menu)

        if self.selected_node and self.selected_node.parameters:
            context_menu.addSeparator()
            # Подменю для параметров
            params_menu = QMenu("Параметры", self)
            for param in self.selected_node.parameters:
                action = QAction(f"{param.name}: {param.value}", self)
                action.triggered.connect(lambda checked, p=param: self.edit_parameter(p))
                params_menu.addAction(action)
            context_menu.addMenu(params_menu)

        context_menu.exec_(self.mapToGlobal(position))
    
    def edit_parameter(self, param):
        """Открывает диалог для изменения значения параметра."""
        text, ok = QInputDialog.getText(self, "Изменить параметр", f"Новое значение для {param.name}:", text=str(param.value))
        if ok:
            try:
                new_value = float(text)
                param.value = new_value
                self.update()
            except ValueError:
                pass # Пропускаем, если введено некорректное значение

    def create_node_at_pos(self, name, position):
        new_node = Node(name, position.x(), position.y())
        self.nodes.append(new_node)
        self.update()

# --- Виджет для отображения результата ---
class PlantRenderWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        info_label = QLabel("Здесь будет изображение растения", self)
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setStyleSheet("color: black; font-size: 20px;")
        layout.addWidget(info_label)

# --- Главное окно приложения ---
class PlantGeneratorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Нодовый генератор растений")
        self.setGeometry(100, 100, 1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        splitter = QSplitter(Qt.Horizontal)
        
        self.node_editor_widget = NodeEditorWidget()
        self.render_widget = PlantRenderWidget()
        
        splitter.addWidget(self.node_editor_widget)
        splitter.addWidget(self.render_widget)
        
        self.node_editor_widget.setStyleSheet("border: 2px solid #555555;")
        self.render_widget.setStyleSheet("border: 2px solid #555555;")
        
        splitter.setSizes([800, 400])

        main_layout = QHBoxLayout(central_widget)
        main_layout.addWidget(splitter)
        
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PlantGeneratorWindow()
    window.show()
    sys.exit(app.exec_())