import sys
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QPushButton, QLabel, QFileDialog,
    QMessageBox, QCheckBox, QGroupBox, QSpinBox, QDoubleSpinBox
)
import matplotlib.ticker as ticker
import numpy as np

class DataPlotterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.data = None
        self.all_freqs_ghz = None
        self.all_amps = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Просмотрщик данных')
        self.setGeometry(100, 100, 1200, 800)

        main_layout = QHBoxLayout()

        # Панель управления (слева)
        control_panel_layout = QVBoxLayout()
        control_panel_layout.setSpacing(15)

        # Группа для загрузки данных
        load_group = QGroupBox("Загрузка данных")
        load_layout = QVBoxLayout()
        self.load_button = QPushButton('Открыть файл')
        self.load_button.clicked.connect(self.load_data)
        load_layout.addWidget(self.load_button)
        load_group.setLayout(load_layout)
        control_panel_layout.addWidget(load_group)

        # Группа для выбора данных
        select_group = QGroupBox("Выбор данных")
        select_layout = QVBoxLayout()
        
        select_layout.addWidget(QLabel('Частота (ГГц):'))
        self.f_combo = QComboBox()
        select_layout.addWidget(self.f_combo)

        select_layout.addWidget(QLabel('Столбец X:'))
        self.x_combo = QComboBox()
        select_layout.addWidget(self.x_combo)

        select_layout.addWidget(QLabel('Столбец Y:'))
        self.y_combo = QComboBox()
        select_layout.addWidget(self.y_combo)
        
        select_group.setLayout(select_layout)
        control_panel_layout.addWidget(select_group)

        # Группа для настроек фильтрации
        filter_group = QGroupBox("Настройки фильтрации")
        filter_layout = QVBoxLayout()

        # Отсечение по порогу
        threshold_group = QGroupBox("Отсечение по порогу")
        threshold_layout = QHBoxLayout()
        threshold_layout.addWidget(QLabel('Значение порога (абс):'))
        self.threshold_spinbox = QDoubleSpinBox()
        self.threshold_spinbox.setDecimals(10)
        self.threshold_spinbox.setMinimum(0)
        self.threshold_spinbox.setMaximum(1e9)
        self.threshold_spinbox.setValue(0)
        threshold_group.setLayout(threshold_layout)
        threshold_layout.addWidget(self.threshold_spinbox)
        filter_layout.addWidget(threshold_group)
        
        # Отсечение данных по процентам
        trim_group = QGroupBox("Отсечение данных (%)")
        trim_layout = QVBoxLayout()
        trim_layout.addWidget(QLabel('Процент от начала:'))
        self.trim_start_spinbox = QSpinBox()
        self.trim_start_spinbox.setMinimum(0)
        self.trim_start_spinbox.setMaximum(50)
        self.trim_start_spinbox.setValue(0)
        trim_layout.addWidget(self.trim_start_spinbox)
        
        trim_layout.addWidget(QLabel('Процент от конца:'))
        self.trim_end_spinbox = QSpinBox()
        self.trim_end_spinbox.setMinimum(0)
        self.trim_end_spinbox.setMaximum(50)
        self.trim_end_spinbox.setValue(0)
        trim_layout.addWidget(self.trim_end_spinbox)
        
        trim_group.setLayout(trim_layout)
        filter_layout.addWidget(trim_group)

        # Сглаживание (Moving Average)
        smooth_group = QGroupBox("Сглаживание (Moving Average)")
        smooth_layout = QVBoxLayout()
        self.smooth_checkbox = QCheckBox('Включить сглаживание')
        smooth_layout.addWidget(self.smooth_checkbox)
        smooth_layout.addWidget(QLabel('Размер окна:'))
        self.smooth_window_spinbox = QSpinBox()
        self.smooth_window_spinbox.setMinimum(1)
        self.smooth_window_spinbox.setMaximum(50)
        self.smooth_window_spinbox.setValue(5)
        smooth_layout.addWidget(self.smooth_window_spinbox)
        smooth_group.setLayout(smooth_layout)
        filter_layout.addWidget(smooth_group)

        # Медианный фильтр
        median_group = QGroupBox("Медианный фильтр")
        median_layout = QVBoxLayout()
        self.median_filter_checkbox = QCheckBox('Включить фильтр')
        median_layout.addWidget(self.median_filter_checkbox)
        median_layout.addWidget(QLabel('Размер окна:'))
        self.median_window_spinbox = QSpinBox()
        self.median_window_spinbox.setMinimum(1)
        self.median_window_spinbox.setSingleStep(2) 
        self.median_window_spinbox.setMaximum(51)
        self.median_window_spinbox.setValue(5)
        median_layout.addWidget(self.median_window_spinbox)
        median_group.setLayout(median_layout)
        filter_layout.addWidget(median_group)
        
        # Сглаживание частотного графика
        fft_smooth_group = QGroupBox("Сглаживание частотного графика")
        fft_smooth_layout = QVBoxLayout()
        self.fft_smooth_checkbox = QCheckBox('Включить сглаживание')
        fft_smooth_layout.addWidget(self.fft_smooth_checkbox)
        fft_smooth_layout.addWidget(QLabel('Размер окна:'))
        self.fft_smooth_window_spinbox = QSpinBox()
        self.fft_smooth_window_spinbox.setMinimum(1)
        self.fft_smooth_window_spinbox.setMaximum(50)
        self.fft_smooth_window_spinbox.setValue(5)
        fft_smooth_layout.addWidget(self.fft_smooth_window_spinbox)
        fft_smooth_group.setLayout(fft_smooth_layout)
        filter_layout.addWidget(fft_smooth_group)
        
        filter_group.setLayout(filter_layout)
        control_panel_layout.addWidget(filter_group)
        
        # Группа для анализа сигнала
        analysis_group = QGroupBox("Анализ сигнала")
        analysis_layout = QVBoxLayout()
        
        self.amplitude_label = QLabel('Амплитуда колебаний: Н/Д')
        self.fft_amplitude_label = QLabel('Макс. амплитуда по частотам: Н/Д')
        self.save_button = QPushButton("Сохранить график амплитуды")
        self.save_button.setEnabled(False)  # Изначально кнопка неактивна
        self.save_button.clicked.connect(self.save_amplitude_data)

        analysis_layout.addWidget(self.amplitude_label)
        analysis_layout.addWidget(self.fft_amplitude_label)
        analysis_layout.addWidget(self.save_button)
        
        analysis_group.setLayout(analysis_layout)
        control_panel_layout.addWidget(analysis_group)

        # Кнопка для построения графика
        self.plot_button = QPushButton('Построить график')
        self.plot_button.clicked.connect(self.plot_data)
        control_panel_layout.addWidget(self.plot_button)

        control_panel_layout.addStretch(1)

        # Область для графиков (справа)
        plot_area_layout = QVBoxLayout()
        
        # График временной области
        self.figure, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.figure)
        plot_area_layout.addWidget(self.canvas)
        
        # График зависимости амплитуды от частоты
        self.fft_figure, self.fft_ax = plt.subplots()
        self.fft_canvas = FigureCanvas(self.fft_figure)
        plot_area_layout.addWidget(self.fft_canvas)
        
        main_layout.addLayout(control_panel_layout, 1)
        main_layout.addLayout(plot_area_layout, 4)

        self.setLayout(main_layout)

    def load_data(self):
        file_path, _ = QFileDialog.getOpenFileName(self, 'Выберите файл данных', '', 'Text Files (*.txt);;All Files (*)')
        if file_path:
            try:
                self.data = pd.read_csv(file_path, sep='\t')
                
                if 'f ()' in self.data.columns:
                    self.data.rename(columns={'f ()': 'f (Hz)'}, inplace=True)
                
                self.update_column_comboboxes()
                self.update_f_combobox()
                self.save_button.setEnabled(False)
            except Exception as e:
                self.show_error_message(f"Ошибка при загрузке файла: {e}")

    def update_column_comboboxes(self):
        if self.data is not None:
            columns = self.data.columns.tolist()
            self.x_combo.clear()
            self.y_combo.clear()
            self.x_combo.addItems(columns)
            self.y_combo.addItems(columns)

    def update_f_combobox(self):
        if self.data is not None and 'f (Hz)' in self.data.columns:
            frequencies_ghz = sorted(self.data['f (Hz)'].unique() / 1e9)
            self.f_combo.clear()
            self.f_combo.addItems([f'{f:.3f}' for f in frequencies_ghz])

    def plot_data(self):
        if self.data is None:
            self.show_error_message("Сначала загрузите файл.")
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()
        f_value_ghz_str = self.f_combo.currentText()
        
        if not x_col or not y_col or not f_value_ghz_str:
            self.show_error_message("Выберите столбцы для X и Y, а также частоту.")
            return

        try:
            # Массивы для хранения данных для второго графика
            all_freqs_ghz = []
            all_amps = []

            # Итерация по всем частотам для вычисления амплитуды
            unique_frequencies_hz = sorted(self.data['f (Hz)'].unique())
            for current_f_hz in unique_frequencies_hz:
                current_data = self.data[self.data['f (Hz)'] == current_f_hz].copy()

                # ---- ОТСЕЧЕНИЕ ПО ПОРОГУ ----
                threshold = self.threshold_spinbox.value()
                if threshold > 0:
                    current_data = current_data[abs(current_data[y_col]) <= threshold]

                # ---- ОТСЕЧЕНИЕ ДАННЫХ ПО ПРОЦЕНТАМ ----
                start_trim_perc = self.trim_start_spinbox.value()
                end_trim_perc = self.trim_end_spinbox.value()
                
                if start_trim_perc > 0 or end_trim_perc > 0:
                    num_points = len(current_data)
                    start_index = int(num_points * start_trim_perc / 100)
                    end_index = int(num_points * (100 - end_trim_perc) / 100)
                    current_data = current_data.iloc[start_index:end_index]
                    
                # Применение медианного фильтра
                if self.median_filter_checkbox.isChecked():
                    window_size = self.median_window_spinbox.value()
                    current_data[y_col] = current_data[y_col].rolling(window=window_size, center=True).median()
                    current_data.dropna(inplace=True)

                # Применение сглаживания
                if self.smooth_checkbox.isChecked():
                    window_size = self.smooth_window_spinbox.value()
                    y_values = current_data[y_col].rolling(window=window_size, center=True).mean().dropna()
                else:
                    y_values = current_data[y_col]

                if not y_values.empty:
                    amplitude = y_values.max() - y_values.min()
                    all_amps.append(amplitude)
                    all_freqs_ghz.append(current_f_hz / 1e9)

            self.ax.clear()
            self.fft_ax.clear()

            # Построение верхнего графика (для выбранной частоты)
            f_value_hz = float(f_value_ghz_str) * 1e9
            selected_data = self.data[self.data['f (Hz)'] == f_value_hz].copy()
            
            # ---- ОТСЕЧЕНИЕ ПО ПОРОГУ ДЛЯ ВЕРХНЕГО ГРАФИКА ----
            threshold = self.threshold_spinbox.value()
            if threshold > 0:
                selected_data = selected_data[abs(selected_data[y_col]) <= threshold]

            # ---- ОТСЕЧЕНИЕ ДАННЫХ ПО ПРОЦЕНТАМ ДЛЯ ВЕРХНЕГО ГРАФИКА ----
            start_trim_perc = self.trim_start_spinbox.value()
            end_trim_perc = self.trim_end_spinbox.value()
            if start_trim_perc > 0 or end_trim_perc > 0:
                num_points = len(selected_data)
                start_index = int(num_points * start_trim_perc / 100)
                end_index = int(num_points * (100 - end_trim_perc) / 100)
                selected_data = selected_data.iloc[start_index:end_index]
            
            if self.median_filter_checkbox.isChecked():
                window_size = self.median_window_spinbox.value()
                selected_data[y_col] = selected_data[y_col].rolling(window=window_size, center=True).median()
                selected_data.dropna(inplace=True)
            
            if self.smooth_checkbox.isChecked():
                window_size = self.smooth_window_spinbox.value()
                y_plot = selected_data[y_col].rolling(window=window_size, center=True).mean()
                x_plot = selected_data[x_col]
                combined_df = pd.DataFrame({'x': x_plot, 'y': y_plot}).dropna()
                x_plot = combined_df['x']
                y_plot = combined_df['y']
            else:
                x_plot = selected_data[x_col]
                y_plot = selected_data[y_col]

            if not x_plot.empty and not y_plot.empty:
                self.ax.plot(x_plot, y_plot, color='black', linestyle='-')
                
                formatter = ticker.ScalarFormatter(useMathText=True)
                formatter.set_scientific(True)
                formatter.set_powerlimits((-9, -9))
                self.ax.yaxis.set_major_formatter(formatter)
                
                self.ax.set_xlabel(x_col)
                self.ax.set_ylabel(y_col)
                self.ax.set_title(f'График {y_col} vs {x_col} для частоты {f_value_ghz_str} ГГц')

                amplitude = y_plot.max() - y_plot.min()
                self.amplitude_label.setText(f'Амплитуда колебаний: {amplitude:.4e}')
            else:
                self.ax.set_title('Данные для выбранной частоты отсутствуют')
                self.amplitude_label.setText('Амплитуда колебаний: Н/Д')
            
            self.ax.grid(True)
            self.canvas.draw()
            
            # Построение нижнего графика (амплитуда от частоты)
            if all_amps:
                
                # ---- СГЛАЖИВАНИЕ ЧАСТОТНОГО ГРАФИКА ----
                if self.fft_smooth_checkbox.isChecked():
                    window_size = self.fft_smooth_window_spinbox.value()
                    smoothed_amps = pd.Series(all_amps).rolling(window=window_size, center=True).mean().dropna().tolist()
                    smoothed_freqs = pd.Series(all_freqs_ghz).rolling(window=window_size, center=True).mean().dropna().tolist()
                else:
                    smoothed_amps = all_amps
                    smoothed_freqs = all_freqs_ghz

                self.fft_ax.plot(smoothed_freqs, smoothed_amps, color='blue', linestyle='-', marker='o')
                
                formatter = ticker.ScalarFormatter(useMathText=True)
                formatter.set_scientific(True)
                formatter.set_powerlimits((-9, -9))
                self.fft_ax.yaxis.set_major_formatter(formatter)
                
                self.fft_ax.set_xlabel('Частота (ГГц)')
                self.fft_ax.set_ylabel('Амплитуда колебаний')
                self.fft_ax.set_title('Амплитуда от частоты (с учётом фильтров)')
                
                fft_amplitude = np.max(all_amps)
                self.fft_amplitude_label.setText(f'Макс. амплитуда по частотам: {fft_amplitude:.4e}')

                # Сохраняем данные в атрибуты класса для дальнейшего сохранения
                self.all_freqs_ghz = all_freqs_ghz
                self.all_amps = all_amps
                self.save_button.setEnabled(True)
            else:
                self.fft_ax.set_title('Данные для построения графика отсутствуют')
                self.fft_amplitude_label.setText('Макс. амплитуда по частотам: Н/Д')
                self.save_button.setEnabled(False)

            self.fft_ax.grid(True)
            self.fft_canvas.draw()
            
        except KeyError as e:
            self.show_error_message(f"Ошибка: Столбец {e} не найден в данных.")
        except ValueError:
            self.show_error_message("Неверное значение частоты.")
            
    def save_amplitude_data(self):
        if self.all_freqs_ghz and self.all_amps:
            try:
                file_path, _ = QFileDialog.getSaveFileName(self, 'Сохранить данные', '', 'Text Files (*.txt);;All Files (*)')
                if file_path:
                    data_to_save = pd.DataFrame({
                        'Частота (ГГц)': self.all_freqs_ghz,
                        'Амплитуда колебаний': self.all_amps
                    })
                    data_to_save.to_csv(file_path, sep='\t', index=False)
                    QMessageBox.information(self, "Успех", f"Данные успешно сохранены в файл:\n{file_path}")
            except Exception as e:
                self.show_error_message(f"Ошибка при сохранении файла: {e}")
        else:
            self.show_error_message("Нет данных для сохранения. Пожалуйста, сначала постройте график.")

    def show_error_message(self, message):
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Warning)
        msg_box.setWindowTitle("Ошибка")
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = DataPlotterApp()
    ex.show()
    sys.exit(app.exec_())