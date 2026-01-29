import sys
import serial
import serial.tools.list_ports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QLineEdit, QLabel, QTextEdit, QGroupBox,
    QGridLayout, QSpinBox, QMessageBox, QTabWidget, QSlider, QRadioButton,
    QFileDialog, QCheckBox
)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QPixmap, QImage
import numpy as np
import threading
from datetime import datetime

# --- 1. Поток для чтения данных из Serial Port ---
class SerialReaderThread(QThread):
    log_signal = pyqtSignal(str)
    scan_status_signal = pyqtSignal(str, str)  # SCAN_START/END status

    def __init__(self, port, baudrate):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.is_running = True
        self.scan_data_buffer = []
        self.buffer_lock = threading.Lock()
        self.line_buffer = ""

    def run(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=0.1)
            self.log_signal.emit(f"✅ Serial port opened: {self.port} @ {self.baudrate}")
            while self.is_running:
                if self.ser.in_waiting:
                    raw_bytes = self.ser.read(self.ser.in_waiting)
                    decoded_chunk = raw_bytes.decode('utf-8', errors='ignore')
                    self.line_buffer += decoded_chunk
                    while '\n' in self.line_buffer:
                        line, self.line_buffer = self.line_buffer.split('\n', 1)
                        line = line.strip()
                        if line:
                            self.process_line(line)
                QThread.msleep(1)
        except serial.SerialException as e:
            self.log_signal.emit(f"❌ ERROR: Serial port error: {e}")
        except Exception as e:
            self.log_signal.emit(f"❌ ERROR: An unexpected error occurred: {e}")
        finally:
            if self.ser and self.ser.is_open:
                self.ser.close()
                self.log_signal.emit(f"🔌 Serial port closed.")

    def process_line(self, line):
        if line.startswith("SCAN_START:"):
            parts = line.split(':', 1)
            self.scan_status_signal.emit("START", parts[1] if len(parts) > 1 else "")
            return
        elif line.startswith("SCAN_END"):
            self.scan_status_signal.emit("END", line)
            return
        parts = line.split(',')
        if len(parts) == 5:
            try:
                x = int(parts[0])
                y = int(parts[1])
                v1 = int(parts[2])
                v2 = int(parts[3])
                v3 = int(parts[4])
                with self.buffer_lock:
                    self.scan_data_buffer.append((x, y, v1, v2, v3))
            except ValueError:
                self.log_signal.emit(line)
        else:
            self.log_signal.emit(line)

    def stop(self):
        self.is_running = False
        if self.isRunning():
            self.wait()

    def send_command(self, command):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write((command + '\n').encode('utf-8'))
                self.log_signal.emit(f"[SENT] {command}")
            except Exception as e:
                self.log_signal.emit(f"❌ ERROR: Could not send command: {e}")

    def get_and_clear_buffer(self):
        with self.buffer_lock:
            data = self.scan_data_buffer[:]
            self.scan_data_buffer.clear()
        return data


# --- 2. Основное окно приложения (LSM_GUI) ---
class LSM_GUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("XY-Scanner: Laser Scanning Microscope (LSM) Control")
        self.setGeometry(100, 100, 1300, 650)

        # Параметры сканирования
        self.max_coord = 10000
        self.min_l = 0
        self.max_l = 1023
        self.range_val = 100
        self.downscale_val = 1
        self.scan_size = self.range_val // self.downscale_val
        self.offset_x = 0
        self.offset_y = 0
        self.delay_us = 400
        self.microsteps_val = 16

        # Яркость/контраст
        self.brightness = 0
        self.contrast = 1.0
        self.channel_brightness_r = 0
        self.channel_brightness_g = 0
        self.channel_brightness_b = 0

        # Изображение (сырые данные с сенсоров A=v1, B=v2, C=v3)
        self.image_data_A = np.zeros((self.scan_size, self.scan_size), dtype=np.uint8)
        self.image_data_B = np.zeros((self.scan_size, self.scan_size), dtype=np.uint8)
        self.image_data_C = np.zeros((self.scan_size, self.scan_size), dtype=np.uint8)

        self.serial_thread = None
        self.image_group_box = None
        self.display_channel = "RGB"
        self.image_update_timer = QTimer()
        self.image_update_timer.timeout.connect(self.process_buffer_and_update_image)

        self.initUI()
        QApplication.instance().installEventFilter(self)  # <-- ГЛОБАЛЬНЫЙ ФИЛЬТР КЛАВИАТУРЫ
        self.update_image_display()

    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # --- Левая панель (управление) ---
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        control_panel.setFixedWidth(350)

        # Serial Connection — в одну строку
        serial_group = QGroupBox("Serial Connection")
        serial_layout = QGridLayout()
        self.port_combo = QComboBox()
        self.refresh_ports()
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.toggle_serial_connection)
        serial_layout.addWidget(QLabel("Port:"), 0, 0)
        serial_layout.addWidget(self.port_combo, 0, 1)
        serial_layout.addWidget(self.connect_btn, 0, 2)
        serial_layout.setColumnStretch(1, 1)
        serial_group.setLayout(serial_layout)
        control_layout.addWidget(serial_group)

        # Main Commands
        command_group = QGroupBox("Main Commands")
        command_layout = QGridLayout()
        self.start_btn = QPushButton("START")
        self.start_btn.clicked.connect(lambda: self.send_command("START"))
        self.start_btn.setStyleSheet("background-color: green; color: white; font-size: 16pt; font-weight: bold; padding: 12px;")
        self.stop_btn = QPushButton("STOP")
        self.stop_btn.clicked.connect(lambda: self.send_command("STOP"))
        self.stop_btn.setStyleSheet("background-color: red; color: white; font-size: 16pt; font-weight: bold; padding: 12px;")
        self.square_btn = QPushButton("SQUARE")
        self.point_btn = QPushButton("POINT")
        self.scan_btn = QPushButton("SCAN")
        self.square_btn.clicked.connect(lambda: self.send_command("MODE,SQUARE"))
        self.point_btn.clicked.connect(lambda: self.send_command("MODE,POINT"))
        self.scan_btn.clicked.connect(lambda: self.send_command("MODE,SCAN"))
        command_layout.addWidget(self.start_btn, 0, 0)
        command_layout.addWidget(self.stop_btn, 0, 1)
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(self.square_btn)
        mode_layout.addWidget(self.point_btn)
        mode_layout.addWidget(self.scan_btn)
        command_layout.addLayout(mode_layout, 1, 0, 1, 2)
        command_group.setLayout(command_layout)
        control_layout.addWidget(command_group)

        # Scanning Parameters
        param_group = QGroupBox("Scanning Parameters")
        param_layout = QGridLayout()
        row = 0
        self.range_spin = QSpinBox()
        self.range_spin.setRange(1, self.max_coord * 2)
        self.range_spin.setValue(self.range_val)
        self.range_spin.valueChanged.connect(self.set_range_param)
        param_layout.addWidget(QLabel("Range:"), row, 0)
        param_layout.addWidget(self.range_spin, row, 1)
        row += 1

        offset_layout = QHBoxLayout()
        self.offset_x_spin = QSpinBox()
        self.offset_x_spin.setRange(-self.max_coord, self.max_coord)
        self.offset_x_spin.setValue(self.offset_x)
        self.offset_y_spin = QSpinBox()
        self.offset_y_spin.setRange(-self.max_coord, self.max_coord)
        self.offset_y_spin.setValue(self.offset_y)
        self.offset_x_spin.valueChanged.connect(self.set_offset_param)
        self.offset_y_spin.valueChanged.connect(self.set_offset_param)
        offset_layout.addWidget(self.offset_x_spin)
        offset_layout.addWidget(QLabel(","))
        offset_layout.addWidget(self.offset_y_spin)
        param_layout.addWidget(QLabel("Offset (X, Y):"), row, 0)
        param_layout.addLayout(offset_layout, row, 1)
        row += 1

        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(11, 10000)
        self.delay_spin.setValue(self.delay_us)
        self.delay_spin.valueChanged.connect(self.set_delay_param)
        param_layout.addWidget(QLabel("Delay (us):"), row, 0)
        param_layout.addWidget(self.delay_spin, row, 1)
        row += 1

        self.downscale_spin = QSpinBox()
        self.downscale_spin.setRange(1, 5000)
        self.downscale_spin.setValue(self.downscale_val)
        self.set_downscale_btn = QPushButton("Set Downscale")
        self.set_downscale_btn.clicked.connect(self.set_downscale_param)
        param_layout.addWidget(QLabel("Downscale:"), row, 0)
        param_layout.addWidget(self.downscale_spin, row, 1)
        param_layout.addWidget(self.set_downscale_btn, row, 2)
        row += 1

        self.microstep_spin = QSpinBox()
        self.microstep_spin.setRange(1, 256)
        self.microstep_spin.setValue(self.microsteps_val)
        self.set_microstep_btn = QPushButton("Set Microsteps")
        self.set_microstep_btn.clicked.connect(self.set_microstep_param)
        param_layout.addWidget(QLabel("Microsteps:"), row, 0)
        param_layout.addWidget(self.microstep_spin, row, 1)
        param_layout.addWidget(self.set_microstep_btn, row, 2)
        row += 1

        param_group.setLayout(param_layout)
        control_layout.addWidget(param_group)

        # Log Tabs
        log_tabs = QTabWidget()
        log_tabs.setMaximumHeight(200)
        console_widget = QWidget()
        console_layout = QVBoxLayout(console_widget)
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        console_layout.addWidget(self.console)
        log_tabs.addTab(console_widget, "System/Filtered Log")
        control_layout.addWidget(log_tabs)

        # Direct Command
        direct_send_layout = QHBoxLayout()
        self.direct_command_line = QLineEdit()
        self.send_direct_btn = QPushButton("Send Direct")
        self.send_direct_btn.clicked.connect(self.send_direct_command)
        direct_send_layout.addWidget(self.direct_command_line)
        direct_send_layout.addWidget(self.send_direct_btn)
        control_layout.addLayout(direct_send_layout)
        control_layout.addStretch()

        main_layout.addWidget(control_panel)

        # --- Правая панель: изображение + настройки справа ---
        right_splitter = QWidget()
        right_layout = QHBoxLayout(right_splitter)

        # Изображение
        image_panel = QWidget()
        image_layout = QVBoxLayout(image_panel)
        self.image_group_box = QGroupBox(f"LSM Scan Image ({self.scan_size}x{self.scan_size} pixels) - {self.display_channel}")
        image_group_layout = QVBoxLayout()
        self.image_label = QLabel("Waiting for scan data...")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setFixedSize(600, 600)
        self.image_label.setStyleSheet("background-color: black; color: white;")
        image_group_layout.addWidget(self.image_label)
        self.image_group_box.setLayout(image_group_layout)
        image_layout.addWidget(self.image_group_box)
        image_layout.addStretch()
        right_layout.addWidget(image_panel)

        # Панель настроек (справа от изображения)
        settings_panel = QWidget()
        settings_layout = QVBoxLayout(settings_panel)
        settings_panel.setFixedWidth(350)

        # Display Controls
        display_group = QGroupBox("Display Controls")
        display_layout = QGridLayout()
        self.brightness_slider = QSlider(Qt.Horizontal)
        self.brightness_slider.setRange(-500, 1000)
        self.brightness_slider.setValue(self.brightness)
        self.brightness_slider.valueChanged.connect(self.set_brightness)
        self.contrast_slider = QSlider(Qt.Horizontal)
        self.contrast_slider.setRange(1, 100)
        self.contrast_slider.setValue(int(self.contrast * 10))
        self.contrast_slider.valueChanged.connect(self.set_contrast)
        display_layout.addWidget(QLabel("Brightness (-100..1000):"), 0, 0)
        display_layout.addWidget(self.brightness_slider, 0, 1)
        display_layout.addWidget(QLabel("Contrast (0.1..5.0):"), 1, 0)
        display_layout.addWidget(self.contrast_slider, 1, 1)
        display_group.setLayout(display_layout)
        settings_layout.addWidget(display_group)

        # Channel Selection
        channel_group = QGroupBox("Display Channel")
        channel_layout = QHBoxLayout()
        self.rb_red = QRadioButton("R")
        self.rb_green = QRadioButton("G")
        self.rb_blue = QRadioButton("B")
        self.rb_composite = QRadioButton("Composite (RGB)")
        self.rb_composite.setChecked(True)
        self.rb_red.clicked.connect(lambda: self.set_display_channel("R"))
        self.rb_green.clicked.connect(lambda: self.set_display_channel("G"))
        self.rb_blue.clicked.connect(lambda: self.set_display_channel("B"))
        self.rb_composite.clicked.connect(lambda: self.set_display_channel("RGB"))
        channel_layout.addWidget(self.rb_red)
        channel_layout.addWidget(self.rb_green)
        channel_layout.addWidget(self.rb_blue)
        channel_layout.addWidget(self.rb_composite)
        channel_group.setLayout(channel_layout)
        settings_layout.addWidget(channel_group)

        # Channel Brightness
        channel_brightness_group = QGroupBox("Channel Brightness")
        channel_brightness_layout = QGridLayout()
        for i, (name, attr) in enumerate([("R", "channel_brightness_r"), ("G", "channel_brightness_g"), ("B", "channel_brightness_b")]):
            slider = QSlider(Qt.Horizontal)
            slider.setRange(-255, 255)
            slider.setValue(getattr(self, attr))
            slider.valueChanged.connect(lambda v, a=attr: setattr(self, a, v) or self.update_image_display())
            setattr(self, f"channel_brightness_slider_{name.lower()}", slider)
            channel_brightness_layout.addWidget(QLabel(f"{name} Brightness:"), i, 0)
            channel_brightness_layout.addWidget(slider, i, 1)
        channel_brightness_group.setLayout(channel_brightness_layout)
        settings_layout.addWidget(channel_brightness_group)

        # Sensor → Channel Mapping
        mapping_group = QGroupBox("Sensor → Channel Mapping")
        mapping_layout = QGridLayout()
        mapping_layout.addWidget(QLabel("Sensor"), 0, 0)
        mapping_layout.addWidget(QLabel("R"), 0, 1)
        mapping_layout.addWidget(QLabel("G"), 0, 2)
        mapping_layout.addWidget(QLabel("B"), 0, 3)
        self.mapping_checkboxes = {}
        for i, sensor in enumerate(['A', 'B', 'C']):
            mapping_layout.addWidget(QLabel(sensor), i + 1, 0)
            for j, ch in enumerate(['R', 'G', 'B']):
                cb = QCheckBox()
                checked = (sensor == 'A' and ch == 'R') or (sensor == 'B' and ch == 'G') or (sensor == 'C' and ch == 'B')
                cb.setChecked(checked)
                cb.stateChanged.connect(
                    lambda state, s=sensor, c=ch: self.on_mapping_changed(s, c, state)
                )
                mapping_layout.addWidget(cb, i + 1, j + 1)
                self.mapping_checkboxes[(sensor, ch)] = cb
        mapping_group.setLayout(mapping_layout)
        settings_layout.addWidget(mapping_group)

        # КНОПКА "Save Image"
        self.save_image_btn = QPushButton("Save Image")
        self.save_image_btn.clicked.connect(self.save_current_image)
        settings_layout.addWidget(self.save_image_btn)
        settings_layout.addStretch()

        right_layout.addWidget(settings_panel)
        main_layout.addWidget(right_splitter)

    def on_mapping_changed(self, sensor, channel, state):
        self.update_image_display()

    def refresh_ports(self):
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        for port, desc, hwid in sorted(ports):
            self.port_combo.addItem(port)

    def toggle_serial_connection(self):
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
            self.serial_thread = None
            self.image_update_timer.stop()
            self.connect_btn.setText("Connect")
        else:
            port_name = self.port_combo.currentText()
            if not port_name:
                QMessageBox.warning(self, "Connection Error", "Please select a valid COM port.")
                return
            self.serial_thread = SerialReaderThread(port_name, 115200)
            self.serial_thread.log_signal.connect(self.update_console)
            self.serial_thread.scan_status_signal.connect(self.handle_scan_status)
            self.serial_thread.start()
            self.connect_btn.setText("Disconnect")
            self.image_update_timer.start(50)

    def send_command(self, command):
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.send_command(command)
        else:
            self.console.append("❌ ERROR: Not connected. Please connect first.")

    def send_direct_command(self):
        command = self.direct_command_line.text().strip()
        if command:
            self.send_command(command)
            self.direct_command_line.clear()

    def set_range_param(self):
        r = self.range_spin.value()
        self.range_val = r
        self.send_command(f"RANGE,{r}")
        self.update_scan_size()

    def set_offset_param(self):
        x = self.offset_x_spin.value()
        y = self.offset_y_spin.value()
        self.offset_x = x
        self.offset_y = y
        self.send_command(f"OFFSET,{x},{y}")

    def set_delay_param(self):
        d = self.delay_spin.value()
        self.delay_us = d
        self.send_command(f"DELAY,{d}")

    def set_downscale_param(self):
        n = self.downscale_spin.value()
        self.downscale_val = n
        self.send_command(f"DOWNSCALE,{n}")
        self.update_scan_size()

    def set_microstep_param(self):
        n = self.microstep_spin.value()
        if n in [1, 2, 4, 8, 16, 32, 64, 128, 256]:
            self.microsteps_val = n
            self.send_command(f"MICROSTEP,{n}")
        else:
            self.console.append("⚠️ Invalid microstep value. Use 1,2,4,8,16,32,64,128,256.")

    def update_scan_size(self):
        if self.range_val % self.downscale_val != 0:
            self.console.append("⚠️ Warning: RANGE is not divisible by DOWNSCALE.")
        new_size = max(1, self.range_val // self.downscale_val)
        if new_size == self.scan_size:
            return
        old_size = self.scan_size
        self.scan_size = new_size
        if new_size > old_size:
            new_shape = (new_size, new_size)
            temp_A = np.zeros(new_shape, dtype=np.uint8)
            temp_B = np.zeros(new_shape, dtype=np.uint8)
            temp_C = np.zeros(new_shape, dtype=np.uint8)
            temp_A[:old_size, :old_size] = self.image_data_A
            temp_B[:old_size, :old_size] = self.image_data_B
            temp_C[:old_size, :old_size] = self.image_data_C
            self.image_data_A = temp_A
            self.image_data_B = temp_B
            self.image_data_C = temp_C
        else:
            self.image_data_A = self.image_data_A[:new_size, :new_size]
            self.image_data_B = self.image_data_B[:new_size, :new_size]
            self.image_data_C = self.image_data_C[:new_size, :new_size]
        if self.image_group_box:
            self.image_group_box.setTitle(f"LSM Scan Image ({self.scan_size}x{self.scan_size} pixels) - {self.display_channel}")
        self.update_image_display()

    def handle_scan_status(self, status, message):
        if status == "START":
            self.console.append(f"➡️ SCAN STARTED ({message})")
        elif status == "END":
            self.console.append(f"✅ {message}")

    def update_console(self, text):
        self.console.append(text)

    def process_buffer_and_update_image(self):
        if not self.serial_thread:
            return
        buffer_data = self.serial_thread.get_and_clear_buffer()
        if not buffer_data:
            return
        for x, y, v1, v2, v3 in buffer_data:
            if 0 <= x < self.scan_size and 0 <= y < self.scan_size:
                self.image_data_A[y, x] = int(np.interp(v1, [self.min_l, self.max_l], [0, 255]))
                self.image_data_B[y, x] = int(np.interp(v2, [self.min_l, self.max_l], [0, 255]))
                self.image_data_C[y, x] = int(np.interp(v3, [self.min_l, self.max_l], [0, 255]))
        self.update_image_display()

    def update_image_display(self):
        if self.image_data_A.size == 0:
            self.image_label.setText("Waiting for scan data...")
            return

        def process_channel(data, brightness_offset):
            processed = data.astype(np.float32)
            processed = self.contrast * (processed - 128) + 128
            processed += self.brightness + brightness_offset
            return np.clip(processed, 0, 255).astype(np.uint8)

        h_orig, w_orig = self.image_data_A.shape
        img_r = np.zeros((h_orig, w_orig), dtype=np.uint8)
        img_g = np.zeros((h_orig, w_orig), dtype=np.uint8)
        img_b = np.zeros((h_orig, w_orig), dtype=np.uint8)

        sensor_data = {'A': self.image_data_A, 'B': self.image_data_B, 'C': self.image_data_C}
        brightness_map = {'R': self.channel_brightness_r, 'G': self.channel_brightness_g, 'B': self.channel_brightness_b}

        for sensor in ['A', 'B', 'C']:
            data = sensor_data[sensor]
            for ch in ['R', 'G', 'B']:
                cb = self.mapping_checkboxes[(sensor, ch)]
                if cb.isChecked():
                    proc = process_channel(data, brightness_map[ch])
                    if ch == 'R':
                        img_r = np.clip(img_r.astype(np.int16) + proc, 0, 255).astype(np.uint8)
                    elif ch == 'G':
                        img_g = np.clip(img_g.astype(np.int16) + proc, 0, 255).astype(np.uint8)
                    elif ch == 'B':
                        img_b = np.clip(img_b.astype(np.int16) + proc, 0, 255).astype(np.uint8)

        # === ПРИМЕНЯЕМ ТРАНСФОРМАЦИЮ: отразить по вертикали + повернуть на 90° по часовой ===
        img_r = np.rot90(np.flipud(img_r), k=-1)
        img_g = np.rot90(np.flipud(img_g), k=-1)
        img_b = np.rot90(np.flipud(img_b), k=-1)
        h, w = img_r.shape  # ← НОВЫЕ РАЗМЕРЫ
        # ================================================================================

        if self.display_channel == "R":
            img_r = np.ascontiguousarray(img_r, dtype=np.uint8)
            q_img = QImage(img_r.data, w, h, w, QImage.Format_Grayscale8)
        elif self.display_channel == "G":
            img_g = np.ascontiguousarray(img_g, dtype=np.uint8)
            q_img = QImage(img_g.data, w, h, w, QImage.Format_Grayscale8)
        elif self.display_channel == "B":
            img_b = np.ascontiguousarray(img_b, dtype=np.uint8)
            q_img = QImage(img_b.data, w, h, w, QImage.Format_Grayscale8)
        else:
            rgb = np.stack([img_r, img_g, img_b], axis=2)
            rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
            q_img = QImage(rgb.data, w, h, w * 3, QImage.Format_RGB888)

        pixmap = QPixmap.fromImage(q_img)
        scaled = pixmap.scaled(600, 600, Qt.KeepAspectRatio, Qt.FastTransformation)
        self.image_label.setPixmap(scaled)
        self.image_label.setText("")

    def set_brightness(self, value):
        self.brightness = value
        self.update_image_display()

    def set_contrast(self, value):
        self.contrast = value / 10.0
        self.update_image_display()

    def set_display_channel(self, channel):
        self.display_channel = channel
        self.image_group_box.setTitle(f"LSM Scan Image ({self.scan_size}x{self.scan_size} pixels) - {self.display_channel}")
        self.update_image_display()

    def save_current_image(self):
        if self.image_data_A.size == 0:
            QMessageBox.warning(self, "Save Error", "No image data to save.")
            return

        def process_channel(data, brightness_offset):
            processed = data.astype(np.float32)
            processed = self.contrast * (processed - 128) + 128
            processed += self.brightness + brightness_offset
            return np.clip(processed, 0, 255).astype(np.uint8)

        h_orig, w_orig = self.image_data_A.shape
        img_r = np.zeros((h_orig, w_orig), dtype=np.uint8)
        img_g = np.zeros((h_orig, w_orig), dtype=np.uint8)
        img_b = np.zeros((h_orig, w_orig), dtype=np.uint8)

        sensor_data = {'A': self.image_data_A, 'B': self.image_data_B, 'C': self.image_data_C}
        brightness_map = {'R': self.channel_brightness_r, 'G': self.channel_brightness_g, 'B': self.channel_brightness_b}

        for sensor in ['A', 'B', 'C']:
            data = sensor_data[sensor]
            for ch in ['R', 'G', 'B']:
                cb = self.mapping_checkboxes[(sensor, ch)]
                if cb.isChecked():
                    proc = process_channel(data, brightness_map[ch])
                    if ch == 'R':
                        img_r = np.clip(img_r.astype(np.int16) + proc, 0, 255).astype(np.uint8)
                    elif ch == 'G':
                        img_g = np.clip(img_g.astype(np.int16) + proc, 0, 255).astype(np.uint8)
                    elif ch == 'B':
                        img_b = np.clip(img_b.astype(np.int16) + proc, 0, 255).astype(np.uint8)

        # === ПРИМЕНЯЕМ ТУ ЖЕ ТРАНСФОРМАЦИЮ ===
        img_r = np.rot90(np.flipud(img_r), k=-1)
        img_g = np.rot90(np.flipud(img_g), k=-1)
        img_b = np.rot90(np.flipud(img_b), k=-1)
        h, w = img_r.shape
        # =====================================

        if self.display_channel == "R":
            img_r = np.ascontiguousarray(img_r, dtype=np.uint8)
            q_img = QImage(img_r.data, w, h, w, QImage.Format_Grayscale8)
        elif self.display_channel == "G":
            img_g = np.ascontiguousarray(img_g, dtype=np.uint8)
            q_img = QImage(img_g.data, w, h, w, QImage.Format_Grayscale8)
        elif self.display_channel == "B":
            img_b = np.ascontiguousarray(img_b, dtype=np.uint8)
            q_img = QImage(img_b.data, w, h, w, QImage.Format_Grayscale8)
        else:
            rgb = np.stack([img_r, img_g, img_b], axis=2)
            rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
            q_img = QImage(rgb.data, w, h, w * 3, QImage.Format_RGB888)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"lsm_scan_{self.scan_size}x{self.scan_size}_{self.display_channel}_{timestamp}.png"
        path, _ = QFileDialog.getSaveFileName(self, "Save Image", default_name, "Images (*.png *.jpg *.bmp)")
        if path and q_img.save(path):
            self.console.append(f"✅ Image saved: {path}")
        else:
            QMessageBox.critical(self, "Save Error", "Failed to save image.")

    # --- ГЛОБАЛЬНЫЙ ОБРАБОТЧИК КЛАВИШ ---
    def eventFilter(self, obj, event):
        if event.type() == event.KeyPress:
            if not (self.serial_thread and self.serial_thread.isRunning()):
                return False
            key = event.key()
            modifiers = event.modifiers()
            step = 50 if modifiers & Qt.ShiftModifier else 10
            dx, dy = 0, 0
            if key == Qt.Key_Left:
                dy = -step
            elif key == Qt.Key_Right:
                dy = step
            elif key == Qt.Key_Up:
                dx = -step
            elif key == Qt.Key_Down:
                dx = step
            else:
                return False  # Не наша клавиша — пропускаем
            # Обновляем значения offset
            self.offset_x_spin.setValue(self.offset_x_spin.value() + dx)
            self.offset_y_spin.setValue(self.offset_y_spin.value() + dy)
            return True  # Событие обработано — дальше не передаём
        return False

    def closeEvent(self, event):
        self.image_update_timer.stop()
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
        QApplication.instance().removeEventFilter(self)  # Опционально: очистка
        super().closeEvent(event)


# --- 3. Точка входа ---
if __name__ == '__main__':
    QApplication.setStyle("Fusion")
    app = QApplication(sys.argv)
    ex = LSM_GUI()
    ex.show()
    sys.exit(app.exec_())