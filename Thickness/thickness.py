import sys
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QLabel, QDialog,
    QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QColorDialog, QAbstractItemView, QStyledItemDelegate
)
from PyQt5.QtCore import Qt, QTimer, QRectF
from PyQt5.QtGui import QColor, QBrush, QFont, QPainter, QPixmap, QIcon, QPalette

import numpy as np
from scipy.optimize import curve_fit

# Делегат для отрисовки круглого символа в ячейке таблицы
class MaterialColorDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        if index.column() == 0:  # Применяем только к колонке с именем материала
            material_name = index.data(Qt.DisplayRole)
            
            # Получаем ссылку на DataViewer
            viewer = QApplication.instance().activeWindow()
            if not isinstance(viewer, DataViewer):
                for widget in QApplication.instance().topLevelWidgets():
                    if isinstance(widget, DataViewer):
                        viewer = widget
                        break
                if not isinstance(viewer, DataViewer):
                    super().paint(painter, option, index)
                    return

            material_data = viewer.materials_data.get(material_name)
            if material_data and 'color' in material_data:
                color_hex = material_data['color']
                material_color = QColor(color_hex)

                # Устанавливаем белый фон и черный текст для стандартной отрисовки
                option.palette.setBrush(QPalette.Background, QBrush(Qt.white))
                option.palette.setColor(QPalette.Text, Qt.black)
                
                # Вызываем базовую отрисовку для текста и фона
                super().paint(painter, option, index)

                painter.save()
                painter.setRenderHint(QPainter.Antialiasing)

                # Вычисляем позицию для круга (справа от текста, по центру по высоте)
                text_rect = option.rect
                font_metrics = painter.fontMetrics()
                
                # Измеряем ширину отображаемого текста
                displayed_text = font_metrics.elidedText(material_name, Qt.ElideRight, text_rect.width())
                text_width = font_metrics.width(displayed_text)

                circle_size = 12 # Размер круга
                padding = 5      # Отступ от текста или от правого края
                
                # Рассчитываем положение круга
                circle_x = text_rect.left() + text_width + padding 
                
                if circle_x + circle_size > text_rect.right() - padding:
                    circle_x = text_rect.right() - circle_size - padding
                
                circle_y = text_rect.center().y() - circle_size / 2

                # Отрисовываем круг
                painter.setBrush(QBrush(material_color))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(int(circle_x), int(circle_y), circle_size, circle_size)

                painter.restore()
            else:
                # Если данных о цвете нет, просто вызываем базовую отрисовку
                super().paint(painter, option, index)
        else:
            # Для других колонок - стандартная отрисовка
            super().paint(painter, option, index)

class DataViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Термическое напыление")
        self.setGeometry(100, 100, 1100, 670)

        # ----------------------------------------------------------------------
        # ИСПРАВЛЕННЫЙ КОД ДЛЯ ОПРЕДЕЛЕНИЯ ПУТИ ФАЙЛА ДАННЫХ
        # Это позволяет программе читать и записывать data.txt рядом с exe.
        # ----------------------------------------------------------------------
        if getattr(sys, 'frozen', False):
            # Если приложение запущено из exe (PyInstaller)
            # base_dir - это директория, где лежит exe
            base_dir = os.path.dirname(sys.executable)
        else:
            # Если запущено как обычный скрипт Python
            # base_dir - это директория, где лежит скрипт
            base_dir = os.path.dirname(os.path.abspath(__file__))
            
        self.data_file = os.path.join(base_dir, "data.txt")
        # ----------------------------------------------------------------------

        self.materials_data = self.load_data()
        self.k_values = {}
        self.max_x_for_fit = 0

        self.init_ui()
        self.update_material_table()
        self.update_plot()
        
        self.thickness_input_timer = QTimer(self)
        self.thickness_input_timer.setSingleShot(True)
        self.thickness_input_timer.timeout.connect(self.update_calculated_mass_display)

    def load_data(self):
        """Загружает данные из файла data.txt."""
        data = {}
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.strip().split()
                    if parts:
                        material_name = parts[0]
                        color_hex = parts[1]
                        
                        # Определяем, где начинаются числовые данные
                        start_index_data = 2
                        
                        # Проверяем, есть ли хим. символ (часть 3)
                        chemical_symbol = ""
                        if len(parts) > 2 and not parts[2].replace('.', '', 1).isdigit():
                            chemical_symbol = parts[2]
                            start_index_data = 3

                        values = [float(p) for p in parts[start_index_data:]]
                        data[material_name] = {
                            'color': color_hex,
                            'chemical_symbol': chemical_symbol,
                            'data_points': list(zip(values[::2], values[1::2]))
                        }
        except FileNotFoundError:
            # Создаем пустой файл данных, если он не найден, и выводим предупреждение
            self.save_data() 
            QMessageBox.warning(self, "Ошибка", "Файл data.txt не найден. Создан новый пустой файл.")
        except (IndexError, ValueError) as e:
            QMessageBox.warning(self, "Ошибка", f"Некорректный формат данных в data.txt: {e}. Проверьте содержимое файла.")
        return data

    def save_data(self):
        """Сохраняет данные в файл data.txt."""
        with open(self.data_file, 'w', encoding='utf-8') as f:
            for material, details in self.materials_data.items():
                line_parts = [material, details['color']]
                if details.get('chemical_symbol'):
                    line_parts.append(details['chemical_symbol'])
                for x, y in details['data_points']:
                    line_parts.append(str(x))
                    line_parts.append(str(y))
                f.write(" ".join(line_parts) + "\n")

    def init_ui(self):
        """Инициализирует пользовательский интерфейс."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Левая панель для таблицы материалов и управления
        left_panel = QVBoxLayout()
        
        # Таблица материалов
        self.material_table = QTableWidget()
        self.material_table.setColumnCount(2) # Только имя и k
        self.material_table.setHorizontalHeaderLabels(["Материал", "k (нм/мг)"])
        self.material_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.material_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.material_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.material_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.material_table.itemSelectionChanged.connect(self.update_calculated_mass_display)
        
        # Устанавливаем делегат для отрисовки цвета в первой колонке
        self.material_table.setItemDelegateForColumn(0, MaterialColorDelegate())

        left_panel.addWidget(QLabel("Материалы:"))
        left_panel.addWidget(self.material_table, 5)

        # Поле для ввода требуемой толщины
        thickness_input_layout = QVBoxLayout()
        thickness_input_layout.addWidget(QLabel("Требуемая толщина (нм):"))
        self.thickness_input_edit = QLineEdit()
        self.thickness_input_edit.setPlaceholderText("Введите толщину для расчета массы")
        # Чтобы не терялось выделение при клике на QLineEdit
        self.thickness_input_edit.mousePressEvent = lambda event: self.handle_thickness_input_click(event)
        self.thickness_input_edit.textChanged.connect(self.start_thickness_input_timer)
        thickness_input_layout.addWidget(self.thickness_input_edit)
        left_panel.addLayout(thickness_input_layout)

        # Информация о выбранном материале и требуемой массе
        self.calculated_mass_label = QLabel("Выберите материал и введите толщину.")
        # Увеличиваем шрифт для лучшей читаемости
        font = QFont()
        font.setPointSize(10) 
        self.calculated_mass_label.setFont(font)
        left_panel.addWidget(self.calculated_mass_label)

        # Кнопки управления материалами
        left_panel.addStretch(1) # Прижимает кнопки к нижней части

        add_button = QPushButton("Добавить материал")
        add_button.clicked.connect(self.add_material)
        edit_button = QPushButton("Редактировать материал")
        edit_button.clicked.connect(self.edit_material)
        delete_button = QPushButton("Удалить материал")
        delete_button.clicked.connect(self.delete_material)

        left_panel.addWidget(add_button)
        left_panel.addWidget(edit_button)
        left_panel.addWidget(delete_button)
        
        main_layout.addLayout(left_panel, 1)

        # Правая панель для графика
        right_panel = QVBoxLayout()
        self.figure, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.figure)
        right_panel.addWidget(self.canvas)
        main_layout.addLayout(right_panel, 3)

        self.ax.set_xlabel("Масса (мг)")
        self.ax.set_ylabel("Толщина (нм)")
        self.ax.set_title("Данные по напылению")
        self.ax.grid(True)
        self.ax.set_ylim(bottom=0)
        self.ax.set_xlim(left=0)

    def handle_thickness_input_click(self, event):
        """Обрабатывает клик по полю ввода толщины, чтобы сохранить выделение таблицы."""
        # Отключаем временную лямбда-функцию и восстанавливаем стандартное поведение
        self.thickness_input_edit.mousePressEvent = super(QLineEdit, self.thickness_input_edit).mousePressEvent
        self.thickness_input_edit.mousePressEvent(event)
        # Если был выбран элемент, убедимся, что выделение сохраняется
        if self.material_table.selectedItems():
            self.material_table.setFocus() # Возвращаем фокус на таблицу


    def start_thickness_input_timer(self):
        """Запускает таймер для отложенного обновления."""
        self.thickness_input_timer.start(300)

    def update_material_table(self):
        """Обновляет таблицу материалов."""
        self.material_table.setRowCount(0)

        for material_name in sorted(self.materials_data.keys()):
            details = self.materials_data[material_name]
            k_value = self.k_values.get(material_name, float('nan'))

            row_position = self.material_table.rowCount()
            self.material_table.insertRow(row_position)

            # Колонка "Материал"
            item_name = QTableWidgetItem(material_name)
            self.material_table.setItem(row_position, 0, item_name)

            # Колонка "k (нм/мг)"
            k_text = f"{k_value:.3f}" if not np.isnan(k_value) else "-"
            item_k = QTableWidgetItem(k_text)
            self.material_table.setItem(row_position, 1, item_k)
        
        self.update_calculated_mass_display()

    def update_calculated_mass_display(self):
        """Обновляет информацию о требуемой массе для введенной толщины."""
        selected_rows = self.material_table.selectionModel().selectedRows()
        target_thickness = None
        
        try:
            thickness_text = self.thickness_input_edit.text()
            if thickness_text:
                # Заменяем запятую на точку для корректного float
                thickness_text = thickness_text.replace(',', '.')
                target_thickness = float(thickness_text)
        except ValueError:
            target_thickness = None

        if not selected_rows:
            self.calculated_mass_label.setText("Выберите материал и введите толщину.")
            return

        selected_row_index = selected_rows[0].row()
        selected_material_name = self.material_table.item(selected_row_index, 0).text()
        k_value = self.k_values.get(selected_material_name, float('nan'))
        
        material_details = self.materials_data.get(selected_material_name, {})
        chemical_symbol = material_details.get('chemical_symbol', '')
        symbol_display = f" ({chemical_symbol})" if chemical_symbol else ""

        if target_thickness is not None and target_thickness < 0:
            self.calculated_mass_label.setText(
                f"Выбран материал: <b>{selected_material_name}{symbol_display}</b><br>"
                f"Толщина не может быть отрицательной."
            )
            return

        if target_thickness is not None and not np.isnan(k_value) and k_value != 0:
            required_mass = target_thickness / k_value
            self.calculated_mass_label.setText(
                f"Выбран материал: <b>{selected_material_name}{symbol_display}</b><br>"
                f"Требуемая масса для {target_thickness:.2f} нм: <b>{required_mass:.2f} мг</b>"
            )
        elif target_thickness is not None and k_value == 0:
            self.calculated_mass_label.setText(
                f"Выбран материал: <b>{selected_material_name}{symbol_display}</b><br>"
                f"Для этого материала k=0. Если требуемая толщина > 0, расчет невозможен."
            )
        else:
            self.calculated_mass_label.setText(
                f"Выбран материал: <b>{selected_material_name}{symbol_display}</b><br>"
                f"Введите корректную толщину."
            )

    def update_plot(self):
        """Обновляет график, отображая все материалы и их аппроксимации."""
        self.ax.clear()
        self.ax.set_xlabel("Масса (мг)")
        self.ax.set_ylabel("Толщина (нм)")
        self.ax.set_title("Данные по напылению")
        self.ax.grid(True)
        self.ax.set_ylim(bottom=0)
        self.ax.set_xlim(left=0)

        all_x_values = [0]
        all_y_values = [0]
        
        self.k_values = {}

        for material_name, details in self.materials_data.items():
            data_points = details['data_points']
            color_hex = details['color']

            if data_points:
                x_values = [p[0] for p in data_points]
                y_values = [p[1] for p in data_points]

                plot_x = [0] + x_values
                plot_y = [0] + y_values

                self.ax.plot(plot_x, plot_y, 'o-', markersize=4, label=f'{material_name}', color=color_hex)

                fit_x = np.array([0] + x_values)
                fit_y = np.array([0] + y_values)

                def linear_fit(x, k):
                    return k * x

                try:
                    # Логика для более надежного начального предположения k
                    non_zero_x_for_k = fit_x[fit_x != 0]
                    non_zero_y_for_k = fit_y[fit_x != 0]

                    initial_k_guess = 1.0
                    if len(non_zero_x_for_k) > 0:
                        # Избегаем деления на ноль, если все x=0, но это предотвращено добавлением 0.
                        # Вычисляем среднее отношение y/x для ненулевых точек
                        if np.all(non_zero_x_for_k > 0):
                             initial_k_guess = np.mean(non_zero_y_for_k / non_zero_x_for_k)
                        else:
                             # Если есть отрицательные x (что не должно быть), используем abs
                             initial_k_guess = np.mean(non_zero_y_for_k / np.abs(non_zero_x_for_k))
                        
                        if np.isnan(initial_k_guess) or np.isinf(initial_k_guess):
                            initial_k_guess = 1.0

                    if np.all(fit_y == 0):
                        k = 0.0
                    elif len(fit_x) < 2 or np.all(fit_x == 0):
                         # Недостаточно данных для аппроксимации, используем среднее k
                         k = initial_k_guess
                    else:
                        # Проводим curve_fit
                        popt, pcov = curve_fit(linear_fit, fit_x, fit_y, p0=[initial_k_guess])
                        k = popt[0]
                    
                    self.k_values[material_name] = k
                    
                    # Обновляем максимальное значение X для построения линии аппроксимации
                    current_max_x_data = max(plot_x) if plot_x else 0
                    self.max_x_for_fit = max(self.max_x_for_fit, current_max_x_data * 1.1)
                    if self.max_x_for_fit == 0: 
                        self.max_x_for_fit = 10 

                    x_fit = np.linspace(0, self.max_x_for_fit, 200)
                    y_fit = linear_fit(x_fit, k)

                    color_obj = QColor(color_hex)
                    darker_color_obj = color_obj.darker(120)
                    darker_color_hex = darker_color_obj.name()

                    # Отрисовка линии аппроксимации
                    self.ax.plot(x_fit, y_fit, linestyle=':', linewidth=1.0, color=darker_color_hex)
                    
                    all_x_values.extend(x_values)
                    all_y_values.extend(y_values)

                except RuntimeError:
                    # Ошибка при аппроксимации (например, плохие данные)
                    self.k_values[material_name] = float('nan')
                except Exception:
                    # Другие ошибки, связанные с расчетом k
                    self.k_values[material_name] = float('nan')


        if self.materials_data:
            self.ax.legend()
        
        # Автомасштабирование осей
        if all_x_values and all_y_values and (max(all_x_values) > 0 or max(all_y_values) > 0):
            x_max = max(max(all_x_values) * 1.1, self.max_x_for_fit)
            y_max = max(all_y_values) * 1.1
            self.ax.set_xlim(left=0, right=x_max if x_max > 0 else 1)
            self.ax.set_ylim(bottom=0, top=y_max if y_max > 0 else 1)
        else:
            self.ax.set_xlim(left=0, right=10)
            self.ax.set_ylim(bottom=0, top=10)

        self.figure.tight_layout()
        self.canvas.draw()
        self.ax.autoscale_view()

        self.update_material_table()


    def add_material(self):
        """Добавляет новый материал."""
        dialog = AddEditMaterialDialog(self)
        if dialog.exec_():
            name = dialog.material_name_edit.text().strip()
            chemical_symbol = dialog.chemical_symbol_edit.text().strip()
            data_points = dialog.get_table_data()
            color_hex = dialog.selected_color.name()

            if not name:
                QMessageBox.warning(self, "Ошибка", "Имя материала не может быть пустым.")
                return
            if name in self.materials_data:
                QMessageBox.warning(self, "Ошибка", f"Материал '{name}' уже существует.")
                return
            if not data_points:
                QMessageBox.warning(self, "Ошибка", "Данные материала не могут быть пустыми (кроме точки 0,0).")
                return

            self.materials_data[name] = {
                'color': color_hex,
                'chemical_symbol': chemical_symbol,
                'data_points': data_points
            }
            self.save_data()
            self.update_plot()
            QMessageBox.information(self, "Успех", f"Материал '{name}' успешно добавлен.")

    def edit_material(self):
        """Редактирует данные выбранного материала."""
        selected_rows = self.material_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Ошибка", "Пожалуйста, выберите материал для редактирования.")
            return

        row_index = selected_rows[0].row()
        old_name = self.material_table.item(row_index, 0).text()

        current_data = self.materials_data.get(old_name, {
            'color': '#0000FF',
            'chemical_symbol': '',
            'data_points': []
        })
        
        dialog = AddEditMaterialDialog(self, old_name, current_data['data_points'], 
                                       QColor(current_data['color']), current_data.get('chemical_symbol', ''))
        if dialog.exec_():
            new_name = dialog.material_name_edit.text().strip()
            new_chemical_symbol = dialog.chemical_symbol_edit.text().strip()
            new_data_points = dialog.get_table_data()
            new_color_hex = dialog.selected_color.name()

            if not new_name:
                QMessageBox.warning(self.material_table, "Ошибка", "Имя материала не может быть пустым.")
                return

            if new_name != old_name and new_name in self.materials_data:
                QMessageBox.warning(self.material_table, "Ошибка", f"Материал с именем '{new_name}' уже существует.")
                return
            if not new_data_points:
                QMessageBox.warning(self.material_table, "Ошибка", "Данные материала не могут быть пустыми (кроме точки 0,0).")
                return

            if new_name != old_name:
                del self.materials_data[old_name]
            self.materials_data[new_name] = {
                'color': new_color_hex,
                'chemical_symbol': new_chemical_symbol,
                'data_points': new_data_points
            }
            self.save_data()
            self.update_plot()

    def delete_material(self):
        """Удаляет выбранный материал."""
        selected_rows = self.material_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Ошибка", "Пожалуйста, выберите материал для удаления.")
            return

        reply = QMessageBox.question(self, "Удаление материала",
                                     "Вы уверены, что хотите удалить выбранные материалы?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            row_index = selected_rows[0].row()
            material_name = self.material_table.item(row_index, 0).text()

            if material_name in self.materials_data:
                del self.materials_data[material_name]
            self.save_data()
            self.update_plot()
            QMessageBox.information(self, "Успех", f"Материал '{material_name}' удален.")


class AddEditMaterialDialog(QDialog):
    def __init__(self, parent=None, material_name="", material_data=None, material_color=QColor("#0000FF"), chemical_symbol=""):
        super().__init__(parent)
        self.setWindowTitle("Добавить/Редактировать материал")
        self.setGeometry(200, 200, 300, 450)

        self.selected_color = material_color

        layout = QVBoxLayout()

        layout.addWidget(QLabel("Имя материала:"))
        self.material_name_edit = QLineEdit(material_name)
        layout.addWidget(self.material_name_edit)

        # Поле для химического символа
        layout.addWidget(QLabel("Химическое обозначение:"))
        self.chemical_symbol_edit = QLineEdit(chemical_symbol)
        self.chemical_symbol_edit.setPlaceholderText("Например, Au, Ag, Cu")
        layout.addWidget(self.chemical_symbol_edit)

        # Выбор цвета
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Цвет графика:"))
        self.color_display = QPushButton("")
        self.color_display.setFixedSize(24, 24)
        self.color_display.setStyleSheet(f"background-color: {self.selected_color.name()}; border: 1px solid black;")
        self.color_display.clicked.connect(self.choose_color)
        color_layout.addWidget(self.color_display)
        color_layout.addStretch()
        layout.addLayout(color_layout)

        self.data_table = QTableWidget(0, 2)
        self.data_table.setHorizontalHeaderLabels(["Масса (мг)", "Толщина (нм)"])
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.data_table)

        self.data_table.itemChanged.connect(self.check_for_new_row)

        self.load_table_data(material_data)

        button_layout = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept_dialog)
        cancel_button = QPushButton("Отмена")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

        self.setLayout(layout)

    def choose_color(self):
        """Открывает диалог выбора цвета."""
        color = QColorDialog.getColor(self.selected_color, self, "Выбрать цвет графика")
        if color.isValid():
            self.selected_color = color
            self.color_display.setStyleSheet(f"background-color: {self.selected_color.name()}; border: 1px solid black;")

    def load_table_data(self, data):
        """Загружает данные в таблицу."""
        if data:
            self.data_table.setRowCount(len(data))
            for row_idx, (mass, thickness) in enumerate(data):
                self.data_table.setItem(row_idx, 0, QTableWidgetItem(str(mass)))
                self.data_table.setItem(row_idx, 1, QTableWidgetItem(str(thickness)))
        self.add_empty_row_if_needed()

    def check_for_new_row(self, item):
        """Проверяет, нужно ли добавить новую пустую строку."""
        # Временно отключаем сигнал, чтобы изменения, вызванные удалением/добавлением строк, не вызывали рекурсию
        self.data_table.itemChanged.disconnect(self.check_for_new_row)

        row = item.row()
        # Преобразование введенного текста, чтобы избежать ошибок при конвертации в float
        text = item.text().strip().replace(',', '.')
        item.setText(text) # Обновляем текст в ячейке
        
        # Проверяем, что введена только точка или число (для лучшего UX)
        if text and not (text == '.' or text.replace('.', '', 1).isdigit()):
            QMessageBox.warning(self, "Ошибка ввода", "Пожалуйста, введите только числа (можно с десятичной точкой или запятой).")
            item.setText("") # Очищаем некорректный ввод
        
        mass_item = self.data_table.item(row, 0)
        thickness_item = self.data_table.item(row, 1)

        mass_filled = (mass_item is not None and mass_item.text().strip() != "")
        thickness_filled = (thickness_item is not None and thickness_item.text().strip() != "")

        # Если текущая измененная строка - последняя и она заполнена, добавляем новую
        if row == self.data_table.rowCount() - 1 and mass_filled and thickness_filled:
            self.add_empty_row()
        
        self.remove_empty_rows_if_possible()
        
        self.data_table.itemChanged.connect(self.check_for_new_row)


    def add_empty_row_if_needed(self):
        """Добавляет пустую строку, если таблица пуста или последняя строка не пуста."""
        if self.data_table.rowCount() == 0:
            self.add_empty_row()
            return

        last_row_idx = self.data_table.rowCount() - 1
        mass_item = self.data_table.item(last_row_idx, 0)
        thickness_item = self.data_table.item(last_row_idx, 1)

        mass_empty = (mass_item is None or mass_item.text().strip() == "")
        thickness_empty = (thickness_item is None or thickness_item.text().strip() == "")

        if not (mass_empty and thickness_empty):
            self.add_empty_row()


    def add_empty_row(self):
        """Добавляет новую пустую строку в конец таблицы."""
        row_count = self.data_table.rowCount()
        self.data_table.insertRow(row_count)
        # Устанавливаем пустые QTableWidgetItem, чтобы check_for_new_row работал корректно
        self.data_table.setItem(row_count, 0, QTableWidgetItem("")) 
        self.data_table.setItem(row_count, 1, QTableWidgetItem(""))


    def remove_empty_rows_if_possible(self):
        """Удаляет лишние пустые строки, оставляя одну пустую строку в конце."""
        row_count = self.data_table.rowCount()
        rows_to_delete = []

        # Начинаем с предпоследней строки, чтобы не удалять последнюю пустую строку
        for i in range(row_count - 1): 
            mass_item = self.data_table.item(i, 0)
            thickness_item = self.data_table.item(i, 1)

            is_mass_empty = (mass_item is None or mass_item.text().strip() == "")
            is_thickness_empty = (thickness_item is None or thickness_item.text().strip() == "")

            if is_mass_empty and is_thickness_empty:
                rows_to_delete.append(i)

        for row_idx in sorted(rows_to_delete, reverse=True):
            self.data_table.removeRow(row_idx)
        
        # Убедимся, что всегда есть хотя бы одна пустая строка в конце
        self.add_empty_row_if_needed()


    def get_table_data(self):
        """Возвращает данные из таблицы в виде списка пар (масса, толщина), исключая пустые строки."""
        data_points = []
        for row in range(self.data_table.rowCount()):
            mass_item = self.data_table.item(row, 0)
            thickness_item = self.data_table.item(row, 1)

            mass_str = mass_item.text().strip() if mass_item else ""
            thickness_str = thickness_item.text().strip() if thickness_item else ""

            if not mass_str and not thickness_str:
                continue

            try:
                # Введенные данные уже были проверены и очищены от запятых в check_for_new_row
                mass = float(mass_str)
                thickness = float(thickness_str)
                
                if mass < 0 or thickness < 0:
                     QMessageBox.warning(self, "Ошибка ввода",
                                    f"В строке {row+1} введены отрицательные значения. Пожалуйста, введите положительные числа.")
                     return None
                     
                data_points.append((mass, thickness))
            except ValueError:
                QMessageBox.warning(self, "Ошибка ввода",
                                    f"Некорректные числовые данные в строке {row+1}. Пожалуйста, введите числа.")
                return None

        # Убедимся, что нет дубликатов по массе (x)
        mass_values = [p[0] for p in data_points]
        if len(mass_values) != len(set(mass_values)):
            QMessageBox.warning(self, "Ошибка данных", "Обнаружены дублирующиеся значения массы (мг). Каждая точка должна иметь уникальное значение массы.")
            return None
            
        return data_points

    def accept_dialog(self):
        """Обработчик нажатия кнопки OK."""
        # Отключаем сигнал перед удалением строк
        self.data_table.itemChanged.disconnect(self.check_for_new_row)
        
        self.remove_empty_rows_if_possible()

        data = self.get_table_data()
        
        # Включаем сигнал обратно
        self.data_table.itemChanged.connect(self.check_for_new_row)

        if data is not None:
            self.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Улучшаем определение пути для иконки
    if getattr(sys, 'frozen', False):
        # Если exe, иконка была добавлена в ресурсы через --add-data "icon.ico;."
        icon_path = os.path.join(sys._MEIPASS, "icon.ico")
    else:
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")


    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        # Для удобства разработки/отладки
        print(f"Внимание: Файл иконки '{icon_path}' не найден.")

    viewer = DataViewer()
    viewer.show()
    sys.exit(app.exec_())