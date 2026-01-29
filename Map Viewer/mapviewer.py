import sys
import os
import io
import math
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout,
    QWidget, QPushButton, QFileDialog, QMessageBox, QListWidget, QListWidgetItem,
    QColorDialog, QMenu, QLabel, QSpinBox, QGroupBox, QTextBrowser, QCheckBox,
)
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QColor

import folium
import folium.plugins
import gpxpy
import gpxpy.gpx
import datetime

class MapWindow(QMainWindow):
    """
    Главное окно приложения для отображения карты и работы с GPX-файлами.
    Поддерживает загрузку и управление несколькими GPX-файлами.
    """
    def __init__(self):
        super().__init__()
        # Координаты Русского острова (Владивосток)
        self.current_latitude = 43.02370788234464
        self.current_longitude = 131.88237203165127
        self.current_zoom = 12  # Начальный масштаб

        self.setWindowTitle('Карта с GPX на PyQt5')
        self.setGeometry(100, 100, 1200, 800)  # x, y, width, height

        # Флаги и переменные для управления центрированием карты
        self._fit_bounds_on_next_redraw = False
        self._bounds_to_fit = None

        self.map_name = None

        # Словарь для хранения загруженных GPX-файлов: {путь_к_файлу: (объект_gpx, цвет)}
        self.loaded_gpx_files = {}
        # Список предопределенных цветов для путей
        self.path_colors = [
            "red", "blue", "green", "purple", "orange", "darkred", "lightred",
            "darkblue", "lightblue", "darkgreen", "lightgreen", "cadetblue",
            "darkpurple", "pink", "black", "gray", "lightgray"
        ]
        self.color_index_counter = 0  # Счетчик для выбора уникального цвета

        # Настройки толщины линий
        self.default_line_thickness = 2.5
        self.highlight_line_thickness = 5.0
        self.selected_gpx_path = None  # Путь к текущему выбранному файлу GPX

        # Настройка упрощения треков
        self.simplify_tolerance = 5.0  # Допуск упрощения по умолчанию: 5 метров.

        # Настройка режима тепловой карты
        self.heatmap_mode_enabled = False  # Флаг для включения/выключения тепловой карты
        self.heatmap_radius = 25  # Радиус по умолчанию для тепловой карты Folium
        self.heatmap_blur = 15  # Размытие по умолчанию для тепловой карты Folium
        
        # Настройка режима цветовой карты по скорости
        self.speed_color_mode_enabled = False
        self.speed_color_palette = [
            '#1d0092', '#0047ff', '#00b7ff', '#00fff5', '#ffc700', '#ff8400', '#ff0000'
        ]

        # Настройка отображения маркеров
        self.show_markers = True  # Флаг для включения/выключения отображения маркеров

        self.init_ui()
        # При первой загрузке, просто рисуем карту по умолчанию
        self.redraw_all_gpx_on_map()

    def init_ui(self):
        """
        Инициализация пользовательского интерфейса: кнопки, виджет карты и панель файлов.
        """
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Главный горизонтальный макет: карта слева, панель файлов справа
        main_horizontal_layout = QHBoxLayout(central_widget)

        # --- Левая часть: Панель кнопок и карта ---
        left_panel_layout = QVBoxLayout()

        # Панель навигационных кнопок
        nav_button_layout = QHBoxLayout()
        self.zoom_in_button = QPushButton('Увеличить')
        self.zoom_in_button.clicked.connect(self.zoom_in)
        nav_button_layout.addWidget(self.zoom_in_button)

        self.zoom_out_button = QPushButton('Уменьшить')
        self.zoom_out_button.clicked.connect(self.zoom_out)
        nav_button_layout.addWidget(self.zoom_out_button)

        self.center_button = QPushButton('Центрировать карту')
        self.center_button.clicked.connect(self.center_map)
        nav_button_layout.addWidget(self.center_button)
        
        left_panel_layout.addLayout(nav_button_layout)

        # Виджет для отображения карты
        self.browser = QWebEngineView()
        left_panel_layout.addWidget(self.browser)

        main_horizontal_layout.addLayout(left_panel_layout, 3) # Карта занимает 3/4 ширины

        # --- Правая часть: Панель управления файлами GPX и настройки ---
        right_panel_layout = QVBoxLayout()
        right_panel_layout.setContentsMargins(10, 0, 0, 0) # Отступ слева

        # Список загруженных GPX файлов
        self.gpx_list_widget = QListWidget()
        self.gpx_list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.gpx_list_widget.customContextMenuRequested.connect(self.show_context_menu)
        self.gpx_list_widget.itemSelectionChanged.connect(self.on_gpx_selection_changed)
        right_panel_layout.addWidget(self.gpx_list_widget)

        # Кнопки для управления файлами
        file_button_layout = QHBoxLayout()
        self.add_gpx_button = QPushButton('Добавить GPX')
        self.add_gpx_button.clicked.connect(self.add_gpx_file)
        file_button_layout.addWidget(self.add_gpx_button)

        self.remove_gpx_button = QPushButton('Удалить выбранный')
        self.remove_gpx_button.clicked.connect(self.remove_selected_gpx)
        file_button_layout.addWidget(self.remove_gpx_button)

        right_panel_layout.addLayout(file_button_layout)

        # --- Группа настроек отображения ---
        settings_group_box = QGroupBox("Настройки отображения")
        settings_layout = QVBoxLayout()

        # Настройка толщины линий по умолчанию
        default_thickness_layout = QHBoxLayout()
        default_thickness_layout.addWidget(QLabel("Толщина линий по умолчанию:"))
        self.default_thickness_spinbox = QSpinBox()
        self.default_thickness_spinbox.setRange(1, 10)
        self.default_thickness_spinbox.setValue(int(self.default_line_thickness))
        self.default_thickness_spinbox.valueChanged.connect(self.update_default_thickness)
        default_thickness_layout.addWidget(self.default_thickness_spinbox)
        settings_layout.addLayout(default_thickness_layout)

        # Настройка толщины выделенных линий
        highlight_thickness_layout = QHBoxLayout()
        highlight_thickness_layout.addWidget(QLabel("Толщина выделенных линий:"))
        self.highlight_thickness_spinbox = QSpinBox()
        self.highlight_thickness_spinbox.setRange(1, 15)
        self.highlight_thickness_spinbox.setValue(int(self.highlight_line_thickness))
        self.highlight_thickness_spinbox.valueChanged.connect(self.update_highlight_thickness)
        highlight_thickness_layout.addWidget(self.highlight_thickness_spinbox)
        settings_layout.addLayout(highlight_thickness_layout)

        # Настройка допуска упрощения
        simplify_layout = QHBoxLayout()
        simplify_layout.addWidget(QLabel("Допуск упрощения (м):"))
        self.simplify_tolerance_spinbox = QSpinBox()
        self.simplify_tolerance_spinbox.setRange(0, 100) # От 0 до 100 метров
        self.simplify_tolerance_spinbox.setValue(int(self.simplify_tolerance)) # Устанавливаем значение по умолчанию
        self.simplify_tolerance_spinbox.valueChanged.connect(self.update_simplify_tolerance)
        simplify_layout.addWidget(self.simplify_tolerance_spinbox)
        settings_layout.addLayout(simplify_layout)

        # Флажок для тепловой карты
        self.heatmap_checkbox = QCheckBox("Показать тепловую карту")
        self.heatmap_checkbox.setChecked(self.heatmap_mode_enabled)
        self.heatmap_checkbox.stateChanged.connect(self.toggle_heatmap_mode)
        settings_layout.addWidget(self.heatmap_checkbox)
        
        # Настройка радиуса тепловой карты
        heatmap_radius_layout = QHBoxLayout()
        heatmap_radius_layout.addWidget(QLabel("Радиус точки тепловой карты:"))
        self.heatmap_radius_spinbox = QSpinBox()
        self.heatmap_radius_spinbox.setRange(5, 100) # Диапазон от 5 до 100
        self.heatmap_radius_spinbox.setValue(self.heatmap_radius)
        self.heatmap_radius_spinbox.valueChanged.connect(self.update_heatmap_radius)
        heatmap_radius_layout.addWidget(self.heatmap_radius_spinbox)
        settings_layout.addLayout(heatmap_radius_layout)

        # Настройка размытия тепловой карты
        heatmap_blur_layout = QHBoxLayout()
        heatmap_blur_layout.addWidget(QLabel("Размытие тепловой карты:"))
        self.heatmap_blur_spinbox = QSpinBox()
        self.heatmap_blur_spinbox.setRange(5, 100) # Диапазон от 5 до 100
        self.heatmap_blur_spinbox.setValue(self.heatmap_blur)
        self.heatmap_blur_spinbox.valueChanged.connect(self.update_heatmap_blur)
        heatmap_blur_layout.addWidget(self.heatmap_blur_spinbox)
        settings_layout.addLayout(heatmap_blur_layout)
        
        # Флажок для режима цвета по скорости
        self.speed_color_checkbox = QCheckBox("Цвет трека по скорости")
        self.speed_color_checkbox.setChecked(self.speed_color_mode_enabled)
        self.speed_color_checkbox.stateChanged.connect(self.toggle_speed_color_mode)
        settings_layout.addWidget(self.speed_color_checkbox)

        # Флажок для отображения маркеров
        self.show_markers_checkbox = QCheckBox("Показать маркеры")
        self.show_markers_checkbox.setChecked(self.show_markers)
        self.show_markers_checkbox.stateChanged.connect(self.toggle_markers_visibility)
        settings_layout.addWidget(self.show_markers_checkbox)


        # Кнопка "Применить"
        self.apply_settings_button = QPushButton('Применить настройки')
        self.apply_settings_button.clicked.connect(self.apply_settings)
        settings_layout.addWidget(self.apply_settings_button)

        settings_group_box.setLayout(settings_layout)
        right_panel_layout.addWidget(settings_group_box)
        
        # --- Группа для статистики GPX ---
        gpx_stats_group_box = QGroupBox("Статистика по GPX")
        stats_layout = QVBoxLayout()
        self.gpx_stats_text_browser = QTextBrowser()
        self.gpx_stats_text_browser.setMinimumHeight(100) # Минимальная высота
        self.gpx_stats_text_browser.setReadOnly(True)
        stats_layout.addWidget(self.gpx_stats_text_browser)
        gpx_stats_group_box.setLayout(stats_layout)
        right_panel_layout.addWidget(gpx_stats_group_box)
        # --- КОНЕЦ НОВОГО ЭЛЕМЕНТА ---

        right_panel_layout.addStretch(1)

        main_horizontal_layout.addLayout(right_panel_layout, 1)

    def create_folium_map(self):
        """
        Создает объект карты Folium с текущими координатами и масштабом.
        """
        m = folium.Map(
            location=[self.current_latitude, self.current_longitude],
            zoom_start=self.current_zoom,
            tiles='OpenStreetMap',
            attr='© OpenStreetMap contributors'
        )
        return m
        
    def _get_color_from_speed(self, speed, min_speed, max_speed):
        """
        Определяет цвет на основе скорости, используя заданную палитру.
        """
        if max_speed == min_speed:
            return self.speed_color_palette[0]
        
        # Нормализуем скорость от 0 до 1
        normalized_speed = (speed - min_speed) / (max_speed - min_speed)
        
        num_colors = len(self.speed_color_palette)
        # Выбираем индекс цвета
        color_index = math.floor(normalized_speed * (num_colors - 1))
        
        # Убеждаемся, что индекс в пределах
        color_index = max(0, min(color_index, num_colors - 1))
        
        return self.speed_color_palette[color_index]
        
    def redraw_all_gpx_on_map(self):
        """
        Перерисовывает карту, добавляя на нее все загруженные GPX-файлы или тепловую карту.
        """
        # Создаем новую чистую карту, используя текущие координаты и масштаб
        self.map = self.create_folium_map()
        
        self.map_name = self.map.get_name()
        
        temp_color_index_counter = 0
        
        all_points_for_heatmap = []

        for file_path, (original_gpx_obj, current_color) in self.loaded_gpx_files.items():
            # Клонируем GPX объект для упрощения, чтобы не изменять оригинал
            gpx_to_draw = original_gpx_obj.clone()
            if self.simplify_tolerance > 0:
                gpx_to_draw.simplify(max_distance=self.simplify_tolerance)
            
            # Если включен режим тепловой карты, собираем все точки и пропускаем отрисовку треков
            if self.heatmap_mode_enabled:
                for track in gpx_to_draw.tracks:
                    for segment in track.segments:
                        for p in segment.points:
                            if p.latitude is not None and p.longitude is not None:
                                all_points_for_heatmap.append([p.latitude, p.longitude])
                continue # Переходим к следующему файлу, треки не рисуем
                
            # Если включен режим цвета по скорости
            if self.speed_color_mode_enabled:
                for track in gpx_to_draw.tracks:
                    # Собираем все точки для расчета скоростей
                    points = []
                    for segment in track.segments:
                        points.extend(segment.points)
                    
                    if len(points) < 2:
                        continue
                        
                    # Расчет скоростей и определение диапазона
                    all_speeds = []
                    for i in range(len(points) - 1):
                        speed = points[i].speed_between(points[i+1])
                        if speed is not None:
                            all_speeds.append(speed)
                    
                    if not all_speeds:
                        # Если нет данных о скорости, рисуем сплошной серый трек
                        line_weight = self.highlight_line_thickness if file_path == self.selected_gpx_path else self.default_line_thickness
                        points_for_line = [(p.latitude, p.longitude) for p in points if p.latitude is not None and p.longitude is not None]
                        if len(points_for_line) > 1:
                            folium.PolyLine(
                                points_for_line, 
                                color='gray', 
                                weight=line_weight, 
                                opacity=1,
                                tooltip=f"{os.path.basename(file_path)} - {track.name if track.name else 'Трек'}"
                            ).add_to(self.map)
                        continue
                        
                    min_speed = min(all_speeds)
                    max_speed = max(all_speeds)
                    
                    # Отрисовка по сегментам, окрашенным по скорости
                    for i in range(len(points) - 1):
                        p1 = points[i]
                        p2 = points[i+1]
                        
                        speed = p1.speed_between(p2)
                        
                        if speed is not None:
                            color = self._get_color_from_speed(speed, min_speed, max_speed)
                            line_weight = self.highlight_line_thickness if file_path == self.selected_gpx_path else self.default_line_thickness
                            
                            folium.PolyLine(
                                [(p1.latitude, p1.longitude), (p2.latitude, p2.longitude)],
                                color=color,
                                weight=line_weight,
                                opacity=1,
                                tooltip=f"Скорость: {speed * 3.6:.2f} км/ч"
                            ).add_to(self.map)

            else: # Если НЕ режим тепловой карты И НЕ режим скорости, рисуем отдельные треки
                if not current_color:
                    current_color = self.path_colors[temp_color_index_counter % len(self.path_colors)]
                    temp_color_index_counter += 1

                line_weight = self.highlight_line_thickness if file_path == self.selected_gpx_path else self.default_line_thickness

                for track in gpx_to_draw.tracks:
                    for segment in track.segments:
                        points = [(p.latitude, p.longitude) for p in segment.points if p.latitude is not None and p.longitude is not None]
                        if points:
                            folium.PolyLine(points, color=current_color, weight=line_weight, opacity=1,
                                            tooltip=f"{os.path.basename(file_path)} - {track.name if track.name else 'Трек'}").add_to(self.map)

                # Отображаем маркеры, если не в режиме тепловой карты и не в режиме скорости
                if self.show_markers:
                    for waypoint in gpx_to_draw.waypoints:
                        if waypoint.latitude is not None and waypoint.longitude is not None:
                            folium.Marker(
                                location=[waypoint.latitude, waypoint.longitude],
                                popup=waypoint.name if waypoint.name else os.path.basename(file_path),
                                tooltip=waypoint.name if waypoint.name else os.path.basename(file_path),
                                icon=folium.Icon(color=current_color, icon='info-sign')
                            ).add_to(self.map)

                    for route in gpx_to_draw.routes:
                        route_points = [(p.latitude, p.longitude) for p in route.points if p.latitude is not None and p.longitude is not None]
                        if route_points:
                            folium.PolyLine(route_points, color=current_color, weight=line_weight, opacity=1, dash_array="5, 5",
                                            tooltip=f"{os.path.basename(file_path)} - {route.name if route.name else 'Маршрут'}").add_to(self.map)

        # Добавляем тепловую карту, если режим включен и есть точки
        if self.heatmap_mode_enabled and all_points_for_heatmap:
            folium.plugins.HeatMap(all_points_for_heatmap, radius=self.heatmap_radius, blur=self.heatmap_blur).add_to(self.map)


        if self._fit_bounds_on_next_redraw and self._bounds_to_fit:
            self.map.fit_bounds(self._bounds_to_fit)
            self._fit_bounds_on_next_redraw = False
            self._bounds_to_fit = None

        # Для корректного отображения Folium на QWebEngineView, сохраняем в BytesIO, затем декодируем
        data = io.BytesIO()
        self.map.save(data, close_file=False)
        self.browser.setHtml(data.getvalue().decode())


    def _create_get_state_js(self):
        """
        Создает JS-код для получения текущего центра и масштаба карты,
        используя сохраненное имя объекта карты.
        """
        if not self.map_name:
            return "(() => null)();"
        
        return f"""
        (() => {{
            const map = window.{self.map_name};
            if (map && map.getCenter && map.getZoom) {{
                const center = map.getCenter();
                const zoom = map.getZoom();
                return {{'lat': center.lat, 'lon': center.lng, 'zoom': zoom}};
            }}
            return null;
        }})();
        """

    def _update_map_from_browser_state_and_redraw(self, result):
        """
        Callback-функция. Обновляет состояние Python (координаты, масштаб)
        на основе данных из JS и запускает перерисовку.
        """
        if result and 'lat' in result and 'lon' in result and 'zoom' in result:
            self.current_latitude = result['lat']
            self.current_longitude = result['lon']
            self.current_zoom = result['zoom']
        
        self._fit_bounds_on_next_redraw = False
        self._bounds_to_fit = None
        
        self.redraw_all_gpx_on_map()

    def _trigger_redraw_with_current_map_state(self):
        """
        Унифицированный способ перерисовки карты с сохранением текущего положения.
        """
        js_code = self._create_get_state_js()
        self.browser.page().runJavaScript(js_code, self._update_map_from_browser_state_and_redraw)

    def add_gpx_file(self):
        """
        Открывает диалог выбора GPX-файлов, парсит их и добавляет в список.
        """
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "Выберите GPX файлы", "", "GPX Files (*.gpx);;All Files (*)"
        )
        if not file_paths:
            return

        new_files_added = False
        
        for file_path in file_paths:
            if file_path in self.loaded_gpx_files:
                QMessageBox.information(self, "Информация", f"Файл '{os.path.basename(file_path)}' уже загружен.")
                continue

            try:
                with open(file_path, 'r', encoding='utf-8') as gpx_file:
                    gpx = gpxpy.parse(gpx_file)

                initial_color = self.path_colors[self.color_index_counter % len(self.path_colors)]
                self.color_index_counter += 1

                self.loaded_gpx_files[file_path] = (gpx, initial_color)
                
                item = QListWidgetItem(os.path.basename(file_path))
                item.setData(Qt.UserRole, file_path)
                self.gpx_list_widget.addItem(item)
                new_files_added = True

            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить GPX файл '{os.path.basename(file_path)}': {e}")
        
        if new_files_added:
            self._trigger_redraw_with_current_map_state()
            self.update_gpx_stats() # Обновляем статистику после добавления

    def on_gpx_selection_changed(self):
        """
        Обработчик изменения выбора в списке GPX-файлов.
        """
        selected_items = self.gpx_list_widget.selectedItems()
        if selected_items:
            self.selected_gpx_path = selected_items[0].data(Qt.UserRole)
        else:
            self.selected_gpx_path = None
        
        self._trigger_redraw_with_current_map_state()
        self.update_gpx_stats() # Обновляем статистику при изменении выбора

    def remove_selected_gpx(self):
        """
        Удаляет выбранные GPX-файлы из списка и с карты.
        """
        selected_items = self.gpx_list_widget.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Предупреждение", "Пожалуйста, выберите файл для удаления.")
            return

        reply = QMessageBox.question(self, 'Подтверждение удаления',
                                     "Вы уверены, что хотите удалить выбранные файлы?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            for item in selected_items:
                file_path = item.data(Qt.UserRole)
                if file_path in self.loaded_gpx_files:
                    del self.loaded_gpx_files[file_path]
                self.gpx_list_widget.takeItem(self.gpx_list_widget.row(item))

            if not self.loaded_gpx_files:
                self.selected_gpx_path = None

            self._trigger_redraw_with_current_map_state()
            self.update_gpx_stats() # Обновляем статистику после удаления

    def show_context_menu(self, pos):
        """
        Отображает контекстное меню при правом клике на элементе списка.
        """
        item = self.gpx_list_widget.itemAt(pos)
        if item:
            menu = QMenu(self)
            change_color_action = menu.addAction("Изменить цвет")
            remove_action = menu.addAction("Удалить")
            
            action = menu.exec_(self.gpx_list_widget.mapToGlobal(pos))

            if action == change_color_action:
                self.change_gpx_color(item)
            elif action == remove_action:
                self.gpx_list_widget.setCurrentItem(item)
                self.remove_selected_gpx()

    def change_gpx_color(self, item):
        """
        Открывает диалог выбора цвета для выбранного GPX-файла и обновляет его цвет.
        """
        file_path = item.data(Qt.UserRole)
        if file_path not in self.loaded_gpx_files:
            return

        gpx_obj, current_color_str = self.loaded_gpx_files[file_path]
        initial_color = QColor(current_color_str)

        color = QColorDialog.getColor(initial_color, self, "Выберите цвет для пути")

        if color.isValid():
            new_color_hex = color.name()
            self.loaded_gpx_files[file_path] = (gpx_obj, new_color_hex)
            self._trigger_redraw_with_current_map_state()

    def update_default_thickness(self, value):
        self.default_line_thickness = float(value)
        self.apply_settings()

    def update_highlight_thickness(self, value):
        self.highlight_line_thickness = float(value)
        self.apply_settings()

    def update_simplify_tolerance(self, value):
        """Обновляет допуск упрощения."""
        self.simplify_tolerance = float(value)
        self.apply_settings()

    def update_heatmap_radius(self, value):
        """Обновляет радиус точек тепловой карты."""
        self.heatmap_radius = value
        self.apply_settings()

    def update_heatmap_blur(self, value):
        """Обновляет размытие тепловой карты."""
        self.heatmap_blur = value
        self.apply_settings()

    def toggle_heatmap_mode(self, state):
        """Переключает режим тепловой карты."""
        self.heatmap_mode_enabled = (state == Qt.Checked)
        if self.heatmap_mode_enabled:
            # Отключаем другие режимы, которые конфликтуют
            self.speed_color_checkbox.setChecked(False)
        self.apply_settings()

    def toggle_speed_color_mode(self, state):
        """Переключает режим цветового кодирования по скорости."""
        self.speed_color_mode_enabled = (state == Qt.Checked)
        if self.speed_color_mode_enabled:
            # Отключаем другие режимы, которые конфликтуют
            self.heatmap_checkbox.setChecked(False)
        self.apply_settings()

    def toggle_markers_visibility(self, state):
        """Переключает отображение маркеров."""
        self.show_markers = (state == Qt.Checked)
        self.apply_settings()

    def apply_settings(self):
        """
        Применяет настройки отображения и перерисовывает карту с сохранением положения.
        """
        self._trigger_redraw_with_current_map_state()

    def zoom_in(self):
        """
        Увеличивает масштаб карты, сохраняя текущий центр.
        """
        if not self.map_name: return

        js_code = f"""
        (() => {{
            const map = window.{self.map_name};
            if (map && map.getCenter && map.getZoom) {{
                const center = map.getCenter();
                let zoom = map.getZoom();
                zoom = Math.min(zoom + 1, 18); // Увеличиваем зум и ограничиваем
                return {{'lat': center.lat, 'lon': center.lng, 'zoom': zoom}};
            }}
            return null;
        }})();
        """
        self.browser.page().runJavaScript(js_code, self._update_map_from_browser_state_and_redraw)

    def zoom_out(self):
        """
        Уменьшает масштаб карты, сохраняя текущий центр.
        """
        if not self.map_name: return

        js_code = f"""
        (() => {{
            const map = window.{self.map_name};
            if (map && map.getCenter && map.getZoom) {{
                const center = map.getCenter();
                let zoom = map.getZoom();
                zoom = Math.max(zoom - 1, 1); // Уменьшаем зум и ограничиваем
                return {{'lat': center.lat, 'lon': center.lng, 'zoom': zoom}};
            }}
            return null;
        }})();
        """
        self.browser.page().runJavaScript(js_code, self._update_map_from_browser_state_and_redraw)

    def center_map(self):
        """
        Центрирует карту на всех загруженных GPX-файлах или на исходной позиции.
        """
        # Создаем временный пустой объект GPX для агрегирования границ
        all_gpx_data = gpxpy.gpx.GPX()
        has_points = False
        for gpx_obj, _ in self.loaded_gpx_files.values():
            # Объединяем треки, путевые точки и маршруты
            for track in gpx_obj.tracks:
                all_gpx_data.tracks.append(track)
            for waypoint in gpx_obj.waypoints:
                all_gpx_data.waypoints.append(waypoint)
            for route in gpx_obj.routes:
                all_gpx_data.routes.append(route)
            
            if gpx_obj.tracks or gpx_obj.waypoints or gpx_obj.routes:
                has_points = True

        bounds = all_gpx_data.get_bounds()
        
        if has_points and bounds and bounds.min_latitude is not None:
            min_lat = bounds.min_latitude
            max_lat = bounds.max_latitude
            min_lon = bounds.min_longitude
            max_lon = bounds.max_longitude
            
            self._bounds_to_fit = [[min_lat, min_lon], [max_lat, max_lon]]
            self._fit_bounds_on_next_redraw = True
        else:
            # Если GPX-файлов нет или в них нет координат, возвращаемся к исходной позиции
            self.current_latitude = 43.02370788234464
            self.current_longitude = 131.88237203165127
            self.current_zoom = 12
            self._fit_bounds_on_next_redraw = False
            self._bounds_to_fit = None

        self.redraw_all_gpx_on_map()

    def update_gpx_stats(self):
        """
        Обновляет текстовое поле со статистикой для выбранного GPX-файла.
        """
        stats_text = ""
        if self.selected_gpx_path and self.selected_gpx_path in self.loaded_gpx_files:
            gpx_obj, _ = self.loaded_gpx_files[self.selected_gpx_path]
            
            stats_text += f"<h3>{os.path.basename(self.selected_gpx_path)}</h3>"
            
            # Длина трека
            length_2d = gpx_obj.length_2d()
            if length_2d is not None:
                stats_text += f"<b>Длина (2D):</b> {length_2d / 1000:.2f} км<br>"
            
            length_3d = gpx_obj.length_3d()
            if length_3d is not None and abs(length_3d - length_2d) > 0.1: # Показываем 3D только если отличается от 2D
                stats_text += f"<b>Длина (3D):</b> {length_3d / 1000:.2f} км<br>"

            # Изменение высоты
            uphill, downhill = gpx_obj.get_uphill_downhill()
            if uphill is not None and downhill is not None:
                stats_text += f"<b>Набор высоты:</b> {uphill:.0f} м<br>"
                stats_text += f"<b>Сброс высоты:</b> {downhill:.0f} м<br>"
            
            # Время в пути и средняя/максимальная скорость
            moving_data = gpx_obj.get_moving_data()
            if moving_data:
                # Время в движении
                if moving_data.moving_time is not None:
                    total_seconds = moving_data.moving_time
                    hours, remainder = divmod(total_seconds, 3600)
                    minutes, seconds = divmod(remainder, 60)
                    stats_text += f"<b>Время в движении:</b> {int(hours)} ч {int(minutes)} мин {int(seconds)} сек<br>"
                    
                    # Расчет средней скорости: длина трека / время в движении
                    if length_2d is not None and total_seconds > 0:
                        avg_speed_mps = length_2d / total_seconds # Скорость в метрах в секунду
                        avg_speed_kmh = avg_speed_mps * 3.6 # Переводим в км/ч
                        stats_text += f"<b>Средняя скорость:</b> {avg_speed_kmh:.2f} км/ч<br>"
                
                # Максимальная скорость
                if hasattr(moving_data, 'max_speed') and moving_data.max_speed is not None:
                    max_speed_kmh = moving_data.max_speed * 3.6 # max_speed обычно в м/с
                    stats_text += f"<b>Макс. скорость:</b> {max_speed_kmh:.2f} км/ч<br>"

            # Общее время (от первой до последней точки)
            time_bounds = gpx_obj.get_time_bounds()
            if time_bounds and time_bounds.start_time and time_bounds.end_time:
                total_duration = time_bounds.end_time - time_bounds.start_time
                total_hours = total_duration.total_seconds() / 3600
                stats_text += f"<b>Общее время:</b> {total_hours:.2f} ч<br>"
                
            # Количество треков, точек, маршрутов
            stats_text += f"<b>Треков:</b> {len(gpx_obj.tracks)}<br>"
            stats_text += f"<b>Путевых точек:</b> {len(gpx_obj.waypoints)}<br>"
            stats_text += f"<b>Маршрутов:</b> {len(gpx_obj.routes)}<br>"

            # Информация о дате/времени трека (берем из первого трека, если есть)
            if gpx_obj.tracks:
                for track in gpx_obj.tracks:
                    if track.segments and track.segments[0].points:
                        start_time = track.segments[0].points[0].time
                        end_time = track.segments[-1].points[-1].time
                        if start_time and end_time:
                            stats_text += f"<b>Начало:</b> {start_time.strftime('%Y-%m-%d %H:%M:%S')}<br>"
                            stats_text += f"<b>Окончание:</b> {end_time.strftime('%Y-%m-%d %H:%M:%S')}<br>"
                            break # Берем только первый трек для общей даты

        self.gpx_stats_text_browser.setHtml(stats_text)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MapWindow()
    window.show()
    sys.exit(app.exec_())