import sys
import cv2
import numpy as np
import matplotlib.pyplot as plt

from PyQt5.QtWidgets import (QApplication, QMainWindow, QAction, QFileDialog, 
                             QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, 
                             QGraphicsLineItem, QGraphicsRectItem, QInputDialog, 
                             QMessageBox, QLabel, QToolBar, QVBoxLayout, QWidget,
                             QDialog, QSlider, QHBoxLayout, QPushButton, QCheckBox, 
                             QComboBox, QStackedWidget, QGroupBox, QFormLayout, 
                             QSizePolicy, QDockWidget, QToolButton)
from PyQt5.QtCore import Qt, pyqtSignal, QRectF, QSize
from PyQt5.QtGui import QPixmap, QPen, QColor, QPainter, QImage, QFont

# --- Константы ---
MODE_VIEW = 0
MODE_SCALE = 1
MODE_ROI = 2

class ImageConverter:
    @staticmethod
    def qpixmap_to_cv(qpixmap):
        qimage = qpixmap.toImage()
        qimage = qimage.convertToFormat(QImage.Format_RGBA8888)
        width = qimage.width()
        height = qimage.height()
        ptr = qimage.bits()
        ptr.setsize(height * width * 4)
        arr = np.array(ptr).reshape(height, width, 4)
        return cv2.cvtColor(arr, cv2.COLOR_RGBA2RGB)

    @staticmethod
    def cv_to_qpixmap(cv_img):
        height, width, channel = cv_img.shape
        bytes_per_line = 3 * width
        qimage = QImage(cv_img.data, width, height, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qimage)

class ImageProcessor:
    @staticmethod
    def apply_brightness_contrast(img, brightness=0, contrast=0):
        if contrast > 0:
            delta = 127 * contrast / 100
            alpha = 255 / (255 - delta * 2)
            beta = alpha * (brightness - delta)
        else:
            delta = -127 * contrast / 100
            alpha = (255 - delta * 2) / 255
            beta = alpha * brightness + delta
        return cv2.convertScaleAbs(img, alpha=alpha, beta=beta)

    @staticmethod
    def remove_stripes_fft(img_rgb, mask_radius=15):
        img_lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
        l_channel, a, b = cv2.split(img_lab)
        dft = cv2.dft(np.float32(l_channel), flags=cv2.DFT_COMPLEX_OUTPUT)
        dft_shift = np.fft.fftshift(dft)
        rows, cols = l_channel.shape
        crow, ccol = rows // 2, cols // 2
        mask = np.ones((rows, cols, 2), np.uint8)
        mask[0:rows, ccol-1:ccol+1] = 0
        cv2.circle(mask, (ccol, crow), mask_radius, (1, 1), -1)
        fshift = dft_shift * mask
        f_ishift = np.fft.ifftshift(fshift)
        img_back = cv2.idft(f_ishift)
        img_back = cv2.magnitude(img_back[:,:,0], img_back[:,:,1])
        cv2.normalize(img_back, img_back, 0, 255, cv2.NORM_MINMAX)
        img_back = np.uint8(img_back)
        img_lab_merged = cv2.merge([img_back, a, b])
        return cv2.cvtColor(img_lab_merged, cv2.COLOR_LAB2RGB)

    @staticmethod
    def apply_blur(img_rgb, k_size):
        """Gaussian Blur. k_size - значение слайдера (0-100), преобразуем в нечетное число"""
        if k_size <= 0: return img_rgb
        # Делаем ядро нечетным: 1, 3, 5, 7...
        kernel = (k_size * 2) + 1
        return cv2.GaussianBlur(img_rgb, (kernel, kernel), 0)

class TuningDialog(QDialog):
    def __init__(self, processed_cv_image, nm_per_pixel, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Детальный анализ частиц")
        self.resize(1400, 850)
        
        self.original_image = processed_cv_image
        self.nm_per_pixel = nm_per_pixel
        self.result_stats = None
        self.result_img = None 
        # Храним текущую отрисованную картинку для пересчета размера при ресайзе окна
        self.current_display_img = self.original_image.copy()
        
        self.gray_image = cv2.cvtColor(self.original_image, cv2.COLOR_RGB2GRAY)
        
        self.init_ui()
        self.update_preview()

    def init_ui(self):
        layout = QHBoxLayout()
        
        # --- ЛЕВАЯ ЧАСТЬ ---
        viz_layout = QVBoxLayout()
        self.lbl_result = QLabel()
        self.lbl_result.setAlignment(Qt.AlignCenter)
        self.lbl_result.setStyleSheet("border: 2px solid #d32f2f; background-color: #2b2b2b;")
        # Ignored позволяет лейблу сжиматься/растягиваться под действием layout
        self.lbl_result.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        viz_layout.addWidget(QLabel("<b>ИТОГОВЫЙ РЕЗУЛЬТАТ</b> (Красный = контуры)"))
        viz_layout.addWidget(self.lbl_result, stretch=1)
        layout.addLayout(viz_layout, stretch=3)

        # --- ПРАВАЯ ЧАСТЬ ---
        controls = QWidget()
        controls.setFixedWidth(400)
        form = QVBoxLayout(controls)
        
        form.addWidget(QLabel("<b>ЧТО ВИДИТ АЛГОРИТМ (Debug):</b>"))
        self.lbl_debug = QLabel()
        self.lbl_debug.setAlignment(Qt.AlignCenter)
        self.lbl_debug.setStyleSheet("border: 1px dashed gray; background-color: #000;")
        self.lbl_debug.setFixedHeight(200) 
        self.lbl_debug.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        form.addWidget(self.lbl_debug)
        
        form.addSpacing(10)
        form.addWidget(QLabel("<b>Метод сегментации:</b>"))
        self.combo = QComboBox()
        self.combo.addItem("1. Круги Хафа (Идеал для сфер)")
        self.combo.addItem("2. Водораздел (Сложные формы)")
        self.combo.currentIndexChanged.connect(self.update_preview)
        form.addWidget(self.combo)
        
        self.stack = QStackedWidget()
        
        # Hough Controls
        p_hough = QWidget()
        f_hough = QFormLayout()
        self.h_dp = QSlider(Qt.Horizontal); self.h_dp.setRange(10, 30); self.h_dp.setValue(12)
        self.h_minDist = QSlider(Qt.Horizontal); self.h_minDist.setRange(5, 100); self.h_minDist.setValue(20)
        self.h_param1 = QSlider(Qt.Horizontal); self.h_param1.setRange(10, 300); self.h_param1.setValue(50)
        self.h_param2 = QSlider(Qt.Horizontal); self.h_param2.setRange(5, 100); self.h_param2.setValue(30)
        self.h_minR = QSlider(Qt.Horizontal); self.h_minR.setRange(0, 100); self.h_minR.setValue(10)
        self.h_maxR = QSlider(Qt.Horizontal); self.h_maxR.setRange(10, 200); self.h_maxR.setValue(50)
        
        for s in [self.h_dp, self.h_minDist, self.h_param1, self.h_param2, self.h_minR, self.h_maxR]:
            s.valueChanged.connect(self.update_preview)
            
        f_hough.addRow("Разрешение (dp):", self.h_dp)
        f_hough.addRow("Мин. дистанция:", self.h_minDist)
        f_hough.addRow("Чувствит. границ:", self.h_param1)
        f_hough.addRow("Порог центра:", self.h_param2)
        f_hough.addRow("Min Radius:", self.h_minR)
        f_hough.addRow("Max Radius:", self.h_maxR)
        p_hough.setLayout(f_hough)
        self.stack.addWidget(p_hough)
        
        # Watershed Controls
        p_water = QWidget()
        f_water = QFormLayout()
        self.w_thresh = QSlider(Qt.Horizontal); self.w_thresh.setRange(0, 255); self.w_thresh.setValue(127)
        self.w_sep = QSlider(Qt.Horizontal); self.w_sep.setRange(1, 95); self.w_sep.setValue(40)
        self.w_minArea = QSlider(Qt.Horizontal); self.w_minArea.setRange(1, 200); self.w_minArea.setValue(20)
        
        for s in [self.w_thresh, self.w_sep, self.w_minArea]: s.valueChanged.connect(self.update_preview)
        
        f_water.addRow("Порог яркости:", self.w_thresh)
        f_water.addRow("Разделение (%):", self.w_sep)
        f_water.addRow("Min Area:", self.w_minArea)
        p_water.setLayout(f_water)
        self.stack.addWidget(p_water)
        
        form.addWidget(self.stack)
        
        self.lbl_stats = QLabel("...")
        self.lbl_stats.setFont(QFont("Arial", 11, QFont.Bold))
        self.lbl_stats.setStyleSheet("color: #2e7d32;")
        form.addWidget(self.lbl_stats)
        
        form.addStretch()
        
        btns = QHBoxLayout()
        b_ok = QPushButton("Принять"); b_ok.clicked.connect(self.accept)
        b_ok.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
        b_cn = QPushButton("Отмена"); b_cn.clicked.connect(self.reject)
        b_cn.setStyleSheet("padding: 10px;")
        btns.addWidget(b_ok); btns.addWidget(b_cn)
        form.addLayout(btns)
        
        layout.addWidget(controls, stretch=1)
        self.setLayout(layout)

    def resizeEvent(self, event):
        """Событие изменения размера окна. Перерисовываем картинку, чтобы вписать в поле."""
        self.update_image_view()
        super().resizeEvent(event)

    def update_image_view(self):
        """Масштабирует текущую картинку под размер виджета QLabel"""
        if self.current_display_img is None: return
        
        h, w, c = self.current_display_img.shape
        pix = QPixmap.fromImage(QImage(self.current_display_img.data, w, h, 3*w, QImage.Format_RGB888))
        
        # Масштабируем пиксмап под текущий размер лейбла (KeepAspectRatio)
        target_size = self.lbl_result.size()
        # Защита от нулевого размера при инициализации
        if target_size.width() < 10 or target_size.height() < 10:
            target_size = QSize(600, 500)
            
        self.lbl_result.setPixmap(pix.scaled(target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def update_preview(self):
        method = self.combo.currentIndex()
        self.stack.setCurrentIndex(method)
        
        display = self.original_image.copy()
        debug_view = np.zeros_like(self.gray_image)
        sizes = []
        count = 0
        
        if method == 0: # Hough
            dp = self.h_dp.value()/10.0
            md = self.h_minDist.value()
            p1 = self.h_param1.value()
            p2 = self.h_param2.value()
            
            blur = cv2.GaussianBlur(self.gray_image, (9,9), 2)
            debug_view = cv2.Canny(blur, p1/2, p1)
            
            circles = cv2.HoughCircles(blur, cv2.HOUGH_GRADIENT, dp, md, param1=p1, param2=p2, 
                                       minRadius=self.h_minR.value(), maxRadius=self.h_maxR.value())
            
            if circles is not None:
                circles = np.uint16(np.around(circles))
                for i in circles[0, :]:
                    cv2.circle(display, (i[0], i[1]), i[2], (0,255,0), 2) 
                    cv2.circle(display, (i[0], i[1]), 2, (0,0,255), 3)
                    sizes.append(2*i[2]*self.nm_per_pixel)
                    count += 1
        else: # Watershed
            _, thresh = cv2.threshold(self.gray_image, self.w_thresh.value(), 255, cv2.THRESH_BINARY)
            kernel = np.ones((3,3),np.uint8)
            opening = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=2)
            debug_view = opening.copy()
            dist = cv2.distanceTransform(opening, cv2.DIST_L2, 5)
            _, fg = cv2.threshold(dist, self.w_sep.value()/100.0*dist.max(), 255, 0)
            fg = np.uint8(fg)
            unk = cv2.subtract(cv2.dilate(opening,kernel,3), fg)
            _, mk = cv2.connectedComponents(fg); mk+=1; mk[unk==255]=0
            mk = cv2.watershed(display, mk)
            for m in np.unique(mk):
                if m > 1:
                    mask = np.zeros_like(self.gray_image); mask[mk==m]=255
                    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    if cnts and cv2.contourArea(cnts[0]) > self.w_minArea.value():
                        sizes.append(2*np.sqrt(cv2.contourArea(cnts[0])/np.pi)*self.nm_per_pixel)
                        cv2.drawContours(display, cnts, -1, (255,0,0), 2)
                        count +=1

        # 1. Update Data
        self.current_display_img = display
        self.result_stats = sizes
        self.result_img = display
        
        # 2. Render Main Image (Fit to label)
        self.update_image_view()
        
        # 3. Render Debug
        h_d, w_d = debug_view.shape
        debug_rgb = cv2.cvtColor(debug_view, cv2.COLOR_GRAY2RGB)
        pix_d = QPixmap.fromImage(QImage(debug_rgb.data, w_d, h_d, 3*w_d, QImage.Format_RGB888))
        self.lbl_debug.setPixmap(pix_d.scaled(self.lbl_debug.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        m_sz = np.mean(sizes) if sizes else 0
        self.lbl_stats.setText(f"Найдено: {count}\nСредний D: {m_sz:.2f} нм")

    def get_results(self): return self.result_stats, self.result_img

# --- Canvas ---
class ImageCanvas(QGraphicsView):
    scale_defined = pyqtSignal(float); roi_defined = pyqtSignal(QRectF)
    def __init__(self):
        super().__init__(); self.scene=QGraphicsScene(self); self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing); self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.mode=MODE_VIEW; self.pixmap_item=None; self.start_point=None; self.current_item=None; self.pixels_per_unit=None 
    def set_image_new(self, pixmap):
        self.scene.clear(); self.pixmap_item=QGraphicsPixmapItem(pixmap); self.scene.addItem(self.pixmap_item); self.fitInView(self.pixmap_item, Qt.KeepAspectRatio); self.pixels_per_unit=None 
    def update_image_content(self, pixmap):
        if self.pixmap_item: self.pixmap_item.setPixmap(pixmap)
        else: self.set_image_new(pixmap)
    def set_mode(self, m):
        self.mode=m; self.setDragMode(QGraphicsView.ScrollHandDrag if m==MODE_VIEW else QGraphicsView.NoDrag)
        self.setCursor(Qt.OpenHandCursor if m==MODE_VIEW else Qt.CrossCursor)
    def wheelEvent(self, e): z=1.15; self.scale(z,z) if e.angleDelta().y()>0 else self.scale(1/z,1/z)
    def mousePressEvent(self, e):
        if not self.pixmap_item: return
        if e.button()==Qt.LeftButton and self.mode!=MODE_VIEW:
            p=self.mapToScene(e.pos()); self.start_point=p; pen=QPen(QColor(0,255,0),2)
            if self.mode==MODE_SCALE: self.current_item=QGraphicsLineItem(p.x(),p.y(),p.x(),p.y()); self.current_item.setPen(pen); self.scene.addItem(self.current_item)
            elif self.mode==MODE_ROI: pen.setColor(QColor(255,0,0)); self.current_item=QGraphicsRectItem(p.x(),p.y(),0,0); self.current_item.setPen(pen); self.scene.addItem(self.current_item)
        super().mousePressEvent(e)
    def mouseMoveEvent(self, e):
        if self.mode!=MODE_VIEW and self.start_point and self.current_item:
            p=self.mapToScene(e.pos())
            if self.mode==MODE_SCALE: l=self.current_item.line(); l.setP2(p); self.current_item.setLine(l)
            elif self.mode==MODE_ROI: self.current_item.setRect(QRectF(self.start_point,p).normalized())
        super().mouseMoveEvent(e)
    def mouseReleaseEvent(self, e):
        if e.button()==Qt.LeftButton and self.mode!=MODE_VIEW and self.start_point:
            if self.mode==MODE_SCALE: 
                if self.current_item.line().length()>0: self._ask(self.current_item.line().length())
                self.scene.removeItem(self.current_item)
            elif self.mode==MODE_ROI: self.roi_defined.emit(self.current_item.rect()); self.scene.removeItem(self.current_item)
            self.start_point=None; self.current_item=None; self.set_mode(MODE_VIEW)
        super().mouseReleaseEvent(e)
    def _ask(self, px):
        v,ok=QInputDialog.getDouble(self,"Scale","Length (nm):",200,0,100000,1)
        if ok and v>0: self.pixels_per_unit=px/v; self.scale_defined.emit(self.pixels_per_unit)

# --- Main Window ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SEM Analyzer v4.5 (Blur & Resizing)")
        self.resize(1400, 900)
        self.original_cv_image = None
        self.init_ui()

    def init_ui(self):
        self.canvas = ImageCanvas()
        self.canvas.scale_defined.connect(lambda x: self.lbl_status.setText(f"Scale: 1nm = {x:.4f}px"))
        self.canvas.roi_defined.connect(self.on_roi_defined)
        self.setCentralWidget(self.canvas)

        tb = QToolBar("Tools")
        tb.setIconSize(QSize(24, 24))
        tb.setStyleSheet("""
            QToolButton { background-color: #f0f0f0; border: 1px solid #b0b0b0; border-radius: 4px; padding: 6px 12px; margin: 4px; font-weight: bold; color: #333; }
            QToolButton:hover { background-color: #e0e0e0; border: 1px solid #0078d7; }
            QToolButton:checked { background-color: #cce8ff; border: 2px solid #005a9e; }
        """)
        self.addToolBar(tb)
        a1 = QAction("📂 Открыть фото", self); a1.triggered.connect(self.load_image); tb.addAction(a1)
        tb.addSeparator()
        self.a_scale = QAction("📏 Линейка", self); self.a_scale.setCheckable(True)
        self.a_scale.triggered.connect(lambda: self.set_tool_mode(MODE_SCALE)); tb.addAction(self.a_scale)
        self.a_roi = QAction("🔍 Анализ", self); self.a_roi.setCheckable(True)
        self.a_roi.triggered.connect(lambda: self.set_tool_mode(MODE_ROI)); tb.addAction(self.a_roi)
        self.lbl_status = QLabel("Готов к работе"); self.statusBar().addWidget(self.lbl_status)

        # Dock Panel
        self.dock = QDockWidget("Обработка изображения", self)
        self.dock.setAllowedAreas(Qt.RightDockWidgetArea | Qt.LeftDockWidgetArea)
        dock_content = QWidget(); dock_layout = QVBoxLayout(dock_content)
        
        # 1. FFT
        gb_fft = QGroupBox("1. Удаление полос (FFT)")
        ly_fft = QVBoxLayout()
        self.chk_fft = QCheckBox("Включить фильтр"); self.chk_fft.stateChanged.connect(self.process_image)
        ly_fft.addWidget(self.chk_fft)
        ly_fft.addWidget(QLabel("Радиус защиты:"))
        self.sl_fft_rad = QSlider(Qt.Horizontal); self.sl_fft_rad.setRange(5, 100); self.sl_fft_rad.setValue(15)
        self.sl_fft_rad.valueChanged.connect(self.process_image)
        ly_fft.addWidget(self.sl_fft_rad)
        gb_fft.setLayout(ly_fft); dock_layout.addWidget(gb_fft)
        
        # 2. Blur (НОВОЕ)
        gb_blur = QGroupBox("2. Сглаживание (Шум)")
        ly_blur = QVBoxLayout()
        ly_blur.addWidget(QLabel("Сила размытия:"))
        self.sl_blur = QSlider(Qt.Horizontal); self.sl_blur.setRange(0, 10); self.sl_blur.setValue(0)
        self.sl_blur.valueChanged.connect(self.process_image)
        ly_blur.addWidget(self.sl_blur)
        gb_blur.setLayout(ly_blur); dock_layout.addWidget(gb_blur)

        # 3. BC
        gb_bc = QGroupBox("3. Яркость и Контраст")
        ly_bc = QVBoxLayout()
        ly_bc.addWidget(QLabel("Яркость:"))
        self.sl_bright = QSlider(Qt.Horizontal); self.sl_bright.setRange(-100, 100); self.sl_bright.setValue(0)
        self.sl_bright.valueChanged.connect(self.process_image)
        ly_bc.addWidget(self.sl_bright)
        ly_bc.addWidget(QLabel("Контраст:"))
        self.sl_contr = QSlider(Qt.Horizontal); self.sl_contr.setRange(-100, 100); self.sl_contr.setValue(0)
        self.sl_contr.valueChanged.connect(self.process_image)
        ly_bc.addWidget(self.sl_contr)
        btn_reset = QPushButton("Сброс настроек"); btn_reset.clicked.connect(self.reset_adjustments)
        ly_bc.addWidget(btn_reset)
        gb_bc.setLayout(ly_bc); dock_layout.addWidget(gb_bc)
        
        dock_layout.addStretch()
        self.dock.setWidget(dock_content); self.addDockWidget(Qt.RightDockWidgetArea, self.dock)

    def set_tool_mode(self, mode):
        self.a_scale.setChecked(mode == MODE_SCALE)
        self.a_roi.setChecked(mode == MODE_ROI)
        self.canvas.set_mode(mode)

    def load_image(self):
        f, _ = QFileDialog.getOpenFileName(self, "Open", "", "Img (*.png *.jpg *.tif)")
        if f:
            px = QPixmap(f)
            if not px.isNull():
                self.original_cv_image = ImageConverter.qpixmap_to_cv(px)
                self.canvas.set_image_new(px) 
                self.reset_adjustments()

    def reset_adjustments(self):
        self.sl_bright.setValue(0); self.sl_contr.setValue(0)
        self.chk_fft.setChecked(False); self.sl_fft_rad.setValue(15)
        self.sl_blur.setValue(0) # Сброс размытия
        if self.original_cv_image is not None: self.process_image()

    def process_image(self):
        if self.original_cv_image is None: return
        img = self.original_cv_image.copy()
        
        # 1. FFT
        if self.chk_fft.isChecked():
            img = ImageProcessor.remove_stripes_fft(img, mask_radius=self.sl_fft_rad.value())
        
        # 2. Blur (Denoise)
        blur_val = self.sl_blur.value()
        if blur_val > 0:
            img = ImageProcessor.apply_blur(img, blur_val)

        # 3. Brightness/Contrast
        b = self.sl_bright.value(); c = self.sl_contr.value()
        img = ImageProcessor.apply_brightness_contrast(img, brightness=b*1.2, contrast=c*1.2)
        
        self.processed_cv_image = img
        self.canvas.update_image_content(ImageConverter.cv_to_qpixmap(img))

    def on_roi_defined(self, rect):
        if self.canvas.pixels_per_unit is None: QMessageBox.warning(self,"Err","Нет масштаба!"); return
        x, y, w, h = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
        full_h, full_w, _ = self.processed_cv_image.shape
        if x < 0: x=0; 
        if y < 0: y=0
        if x+w > full_w: w = full_w - x
        if y+h > full_h: h = full_h - y
        if w < 10 or h < 10: return

        roi = self.processed_cv_image[y:y+h, x:x+w].copy()
        d = TuningDialog(roi, 1.0/self.canvas.pixels_per_unit, self)
        if d.exec_() == QDialog.Accepted:
            sizes, img = d.get_results()
            self.show_graphs(sizes, img)
        self.set_tool_mode(MODE_VIEW)

    def show_graphs(self, sizes, img):
        if not sizes: return
        sizes = np.array(sizes)
        plt.figure(figsize=(10,5))
        plt.subplot(1,2,1); plt.imshow(img); plt.axis('off'); plt.title("Результат")
        plt.subplot(1,2,2)
        min_v = np.floor(min(sizes))
        max_v = np.ceil(max(sizes))
        bins = np.arange(min_v, max_v + 2, 1) 
        plt.hist(sizes, bins=bins, color='skyblue', edgecolor='black', alpha=0.8)
        plt.axvline(np.mean(sizes), color='red', linestyle='--', label=f'Mean: {np.mean(sizes):.2f}')
        plt.legend()
        plt.xlabel("Диаметр (нм)")
        plt.ylabel("Количество частиц")
        plt.title(f"Распределение (Шаг 1 нм)")
        plt.show()

if __name__ == "__main__":
    # Проверяем, не создан ли уже экземпляр приложения (актуально для IDE)
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    w = MainWindow()
    w.show()
    
    # Безопасный выход
    try:
        sys.exit(app.exec_())
    except SystemExit:
        pass