import sys
import json
import os
import random
import time
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QTextEdit,
                             QTabWidget, QFormLayout, QGroupBox, QTableWidget,
                             QTableWidgetItem, QHeaderView, QMessageBox,
                             QFileDialog, QProgressBar, QSpacerItem, QSizePolicy,
                             QInputDialog)
from PyQt5.QtGui import QFont, QDoubleValidator
from PyQt5.QtCore import QDateTime, Qt, QTimer, QThread, pyqtSignal
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class Worker(QThread):
    progress_updated = pyqtSignal(int)
    temp_updated = pyqtSignal(float)
    size_updated = pyqtSignal(float)

    def run(self):
        progress_val = 0
        while progress_val < 100:
            progress_val += 1
            self.progress_updated.emit(progress_val)
            temp = 50 + random.uniform(-2, 2)
            self.temp_updated.emit(temp)
            size = 10 + progress_val * 0.5 + random.uniform(-1, 1)
            self.size_updated.emit(size)
            time.sleep(0.5)
        self.progress_updated.emit(100)

class SilicaNanoParticleApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Программа для синтеза наночастиц SiO2')
        self.setGeometry(100, 100, 1200, 900)

        self.experiments_data = []
        self.setup_ui()
        self.monitored_data = {'time': [], 'temp': [], 'size': []}
        self.data_to_plot = {'temperatures': [], 'sizes': []}

    def setup_ui(self):
        main_layout = QVBoxLayout()
        self.tabs = QTabWidget()

        self.tab_calculator = QWidget()
        self.tab_journal = QWidget()
        self.tab_monitoring = QWidget()
        self.tab_analysis = QWidget()

        self.tabs.addTab(self.tab_calculator, "Калькулятор реагентов")
        self.tabs.addTab(self.tab_journal, "Журнал экспериментов")
        self.tabs.addTab(self.tab_monitoring, "Мониторинг параметров")
        self.tabs.addTab(self.tab_analysis, "Анализ данных")

        self.setup_calculator_tab()
        self.setup_journal_tab()
        self.setup_monitoring_tab()
        self.setup_analysis_tab()

        file_actions_layout = QHBoxLayout()
        save_button = QPushButton("Сохранить журнал")
        load_button = QPushButton("Загрузить журнал")
        save_button.clicked.connect(self.save_journal)
        load_button.clicked.connect(self.load_journal)
        file_actions_layout.addWidget(save_button)
        file_actions_layout.addWidget(load_button)

        main_layout.addLayout(file_actions_layout)
        main_layout.addWidget(self.tabs)
        self.setLayout(main_layout)

    # --- Калькулятор реагентов (расширенная версия) ---
    def setup_calculator_tab(self):
        layout = QVBoxLayout()
        form_layout = QFormLayout()

        self.volume_output = QLineEdit()
        self.concentration_silica = QLineEdit()
        self.concentration_ammonia = QLineEdit()
        self.target_molar_ratio_ammonia = QLineEdit()

        self.volume_output.setValidator(QDoubleValidator())
        self.concentration_silica.setValidator(QDoubleValidator())
        self.concentration_ammonia.setValidator(QDoubleValidator())
        self.target_molar_ratio_ammonia.setValidator(QDoubleValidator())

        form_layout.addRow("Желаемый объем продукта (мл):", self.volume_output)
        form_layout.addRow("Концентрация SiO2 (моль/л):", self.concentration_silica)
        form_layout.addRow("Концентрация NH3 (моль/л) в конечном растворе:", self.concentration_ammonia)
        form_layout.addRow("Желаемое молярное соотношение H2O/TEOS:", self.target_molar_ratio_ammonia)

        calculate_button = QPushButton("Рассчитать")
        calculate_button.clicked.connect(self.calculate_advanced_reagents)

        results_group = QGroupBox("Результаты расчетов")
        results_layout = QFormLayout()
        self.result_teos = QLabel("")
        self.result_ethanol = QLabel("")
        self.result_ammonia = QLabel("")
        self.result_water = QLabel("")
        
        results_layout.addRow("TEOS, объем (мл):", self.result_teos)
        results_layout.addRow("Этанол, объем (мл):", self.result_ethanol)
        results_layout.addRow("Аммиак (25% раствор), объем (мл):", self.result_ammonia)
        results_layout.addRow("Вода, объем (мл):", self.result_water)
        
        results_group.setLayout(results_layout)

        layout.addLayout(form_layout)
        layout.addWidget(calculate_button)
        layout.addWidget(results_group)
        layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        self.tab_calculator.setLayout(layout)

    def calculate_advanced_reagents(self):
        try:
            V_total_ml = float(self.volume_output.text())
            C_silica_mol_l = float(self.concentration_silica.text())
            C_ammonia_mol_l = float(self.concentration_ammonia.text())
            ratio_h2o_teos = float(self.target_molar_ratio_ammonia.text())

            MW_TEOS = 208.33; rho_TEOS = 0.934
            MW_H2O = 18.02; rho_H2O = 1.0
            MW_NH3_sol = 17.03; rho_NH3_sol = 0.91 # 25% раствор
            
            # Объем в литры
            V_total_l = V_total_ml / 1000

            # Расчет молей TEOS
            n_teos = C_silica_mol_l * V_total_l
            V_teos = (n_teos * MW_TEOS) / rho_TEOS

            # Расчет молей H2O
            n_h2o = n_teos * ratio_h2o_teos
            V_h2o = (n_h2o * MW_H2O) / rho_H2O

            # Расчет молей NH3 и объема 25% раствора
            C_ammonia_stock = (0.25 * rho_NH3_sol * 1000) / MW_NH3_sol
            V_ammonia_stock = (C_ammonia_mol_l * V_total_l) / C_ammonia_stock

            # Объем этанола как остаток
            V_ethanol = V_total_ml - V_teos - V_h2o - V_ammonia_stock
            if V_ethanol < 0:
                QMessageBox.warning(self.tabs, "Ошибка", "Расчет привел к отрицательному объему этанола. Проверьте входные параметры.")
                return

            self.result_teos.setText(f"{V_teos:.2f} мл")
            self.result_ethanol.setText(f"{V_ethanol:.2f} мл")
            self.result_ammonia.setText(f"{V_ammonia_stock:.2f} мл")
            self.result_water.setText(f"{V_h2o:.2f} мл")

        except ValueError:
            QMessageBox.warning(self.tabs, "Ошибка", "Пожалуйста, введите корректные числовые значения.")

    # --- Журнал экспериментов (расширенная версия) ---
    def setup_journal_tab(self):
        layout = QVBoxLayout()
        
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию или параметрам...")
        search_button = QPushButton("Найти")
        search_button.clicked.connect(self.search_entries)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        layout.addLayout(search_layout)

        form_layout = QFormLayout()
        self.entry_date = QLineEdit(QDateTime.currentDateTime().toString("dd.MM.yyyy hh:mm"))
        self.entry_title = QLineEdit()
        self.entry_temp = QLineEdit()
        self.entry_temp.setValidator(QDoubleValidator())
        self.entry_time = QLineEdit()
        self.entry_time.setValidator(QDoubleValidator())
        self.entry_size = QLineEdit()
        self.entry_size.setValidator(QDoubleValidator())
        self.entry_description = QTextEdit()

        form_layout.addRow("Дата:", self.entry_date)
        form_layout.addRow("Название:", self.entry_title)
        form_layout.addRow("Температура (°C):", self.entry_temp)
        form_layout.addRow("Время реакции (ч):", self.entry_time)
        form_layout.addRow("Размер частиц (нм):", self.entry_size)
        form_layout.addRow("Описание и наблюдения:", self.entry_description)

        save_button = QPushButton("Сохранить запись")
        save_button.clicked.connect(self.save_entry)
        
        layout.addLayout(form_layout)
        layout.addWidget(save_button)

        self.table_journal = QTableWidget()
        self.table_journal.setColumnCount(6)
        self.table_journal.setHorizontalHeaderLabels(["Дата", "Название", "T (°C)", "Время (ч)", "Размер (нм)", "Описание"])
        self.table_journal.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_journal.cellDoubleClicked.connect(self.view_entry)
        
        layout.addWidget(self.table_journal)
        self.tab_journal.setLayout(layout)

    def search_entries(self):
        query = self.search_input.text().lower()
        filtered_data = [entry for entry in self.experiments_data if query in entry['title'].lower() or query in entry['description'].lower()]
        self.update_journal_table(filtered_data)
    
    def save_entry(self):
        date = self.entry_date.text()
        title = self.entry_title.text()
        temp = self.entry_temp.text()
        time_hours = self.entry_time.text()
        size = self.entry_size.text()
        description = self.entry_description.toPlainText()

        if not title:
            QMessageBox.warning(self.tabs, "Ошибка", "Пожалуйста, введите название эксперимента.")
            return

        entry = {
            "date": date,
            "title": title,
            "temperature": temp,
            "time": time_hours,
            "size": size,
            "description": description
        }
        self.experiments_data.append(entry)
        self.update_journal_table()
        self.clear_journal_fields()
        QMessageBox.information(self.tabs, "Сохранено", "Запись успешно сохранена.")

    def update_journal_table(self, data=None):
        if data is None:
            data = self.experiments_data
        
        self.table_journal.setRowCount(len(data))
        for i, entry in enumerate(data):
            self.table_journal.setItem(i, 0, QTableWidgetItem(entry["date"]))
            self.table_journal.setItem(i, 1, QTableWidgetItem(entry["title"]))
            self.table_journal.setItem(i, 2, QTableWidgetItem(entry.get("temperature", "")))
            self.table_journal.setItem(i, 3, QTableWidgetItem(entry.get("time", "")))
            self.table_journal.setItem(i, 4, QTableWidgetItem(entry.get("size", "")))
            self.table_journal.setItem(i, 5, QTableWidgetItem(entry.get("description", "")))

    def clear_journal_fields(self):
        self.entry_date.setText(QDateTime.currentDateTime().toString("dd.MM.yyyy hh:mm"))
        self.entry_title.clear()
        self.entry_temp.clear()
        self.entry_time.clear()
        self.entry_size.clear()
        self.entry_description.clear()

    def view_entry(self, row, column):
        entry = self.experiments_data[row]
        details = f"""
        **Дата:** {entry['date']}
        **Название:** {entry['title']}

        **Температура:** {entry.get('temperature', '--')} °C
        **Время реакции:** {entry.get('time', '--')} ч
        **Размер частиц:** {entry.get('size', '--')} нм

        **Описание:**
        {entry['description']}
        """
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Детали эксперимента")
        msg_box.setTextFormat(Qt.RichText)
        msg_box.setText(details)
        msg_box.exec_()
        
    def save_journal(self):
        file_name, _ = QFileDialog.getSaveFileName(self, "Сохранить журнал", "", "JSON Files (*.json);;All Files (*)")
        if file_name:
            with open(file_name, 'w', encoding='utf-8') as f:
                json.dump(self.experiments_data, f, ensure_ascii=False, indent=4)
            QMessageBox.information(self, "Сохранено", "Журнал успешно сохранен.")

    def load_journal(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Загрузить журнал", "", "JSON Files (*.json);;All Files (*)")
        if file_name and os.path.exists(file_name):
            try:
                with open(file_name, 'r', encoding='utf-8') as f:
                    self.experiments_data = json.load(f)
                self.update_journal_table()
                QMessageBox.information(self, "Загружено", "Журнал успешно загружен.")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить файл: {e}")

    # --- Мониторинг параметров (без изменений, так как он уже готов) ---
    def setup_monitoring_tab(self):
        layout = QVBoxLayout()
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("Прогресс: %p%")
        
        self.current_temp_label = QLabel("Текущая температура: -- °C")
        self.current_size_label = QLabel("Предполагаемый размер наночастиц: -- нм")
        
        start_monitoring_btn = QPushButton("Начать симуляцию мониторинга")
        start_monitoring_btn.clicked.connect(self.start_monitoring)
        
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.current_temp_label)
        layout.addWidget(self.current_size_label)
        layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        layout.addWidget(start_monitoring_btn)
        
        self.tab_monitoring.setLayout(layout)
        
    def start_monitoring(self):
        self.worker = Worker()
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.temp_updated.connect(self.update_temp_label)
        self.worker.size_updated.connect(self.update_size_label)
        self.worker.start()
    
    def update_temp_label(self, temp):
        self.current_temp_label.setText(f"Текущая температура: {temp:.2f} °C")
    
    def update_size_label(self, size):
        self.current_size_label.setText(f"Предполагаемый размер наночастиц: {size:.2f} нм")
        # Сохраняем данные для визуализации
        self.monitored_data['time'].append(time.time())
        self.monitored_data['size'].append(size)

    # --- Новая вкладка для анализа данных ---
    def setup_analysis_tab(self):
        layout = QVBoxLayout()
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas)
        
        plot_options_layout = QHBoxLayout()
        self.x_axis_combo = QLineEdit("Время")
        self.y_axis_combo = QLineEdit("Размер частиц")
        plot_button = QPushButton("Построить график")
        
        plot_options_layout.addWidget(QLabel("Ось X:"))
        plot_options_layout.addWidget(self.x_axis_combo)
        plot_options_layout.addWidget(QLabel("Ось Y:"))
        plot_options_layout.addWidget(self.y_axis_combo)
        plot_options_layout.addWidget(plot_button)

        layout.addLayout(plot_options_layout)
        self.tab_analysis.setLayout(layout)
        
        plot_button.clicked.connect(self.plot_analysis_data)
        
    def plot_analysis_data(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        x_data_name = self.x_axis_combo.text().lower()
        y_data_name = self.y_axis_combo.text().lower()
        
        x_data = []
        y_data = []

        if x_data_name == "температура" or y_data_name == "температура":
            for entry in self.experiments_data:
                try:
                    x_val = float(entry.get("temperature", "")) if x_data_name == "температура" else float(entry.get("size", ""))
                    y_val = float(entry.get("size", "")) if y_data_name == "размер частиц" else float(entry.get("temperature", ""))
                    if x_val and y_val:
                        x_data.append(x_val)
                        y_data.append(y_val)
                except (ValueError, TypeError):
                    continue
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите данные для осей X и Y.")
            self.canvas.draw()
            return
            
        if not x_data or not y_data:
            ax.set_title("Нет данных для построения графика")
            self.canvas.draw()
            return

        ax.plot(x_data, y_data, 'o-', label=f"{y_data_name.capitalize()} vs {x_data_name.capitalize()}")
        ax.set_title('График анализа данных')
        ax.set_xlabel(f"{x_data_name.capitalize()}")
        ax.set_ylabel(f"{y_data_name.capitalize()}")
        ax.legend()
        ax.grid(True)
        self.canvas.draw()

# ---
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = SilicaNanoParticleApp()
    window.show()
    sys.exit(app.exec_())