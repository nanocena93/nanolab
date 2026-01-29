import sys
import cv2
import numpy as np
import os 
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QSlider, QHBoxLayout, 
    QPushButton, QCheckBox, QLineEdit, QFormLayout, QComboBox, QGroupBox, QGridLayout 
)
from PyQt5.QtGui import QImage, QPixmap, QMouseEvent, QIcon
from PyQt5.QtCore import QTimer, Qt, QPoint, QSize

class CameraApp(QWidget):
    AREA_UNIT_MAP = {
        "mm²": (1.0, 1.0),                  
        "cm²": (100.0, 0.01),               
        "m²": (1_000_000.0, 0.000001),      
        "in²": (645.16, 1/645.16),        
    }
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Areameter")
        # ИЗМЕНЕНИЕ ЗДЕСЬ: Уменьшаем высоту окна до 550 пикселей
        self.setGeometry(100, 100, 1040, 550) 
        
        # --- Parameters (unchanged) ---
        self.scale_mm = 10.0          
        self.scale_pixels = 93.368
        self.pixels_to_mm_ratio = 0.1071 
        self.current_area_mm2 = 0.0  
        self.area_unit = "mm²"
        self.area_display_ratio = self.AREA_UNIT_MAP[self.area_unit][1]
        self.scale_points = []       
        self.is_scaling_mode = False 
        
        # --- Display/Image Parameters (unchanged) ---
        self.original_frame_w = 0
        self.original_frame_h = 0
        self.scale_factor = 0.0
        self.offset_x = 0
        self.offset_y = 0
        
        # --- Processing Parameters (unchanged) ---
        self.main_threshold = 127
        self.min_contour_area = 0      
        self.is_contour_mode = True 
        self.is_dark_object = True     
        self.kernel_size = 1           
        
        # --- Camera Initialization ---
        self.available_cameras = self._detect_available_cameras()
        self.current_camera_index = 0
        self.capture = None
        self._open_camera(self.current_camera_index)
        self.is_camera_open = self.capture is not None and self.capture.isOpened()
        if not self.is_camera_open:
            print("Error: Could not open webcam. Check the connection.")
            
        # --- Main Layout (Horizontal split) ---
        main_h_layout = QHBoxLayout()
        
        # 1. Left Sidebar for Controls
        self.control_sidebar_widget = QWidget()
        self.control_sidebar_widget.setFixedWidth(300) 
        
        controls_v_layout = QVBoxLayout(self.control_sidebar_widget) 
        
        # 2. Main Display Area 
        display_v_layout = QVBoxLayout()
        
        self.create_control_sidebar(controls_v_layout)
        self.create_display_area(display_v_layout)

        main_h_layout.addWidget(self.control_sidebar_widget)
        main_h_layout.addLayout(display_v_layout, 1) 
        
        self.setLayout(main_h_layout)

        # 3. Timer and Autostart
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        
        if self.is_camera_open:
            self.timer.start(30)

    def create_control_sidebar(self, layout: QVBoxLayout):
        """Creates and organizes all control widgets in the left sidebar."""
        
        # A) Camera Selection
        camera_group = QGroupBox("Camera Selection")
        camera_layout = QVBoxLayout()
        
        self.camera_combo = QComboBox()
        for idx, camera_name in enumerate(self.available_cameras):
            self.camera_combo.addItem(camera_name, idx)
        self.camera_combo.activated[int].connect(self._switch_camera)
        camera_layout.addWidget(self.camera_combo)
        camera_group.setLayout(camera_layout)
        layout.addWidget(camera_group)
        
        # B) Result Display 
        result_group = QGroupBox("Current Measurement")
        result_layout = QVBoxLayout()
        
        default_area_text = f"Area: {0.0:.2e} {self.area_unit}\nScale: {self.pixels_to_mm_ratio:.4f} mm/pix (Default)"
        self.area_display_label = QLabel(default_area_text)
        self.area_display_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: blue;")
        
        # Unit selection
        unit_h_layout = QHBoxLayout()
        self.unit_combo = QComboBox()
        self.unit_combo.addItems(self.AREA_UNIT_MAP.keys())
        self.unit_combo.setCurrentText(self.area_unit)
        self.unit_combo.activated[str].connect(self._update_area_unit)
        unit_h_layout.addWidget(QLabel("Area Units:"))
        unit_h_layout.addWidget(self.unit_combo)

        result_layout.addWidget(self.area_display_label)
        result_layout.addLayout(unit_h_layout)
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)

        # B) Scale Calibration Group
        scale_group = QGroupBox("Scale Calibration")
        scale_layout = QVBoxLayout()
        
        form_layout = QFormLayout()
        self.scale_input_mm = QLineEdit(str(self.scale_mm))
        self.scale_input_mm.setPlaceholderText("Length in mm")
        form_layout.addRow("Segment Length (mm):", self.scale_input_mm)
        scale_layout.addLayout(form_layout)
        
        self.set_scale_button = QPushButton("1. Select Scale (2 clicks)")
        self.set_scale_button.clicked.connect(self._start_scale_selection)
        scale_layout.addWidget(self.set_scale_button)
        scale_group.setLayout(scale_layout)
        layout.addWidget(scale_group)

        # C) Image Processing Group
        process_group = QGroupBox("Image Processing Settings")
        process_layout = QVBoxLayout()
        process_grid = QGridLayout()
        
        # Main Threshold
        process_grid.addWidget(QLabel("Threshold (0-255):"), 0, 0)
        self.thresh_slider = QSlider(Qt.Horizontal)
        self.thresh_slider.setRange(0, 255)
        self.thresh_slider.setValue(self.main_threshold)
        self.thresh_slider.valueChanged.connect(self._update_main_threshold)
        self.thresh_value_label = QLabel(str(self.main_threshold))
        process_grid.addWidget(self.thresh_slider, 0, 1)
        process_grid.addWidget(self.thresh_value_label, 0, 2)
        
        # Kernel Size
        process_grid.addWidget(QLabel("Kernel Size:"), 1, 0)
        self.kernel_slider = QSlider(Qt.Horizontal)
        self.kernel_slider.setRange(1, 15)
        self.kernel_slider.setValue(self.kernel_size)
        self.kernel_slider.valueChanged.connect(self._update_kernel_size)
        self.kernel_size_label = QLabel(str(self.kernel_size))
        process_grid.addWidget(self.kernel_slider, 1, 1)
        process_grid.addWidget(self.kernel_size_label, 1, 2)
        
        # Min Contour Area
        process_grid.addWidget(QLabel("Min Area (pix.):"), 2, 0)
        self.area_slider = QSlider(Qt.Horizontal)
        self.area_slider.setRange(0, 20000)
        self.area_slider.setValue(self.min_contour_area)
        self.area_slider.valueChanged.connect(self._update_min_area)
        self.area_value_label = QLabel(str(self.min_contour_area))
        process_grid.addWidget(self.area_slider, 2, 1)
        process_grid.addWidget(self.area_value_label, 2, 2)
        
        # Checkboxes
        check_layout = QVBoxLayout()
        self.dark_mode_checkbox = QCheckBox("Look for DARK object")
        self.dark_mode_checkbox.setChecked(self.is_dark_object)
        self.dark_mode_checkbox.stateChanged.connect(self._toggle_dark_mode)
        check_layout.addWidget(self.dark_mode_checkbox)
        
        self.contour_checkbox = QCheckBox("Enable Largest Contour Filtering")
        self.contour_checkbox.setChecked(self.is_contour_mode)
        self.contour_checkbox.stateChanged.connect(self._toggle_contour_mode)
        check_layout.addWidget(self.contour_checkbox)
        
        process_layout.addLayout(process_grid)
        process_layout.addLayout(check_layout)
        process_group.setLayout(process_layout)
        layout.addWidget(process_group)
        
        # Spacer - растягивается, чтобы заполнить оставшееся место
        layout.addStretch(1)


    def create_display_area(self, layout: QVBoxLayout):
        """Creates the area for the video feed."""
        self.image_label = QLabel(self)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setText("Starting Camera...")
        self.image_label.mousePressEvent = self.image_label_mousePressEvent 
        layout.addWidget(self.image_label, 1) 
        
    # ------------------------------------------------------------------------
    # --- LOGIC METHODS (unchanged) ---
    # ------------------------------------------------------------------------

    def _detect_available_cameras(self) -> list:
        """Detects all available cameras on the system."""
        available_cameras = []
        for i in range(10):  # Check first 10 camera indices
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                available_cameras.append(f"Camera {i}")
                cap.release()
        return available_cameras if available_cameras else ["Camera 0"]

    def _open_camera(self, camera_index: int) -> None:
        """Opens the specified camera."""
        if self.capture is not None and self.capture.isOpened():
            self.capture.release()
        self.capture = cv2.VideoCapture(camera_index)
        self.current_camera_index = camera_index

    def _switch_camera(self, camera_index: int) -> None:
        """Switches to a different camera."""
        self._open_camera(camera_index)
        if self.capture.isOpened():
            self.is_camera_open = True
        else:
            self.is_camera_open = False
            self.area_display_label.setText("Error: Could not open selected camera.")

    def _update_area_unit(self, unit_name: str):
        if unit_name in self.AREA_UNIT_MAP:
            self.area_unit = unit_name
            self.area_display_ratio = self.AREA_UNIT_MAP[unit_name][1]
            
    def update_frame(self):
        ret, frame = self.capture.read()
        
        if ret:
            # 1. Display parameter calculation 
            h, w, ch = frame.shape
            self.original_frame_h = h
            self.original_frame_w = w
            
            label_w = self.image_label.width()
            label_h = self.image_label.height()
            
            w_ratio = label_w / w
            h_ratio = label_h / h
            self.scale_factor = min(w_ratio, h_ratio)
            
            scaled_w = w * self.scale_factor
            scaled_h = h * self.scale_factor
            self.offset_x = (label_w - scaled_w) / 2
            self.offset_y = (label_h - scaled_h) / 2
            
            # --- Processing Logic ---
            display_frame = frame.copy() 
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            threshold_type = cv2.THRESH_BINARY_INV if self.is_dark_object else cv2.THRESH_BINARY
            _, binary_mask = cv2.threshold(gray, self.main_threshold, 255, threshold_type)
            final_mask = self.process_mask(binary_mask)
            
            # 2. Area Calculation (in mm²)
            area_pixels = np.sum(final_mask // 255)
            
            if self.pixels_to_mm_ratio > 0:
                self.current_area_mm2 = area_pixels * (self.pixels_to_mm_ratio ** 2)
            else:
                self.current_area_mm2 = 0.0
                
            area_in_current_unit = self.current_area_mm2 * self.area_display_ratio

            # 3. Update Area Display Label 
            ratio_text = f"{self.pixels_to_mm_ratio:.4f} mm/pix" if self.pixels_to_mm_ratio > 0 else "Not set" 
            formatted_area = f"{area_in_current_unit:.2e}"
            
            self.area_display_label.setText(
                f"Area: {formatted_area} {self.area_unit}\nScale: {ratio_text}"
            )
            
            # 4. Red Mask Overlay 
            alpha = 0.4 
            mask_3_channel = cv2.cvtColor(final_mask, cv2.COLOR_GRAY2BGR)
            red_overlay = np.zeros_like(frame, dtype=np.uint8)
            red_overlay[:] = (0, 0, 255) 
            red_overlay = cv2.bitwise_and(red_overlay, mask_3_channel)
            cv2.addWeighted(red_overlay, alpha, display_frame, 1 - alpha, 0, display_frame)

            # 5. Display Scale Points 
            if len(self.scale_points) >= 1:
                p1 = self.scale_points[0]
                cv2.circle(display_frame, p1, 3, (0, 255, 255), -1, cv2.LINE_AA) 
            
            if len(self.scale_points) == 2:
                p1 = self.scale_points[0]
                p2 = self.scale_points[1]
                
                cv2.circle(display_frame, p2, 3, (0, 255, 0), -1, cv2.LINE_AA) 
                cv2.line(display_frame, p1, p2, (0, 255, 0), 1, cv2.LINE_AA)  
                    
                mid_point = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2 - 10)
                text = f"{self.scale_pixels:.0f} px ({self.scale_mm:.1f} mm)"
                cv2.putText(display_frame, text, mid_point, cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1, cv2.LINE_AA)

            # 6. Convert and display in PyQt5 
            rgb_image = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
            bytes_per_line = ch * w
            convert_to_Qt_format = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(convert_to_Qt_format)
            
            scaled_pixmap = pixmap.scaled(int(scaled_w), int(scaled_h), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            
            self.image_label.setPixmap(scaled_pixmap)


    def _start_scale_selection(self):
        try:
            self.scale_mm = float(self.scale_input_mm.text())
            if self.scale_mm <= 0:
                raise ValueError
        except ValueError:
            self.area_display_label.setText("Error: Enter a valid length (number > 0) in mm.") 
            return

        if self.original_frame_w == 0:
            self.area_display_label.setText("Error: Camera has not loaded a frame yet.") 
            return

        self.scale_points = []
        self.is_scaling_mode = True
        self.set_scale_button.setText("2 clicks on segment... (CLICK 1)") 
        self.set_scale_button.setEnabled(False)

    def image_label_mousePressEvent(self, event: QMouseEvent):
        if self.is_scaling_mode and event.button() == Qt.LeftButton:
            x_cv, y_cv = self._map_label_to_image_coords(event.pos())
            
            if x_cv == -1:
                return

            self.scale_points.append((x_cv, y_cv))
                
            if len(self.scale_points) == 1:
                self.set_scale_button.setText("2 clicks on segment... (CLICK 2)")
                    
            elif len(self.scale_points) == 2:
                p1 = np.array(self.scale_points[0])
                p2 = np.array(self.scale_points[1])
                self.scale_pixels = np.linalg.norm(p1 - p2)
                
                if self.scale_pixels < 10:
                    self.area_display_label.setText("Scale: Segment is too short. Try again.")
                    self.scale_points = []
                    self.set_scale_button.setText("1. Select Scale (2 clicks)")
                    self.set_scale_button.setEnabled(True)
                    self.is_scaling_mode = False
                    return

                self.pixels_to_mm_ratio = self.scale_mm / self.scale_pixels
                
                ratio_text = f"{self.pixels_to_mm_ratio:.4f} mm/pix"
                
                self.area_display_label.setText(
                    f"Area: {0.0:.2e} {self.area_unit}\nScale Set: {ratio_text}"
                )
                
                self.scale_points = [] 
                self.is_scaling_mode = False
                self.set_scale_button.setText("Scale Set")
                self.set_scale_button.setEnabled(True)

    def _map_label_to_image_coords(self, label_point: QPoint) -> tuple:
        if self.scale_factor == 0.0: return -1, -1
        x_relative = label_point.x() - self.offset_x
        y_relative = label_point.y() - self.offset_y
        scaled_w = self.original_frame_w * self.scale_factor
        scaled_h = self.original_frame_h * self.scale_factor
        if x_relative < 0 or x_relative > scaled_w or y_relative < 0 or y_relative > scaled_h:
            return -1, -1
        x_cv = int(round(x_relative / self.scale_factor))
        y_cv = int(round(y_relative / self.scale_factor))
        return x_cv, y_cv
        
    def _update_main_threshold(self, value):
        self.main_threshold = value
        self.thresh_value_label.setText(str(value))

    def _update_min_area(self, value):
        self.min_contour_area = value
        self.area_value_label.setText(str(value))

    def _toggle_contour_mode(self, state):
        self.is_contour_mode = bool(state)

    def _toggle_dark_mode(self, state):
        self.is_dark_object = bool(state)

    def _update_kernel_size(self, value):
        if value % 2 == 0:
            value += 1
            if value > self.kernel_slider.maximum(): value = self.kernel_slider.maximum()
            self.kernel_slider.setValue(value)
        self.kernel_size = value
        self.kernel_size_label.setText(str(value))
        
    def process_mask(self, binary_mask):
        if self.kernel_size > 1:
            kernel = np.ones((self.kernel_size, self.kernel_size), np.uint8) 
            cleaned_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, kernel)
        else:
            cleaned_mask = binary_mask

        if not self.is_contour_mode: return cleaned_mask
            
        contours, _ = cv2.findContours(cleaned_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours: return np.zeros_like(binary_mask)

        largest_contours = sorted(
            [c for c in contours if cv2.contourArea(c) >= self.min_contour_area], 
            key=cv2.contourArea, 
            reverse=True
        )
        
        if not largest_contours: return np.zeros_like(binary_mask)

        final_mask = np.zeros_like(binary_mask)
        cv2.drawContours(final_mask, [largest_contours[0]], 0, 255, cv2.FILLED)
        
        return final_mask

    def closeEvent(self, event):
        if self.capture.isOpened():
            self.capture.release()
        self.timer.stop()
        super().closeEvent(event)
        
if __name__ == "__main__":
    app = QApplication(sys.argv)

    icon_path = os.path.join(os.path.dirname(__file__), "icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        print(f"Attention: Icon file '{icon_path}' not found.")

    window = CameraApp()
    window.show()
    sys.exit(app.exec_())