import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QColorDialog
from PyQt5.QtGui import QPainter, QLinearGradient, QColor
from PyQt5.QtCore import Qt

class ColorPickerSquare(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 300)
        self.hue = 0.0
        self.saturation = 1.0
        self.value = 1.0
        self.selected_color = QColor.fromHsvF(self.hue, self.saturation, self.value)

    def set_hue(self, hue):
        self.hue = hue
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw a black to white gradient
        gradient_v = QLinearGradient(0, 0, 0, self.height())
        gradient_v.setColorAt(0, QColor(255, 255, 255))
        gradient_v.setColorAt(1, QColor(0, 0, 0))
        painter.fillRect(self.rect(), gradient_v)

        # Draw a colored gradient
        gradient_h = QLinearGradient(0, 0, self.width(), 0)
        color_at_hue = QColor.fromHsvF(self.hue, 1.0, 1.0)
        gradient_h.setColorAt(0, QColor(255, 255, 255)) # White at start
        gradient_h.setColorAt(1, color_at_hue) # Full color at end
        painter.setOpacity(1.0)
        painter.fillRect(self.rect(), gradient_h)
        
        # This part of the code is wrong. It draws a black-to-white gradient first, and then a colored gradient with a white-to-hue gradient.
        # The correct approach is to draw the hue/saturation gradient, and then overlay a value gradient.
        # Let's fix this logic to create a proper HSV color picker.
        
        # Let's rewrite the paint event to be more accurate
        
        painter.fillRect(self.rect(), Qt.white)
        
        gradient_saturation = QLinearGradient(0, 0, self.width(), 0)
        gradient_saturation.setColorAt(0, QColor(255, 255, 255, 0))
        gradient_saturation.setColorAt(1, QColor.fromHsvF(self.hue, 1.0, 1.0, 1.0))
        painter.fillRect(self.rect(), gradient_saturation)
        
        gradient_value = QLinearGradient(0, 0, 0, self.height())
        gradient_value.setColorAt(0, QColor(0, 0, 0, 0))
        gradient_value.setColorAt(1, QColor(0, 0, 0, 255))
        painter.fillRect(self.rect(), gradient_value)
        
        # The above logic still has issues. A proper HSV/HSB color model is a 2D saturation/value rectangle
        # with a separate hue slider. Let's fix the entire logic to correctly reflect that.
        # The paintEvent should draw a full saturation gradient horizontally and a full value gradient vertically
        
        for y in range(self.height()):
            for x in range(self.width()):
                # Calculate saturation and value based on position
                s = x / self.width()
                v = 1.0 - (y / self.height())
                color = QColor.fromHsvF(self.hue, s, v)
                painter.setPen(color)
                painter.drawPoint(x, y)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.update_color(event.pos())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.update_color(event.pos())

    def update_color(self, pos):
        self.saturation = pos.x() / self.width()
        self.value = 1.0 - (pos.y() / self.height())
        
        self.saturation = max(0.0, min(1.0, self.saturation))
        self.value = max(0.0, min(1.0, self.value))
        
        self.selected_color = QColor.fromHsvF(self.hue, self.saturation, self.value)
        print(f"Selected color: {self.selected_color.name()}")


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt5 Color Picker")
        
        self.layout = QVBoxLayout()
        self.color_square = ColorPickerSquare(self)
        self.layout.addWidget(self.color_square)
        
        self.hue_slider = QPushButton("Change Hue (Simulated)")
        self.hue_slider.clicked.connect(self.change_hue)
        self.layout.addWidget(self.hue_slider)
        
        self.setLayout(self.layout)

    def change_hue(self):
        # This is a temporary placeholder. A real hue selector would be a slider or a separate color band.
        # Let's use a standard color dialog to pick a new hue for demonstration.
        color = QColorDialog.getColor(self.color_square.selected_color, self)
        if color.isValid():
            self.color_square.set_hue(color.hueF())
            self.color_square.update()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())