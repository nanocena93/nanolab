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
        self.fft_freqs = None
        self.fft_amps = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Просмотрщик данных с БПФ')
        self.setGeometry(100, 100, 1200, 800)

        main_layout = QHBoxLayout()

        control_panel_layout = QVBoxLayout()
        control_panel_layout.setSpacing(15)

        load_group = QGroupBox("Загрузка данных")
        load_layout = QVBoxLayout()
        self.load_button = QPushButton('Открыть файл')
        self.load_button.clicked.connect(self.load_data)
        load_layout.addWidget(self.load_button)
        load_group.setLayout(load_layout)
        control_panel_layout.addWidget(load_group)

        select_group = QGroupBox("Выбор данных")
        select_layout = QVBoxLayout()
        
        select_layout.addWidget(QLabel('Столбец X:'))
        self.x_combo = QComboBox()
        select_layout.addWidget(self.x_combo)

        select_layout.addWidget(QLabel('Столбец Y:'))
        self.y_combo = QComboBox()
        select_layout.addWidget(self.y_combo)
        
        select_group.setLayout(select_layout)
        control_panel_layout.addWidget(select_group)
        
        fs_group = QGroupBox("Настройки БПФ")
        fs_layout = QHBoxLayout()
        fs_layout.addWidget(QLabel('Частота дискретизации (Fs) в Гц:'))
        self.fs_spinbox = QDoubleSpinBox()
        self.fs_spinbox.setDecimals(0)
        self.fs_spinbox.setMinimum(1.0)
        self.fs_spinbox.setMaximum(1e12)
        self.fs_spinbox.setSingleStep(1e9)
        self.fs_spinbox.setValue(360000000000)
        self.fs_spinbox.setToolTip("Введите Fs в Герцах. 1 ГГц = 1e9 Гц")
        fs_layout.addWidget(self.fs_spinbox)
        fs_group.setLayout(fs_layout)
        control_panel_layout.addWidget(fs_group)

        filter_group = QGroupBox("Настройки фильтрации")
        filter_layout = QVBoxLayout()

        trim_group = QGroupBox("Отсечение данных БПФ (%)")
        trim_layout = QVBoxLayout()
        trim_layout.addWidget(QLabel('Процент от начала:'))
        self.trim_start_spinbox = QSpinBox()
        self.trim_start_spinbox.setMinimum(0)
        self.trim_start_spinbox.setMaximum(50)
        self.trim_start_spinbox.setValue(1) # Значение по умолчанию 1%
        trim_layout.addWidget(self.trim_start_spinbox)
        
        trim_layout.addWidget(QLabel('Процент от конца:'))
        self.trim_end_spinbox = QSpinBox()
        self.trim_end_spinbox.setMinimum(0)
        self.trim_end_spinbox.setMaximum(50)
        self.trim_end_spinbox.setValue(50) # Значение по умолчанию 50%
        trim_layout.addWidget(self.trim_end_spinbox)
        
        trim_group.setLayout(trim_layout)
        filter_layout.addWidget(trim_group)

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
        
        fft_smooth_group = QGroupBox("Сглаживание БПФ спектра")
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
        
        analysis_group = QGroupBox("Анализ сигнала")
        analysis_layout = QVBoxLayout()
        
        self.amplitude_label = QLabel('Амплитуда колебаний: Н/Д')
        self.fft_amplitude_label = QLabel('Макс. амплитуда по БПФ: Н/Д')
        self.save_button = QPushButton("Сохранить данные БПФ")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_fft_data)

        analysis_layout.addWidget(self.amplitude_label)
        analysis_layout.addWidget(self.fft_amplitude_label)
        analysis_layout.addWidget(self.save_button)
        
        analysis_group.setLayout(analysis_layout)
        control_panel_layout.addWidget(analysis_group)

        self.plot_button = QPushButton('Построить график')
        self.plot_button.clicked.connect(self.plot_data)
        control_panel_layout.addWidget(self.plot_button)

        control_panel_layout.addStretch(1)

        plot_area_layout = QVBoxLayout()
        
        self.figure, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.figure)
        plot_area_layout.addWidget(self.canvas)
        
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
                self.update_column_comboboxes()
                
                if len(self.data.columns) >= 2:
                    self.x_combo.setCurrentIndex(0)
                    self.y_combo.setCurrentIndex(1)
                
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

    def plot_data(self):
        if self.data is None:
            self.show_error_message("Сначала загрузите файл.")
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()
        
        if not x_col or not y_col:
            self.show_error_message("Выберите столбцы для X и Y.")
            return

        try:
            selected_data = self.data.copy()
            
            if self.median_filter_checkbox.isChecked():
                window_size = self.median_window_spinbox.value()
                selected_data[y_col] = selected_data[y_col].rolling(window=window_size, center=True).median()
                selected_data.dropna(inplace=True)

            y_values_raw = selected_data[y_col].dropna()
            x_values_raw = selected_data[x_col].dropna()

            if self.smooth_checkbox.isChecked():
                window_size = self.smooth_window_spinbox.value()
                y_plot = y_values_raw.rolling(window=window_size, center=True).mean().dropna()
                x_plot = x_values_raw.iloc[y_plot.index]
            else:
                x_plot = x_values_raw
                y_plot = y_values_raw

            if x_plot.empty or y_plot.empty:
                self.show_error_message("Данные для построения графика отсутствуют после фильтрации.")
                self.ax.clear()
                self.fft_ax.clear()
                self.ax.set_title('Данные для построения графика отсутствуют')
                self.fft_ax.set_title('Данные для построения графика отсутствуют')
                self.canvas.draw()
                self.fft_canvas.draw()
                self.amplitude_label.setText('Амплитуда колебаний: Н/Д')
                self.fft_amplitude_label.setText('Макс. амплитуда по БПФ: Н/Д')
                self.save_button.setEnabled(False)
                return

            self.ax.clear()
            self.fft_ax.clear()
            
            self.ax.plot(x_plot, y_plot, color='black', linestyle='-')
            
            formatter = ticker.ScalarFormatter(useMathText=True)
            formatter.set_scientific(True)
            formatter.set_powerlimits((-9, -9))
            self.ax.yaxis.set_major_formatter(formatter)
            
            self.ax.set_xlabel(x_col)
            self.ax.set_ylabel(y_col)
            self.ax.set_title(f'График {y_col} vs {x_col}')

            amplitude = y_plot.max() - y_plot.min()
            self.amplitude_label.setText(f'Амплитуда колебаний: {amplitude:.4e}')
            
            self.ax.grid(True)
            self.canvas.draw()
            
            N = len(y_plot)
            if N > 0:
                Fs = self.fs_spinbox.value()
                T = 1.0 / Fs
                
                yf = np.fft.fft(y_plot.values)
                xf = np.fft.fftfreq(N, T)[:N//2]
                
                fft_amps = 2.0/N * np.abs(yf[0:N//2])
                
                start_trim_perc = self.trim_start_spinbox.value()
                end_trim_perc = self.trim_end_spinbox.value()
                
                if start_trim_perc > 0 or end_trim_perc > 0:
                    num_points_fft = len(fft_amps)
                    start_index_fft = int(num_points_fft * start_trim_perc / 100)
                    end_index_fft = int(num_points_fft * (100 - end_trim_perc) / 100)
                    fft_amps = fft_amps[start_index_fft:end_index_fft]
                    xf = xf[start_index_fft:end_index_fft]
                
                self.fft_freqs = xf
                self.fft_amps = fft_amps

                if self.fft_smooth_checkbox.isChecked():
                    window_size = self.fft_smooth_window_spinbox.value()
                    smoothed_amps = pd.Series(fft_amps).rolling(window=window_size, center=True).mean().dropna().values
                    smoothed_freqs = xf[~np.isnan(pd.Series(fft_amps).rolling(window=window_size, center=True).mean().values)]
                else:
                    smoothed_amps = fft_amps
                    smoothed_freqs = xf

                self.fft_ax.plot(smoothed_freqs, smoothed_amps, color='red')
                self.fft_ax.set_xlabel('Frequency (Hz)') # Обновлено
                self.fft_ax.set_ylabel('Amplitude') # Обновлено
                self.fft_ax.set_title('Спектр БПФ')
                
                if len(fft_amps[1:]) > 0:
                    max_fft_amp = np.max(fft_amps[1:])
                    self.fft_amplitude_label.setText(f'Макс. амплитуда по БПФ: {max_fft_amp:.4e}')
                else:
                    self.fft_amplitude_label.setText('Макс. амплитуда по БПФ: Н/Д')

                self.save_button.setEnabled(True)
            else:
                self.fft_ax.set_title('Данные для построения БПФ отсутствуют')
                self.fft_amplitude_label.setText('Макс. амплитуда по БПФ: Н/Д')
                self.save_button.setEnabled(False)

            self.fft_ax.grid(True)
            self.fft_canvas.draw()
            
        except KeyError as e:
            self.show_error_message(f"Ошибка: Столбец {e} не найден в данных.")
        except Exception as e:
            self.show_error_message(f"Произошла ошибка при построении графиков: {e}")
            
    def save_fft_data(self):
        if self.fft_freqs is not None and self.fft_amps is not None:
            try:
                file_path, _ = QFileDialog.getSaveFileName(self, 'Сохранить данные БПФ', '', 'Text Files (*.txt);;All Files (*)')
                if file_path:
                    data_to_save = pd.DataFrame({
                        'Частота (Гц)': self.fft_freqs,
                        'Амплитуда': self.fft_amps
                    })
                    data_to_save.to_csv(file_path, sep='\t', index=False)
                    QMessageBox.information(self, "Успех", f"Данные БПФ успешно сохранены в файл:\n{file_path}")
            except Exception as e:
                self.show_error_message(f"Ошибка при сохранении файла: {e}")
        else:
            self.show_error_message("Нет данных БПФ для сохранения. Пожалуйста, сначала постройте график.")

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