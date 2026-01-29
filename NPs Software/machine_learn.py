import sys
import pandas as pd
from PyQt5.QtWidgets import (QApplication, QMainWindow, # Убедись, что QMainWindow здесь
                             QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QMessageBox,
                             QComboBox, QSizePolicy)
from PyQt5.QtGui import QDoubleValidator
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import numpy as np

class ParticlePredictorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Предсказание размера частиц")
        self.setGeometry(100, 100, 600, 400)

        self.model = None
        self.features = []
        self.data_df = None

        self.init_ui()
        self.load_and_train_model()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Заголовок
        title_label = QLabel("Введите параметры для предсказания размера частиц (D)")
        title_label.setStyleSheet("font-size: 16pt; font-weight: bold;")
        main_layout.addWidget(title_label)
        main_layout.addSpacing(20)

        # Ввод параметров
        self.param_inputs = {}
        self.input_labels = ['EtOH', 'H2O', 'NH4OH', 'TEOS']
        double_validator = QDoubleValidator() # Для ввода дробных чисел

        for param in self.input_labels:
            h_layout = QHBoxLayout()
            label = QLabel(f"{param}:")
            label.setFixedWidth(80) # Фиксированная ширина для выравнивания
            line_edit = QLineEdit()
            line_edit.setValidator(double_validator) # Ограничиваем ввод числами
            line_edit.setPlaceholderText(f"Введите значение для {param}")
            self.param_inputs[param] = line_edit
            h_layout.addWidget(label)
            h_layout.addWidget(line_edit)
            main_layout.addLayout(h_layout)

        main_layout.addSpacing(20)

        # Кнопка предсказания
        predict_button = QPushButton("Предсказать размер частиц D")
        predict_button.clicked.connect(self.predict_particle_size)
        predict_button.setStyleSheet("font-size: 14pt; padding: 10px; background-color: #4CAF50; color: white; border-radius: 5px;")
        predict_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        main_layout.addWidget(predict_button)

        main_layout.addSpacing(20)

        # Результат предсказания
        self.result_label = QLabel("Предсказанный размер частиц D: ")
        self.result_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #333;")
        main_layout.addWidget(self.result_label)

        main_layout.addStretch() # Растягивает свободное пространство

    def load_and_train_model(self):
        try:
            with open('data.txt', 'r', encoding='utf-8') as f:
                lines = f.readlines()

            data = []
            for line in lines:
                parts = line.strip().split(';')
                row_data = {}
                for part in parts:
                    if '•' in part:
                        key_val = part.split('•')
                        key = key_val[0].strip()
                        val = key_val[1].strip()
                        try:
                            if key == 'D' and val == 'XXX':
                                row_data[key] = np.nan # Обрабатываем 'XXX' как NaN
                            else:
                                row_data[key] = float(val)
                        except ValueError:
                            row_data[key] = val # Если не число, оставляем как строку
                data.append(row_data)

            self.data_df = pd.DataFrame(data)

            # Удаляем строки с NaN в целевой переменной 'D' для обучения
            df_train = self.data_df.dropna(subset=['D']).copy()

            if df_train.empty:
                QMessageBox.critical(self, "Ошибка данных", "Нет данных для обучения модели. Проверьте файл data.txt.")
                return

            # Определяем признаки (X) и целевую переменную (y)
            # Исключаем первую колонку (A0, A1 и т.д.) и столбец D для признаков
            self.features = [col for col in df_train.columns if col not in ['D'] and col in self.input_labels]

            if not self.features:
                QMessageBox.critical(self, "Ошибка данных", "Не найдены параметры для обучения (EtOH, H2O, NH4OH, TEOS). Проверьте файл data.txt.")
                return

            X = df_train[self.features]
            y = df_train['D']

            # Обучение модели
            self.model = RandomForestRegressor(n_estimators=100, random_state=42)
            self.model.fit(X, y)

            # Оценка модели (для информации, можно вывести в консоль)
            y_pred = self.model.predict(X)
            mae = mean_absolute_error(y, y_pred)
            r2 = r2_score(y, y_pred)
            print(f"Модель успешно обучена. MAE: {mae:.2f}, R2: {r2:.2f}")

        except FileNotFoundError:
            QMessageBox.critical(self, "Ошибка", "Файл data.txt не найден. Убедитесь, что он находится в той же директории, что и программа.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка обработки данных/обучения", f"Произошла ошибка: {e}")
            print(f"Детальная ошибка: {e}") # Для отладки

    def predict_particle_size(self):
        if self.model is None:
            QMessageBox.warning(self, "Ошибка", "Модель не обучена. Проверьте данные или файл data.txt.")
            return

        input_values = {}
        try:
            for param in self.input_labels:
                value_text = self.param_inputs[param].text()
                if not value_text:
                    QMessageBox.warning(self, "Ошибка ввода", f"Пожалуйста, введите значение для параметра '{param}'.")
                    return
                input_values[param] = float(value_text)

            # Создаем DataFrame для предсказания
            # Убеждаемся, что порядок признаков соответствует тому, на котором обучалась модель
            input_df = pd.DataFrame([input_values])[self.features]

            prediction = self.model.predict(input_df)[0]
            self.result_label.setText(f"Предсказанный размер частиц D: <span style='color: blue;'>{prediction:.2f}</span>")

        except ValueError:
            QMessageBox.critical(self, "Ошибка ввода", "Пожалуйста, введите корректные числовые значения для всех параметров.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка предсказания", f"Произошла ошибка при предсказании: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ParticlePredictorApp()
    window.show()
    sys.exit(app.exec_())