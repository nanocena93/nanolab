import sys
import numpy as np
import matplotlib.pyplot as plt
from PyQt5 import QtWidgets, QtCore
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas, NavigationToolbar2QT as NavigationToolbar
import statsmodels.api as sm # Для статистической модели и доверительных интервалов
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline

# Ваши тестовые данные
data_raw = """
A0; D•350; EtOH•60; H2O•3; NH4OH•8; TEOS•6;
A1; D•320; EtOH•75; H2O•3; NH4OH•8; TEOS•6;
A2; D•90; EtOH•50; H2O•3; NH4OH•2; TEOS•5;
B0; D•450; EtOH•50; H2O•3; NH4OH•8; TEOS•10;
B3; D•355; EtOH•50; H2O•3; NH4OH•8; TEOS•6.5;
B4; D•305; EtOH•50; H2O•3; NH4OH•8; TEOS•4;
B5; D•300; EtOH•50; H2O•3; NH4OH•8; TEOS•3;
D0; D•353; EtOH•50; H2O•6; NH4OH•16; TEOS•8;
D1; D•346; EtOH•50; H2O•6; NH4OH•16; TEOS•6;
D2; D•299; EtOH•50; H2O•6; NH4OH•16; TEOS•4;
D3; D•207; EtOH•50; H2O•6; NH4OH•16; TEOS•2;
D4; D•156; EtOH•50; H2O•6; NH4OH•16; TEOS•1;
E0; D•306; EtOH•50; H2O•6; NH4OH•12; TEOS•2;
F0; D•258; EtOH•50; H2O•6; NH4OH•10; TEOS•2;
F1; D•236; EtOH•50; H2O•6; NH4OH•10; TEOS•1;
"""

def parse_data(raw_data):
    """Парсит строковые данные в список словарей."""
    parsed_list = []
    for line in raw_data.strip().split('\n'):
        if not line.strip():
            continue
        parts = line.split(';')
        entry = {}
        for part in parts:
            part = part.strip()
            if '•' in part:
                key, value = part.split('•')
                try:
                    entry[key.strip()] = float(value.strip())
                except ValueError:
                    pass 
            else:
                entry['#'] = part 
        if entry: 
            parsed_list.append(entry)
    return parsed_list

class PredictivePlotter(QtWidgets.QMainWindow):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.setWindowTitle("Прогностический график с доверительными интервалами")
        self.setGeometry(100, 100, 900, 700)

        self.main_widget = QtWidgets.QWidget()
        self.setCentralWidget(self.main_widget)
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)

        self.figure = plt.figure(figsize=(9, 7))
        self.canvas = FigureCanvas(self.figure)
        self.layout.addWidget(self.canvas)

        self.toolbar = NavigationToolbar(self.canvas, self)
        self.layout.addWidget(self.toolbar)

        self.control_layout = QtWidgets.QGridLayout()
        self.layout.addLayout(self.control_layout)

        self.param_options = ["EtOH", "H2O", "NH4OH", "TEOS"]
        self.units = {
            "D": "нм", "EtOH": "мл", "H2O": "мл", "NH4OH": "мл", "TEOS": "мл"
        }
        
        # X-axis (predictor) parameter
        self.control_layout.addWidget(QtWidgets.QLabel("Независимая переменная (X):"), 0, 0)
        self.x_combo = QtWidgets.QComboBox()
        self.x_combo.addItems(self.param_options)
        self.x_combo.setCurrentText("TEOS") 
        self.control_layout.addWidget(self.x_combo, 0, 1)

        # Y-axis (response) parameter - always D
        self.control_layout.addWidget(QtWidgets.QLabel("Зависимая переменная (Y):"), 1, 0)
        self.y_label = QtWidgets.QLabel(f"D, {self.units['D']}") # D is fixed as response
        self.control_layout.addWidget(self.y_label, 1, 1)

        # Polynomial degree
        self.control_layout.addWidget(QtWidgets.QLabel("Степень полинома:"), 2, 0)
        self.degree_input = QtWidgets.QLineEdit("1") # Default to linear regression
        self.control_layout.addWidget(self.degree_input, 2, 1)

        # Filter controls
        self.filter_combos = []
        self.filter_values = []
        
        all_numeric_params_for_filter = [p for p in self.param_options] 

        for i, param in enumerate(all_numeric_params_for_filter):
            row_idx = i + 3 # Starting row for filters
            self.control_layout.addWidget(QtWidgets.QLabel(f"Фильтр {param}:"), row_idx, 0)
            value_input = QtWidgets.QLineEdit()
            value_input.setPlaceholderText(f"Значение {param} (пусто = нет фильтра)")
            self.control_layout.addWidget(value_input, row_idx, 1)
            self.filter_combos.append(param)
            self.filter_values.append(value_input)


        self.plot_button = QtWidgets.QPushButton("Построить график предсказания")
        self.plot_button.clicked.connect(self.plot_prediction)
        self.control_layout.addWidget(self.plot_button, len(all_numeric_params_for_filter) + 3, 0, 1, 2)

        self.plot_prediction() # Plot on initial load

    def plot_prediction(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        x_param = self.x_combo.currentText()
        y_param = "D" # Fixed as D
        
        try:
            degree = int(self.degree_input.text())
            if degree < 1:
                raise ValueError("Степень полинома должна быть >= 1")
        except ValueError as e:
            QtWidgets.QMessageBox.warning(self, "Ошибка ввода", f"Неверная степень полинома: {e}")
            self.canvas.draw()
            return

        xs_raw, ys_raw = [], []

        # Collect filter values
        active_filters = {}
        for i, param_key in enumerate(self.filter_combos):
            value_str = self.filter_values[i].text().strip()
            if value_str:
                try:
                    active_filters[param_key] = float(value_str)
                except ValueError:
                    QtWidgets.QMessageBox.warning(self, "Ошибка ввода", f"Неверный формат значения для фильтра {param_key}.")
                    self.canvas.draw()
                    return

        for entry in self.data:
            try:
                x_val = entry.get(x_param)
                y_val = entry.get(y_param) # This is D

                # Apply filters
                is_filtered = False
                for filter_param, filter_value in active_filters.items():
                    # Only apply filter if the parameter is not the X-axis parameter
                    if filter_param != x_param: 
                        if entry.get(filter_param) != filter_value:
                            is_filtered = True
                            break
                if is_filtered:
                    continue

                if all(isinstance(v, (int, float)) for v in [x_val, y_val]):
                    xs_raw.append(x_val)
                    ys_raw.append(y_val)
            except TypeError:
                continue 

        if len(xs_raw) < 2:
            ax.text(0.5, 0.5, "Недостаточно данных (минимум 2 точки) для построения модели.\n"
                                "Проверьте выбранные параметры и фильтры.",
                      horizontalalignment='center', verticalalignment='center',
                      transform=ax.transAxes, fontsize=12, color='red')
            self.canvas.draw()
            return

        xs = np.array(xs_raw).reshape(-1, 1) # Reshape for sklearn/statsmodels
        ys = np.array(ys_raw)

        # Prepare X for statsmodels (add constant for intercept)
        X_sm = sm.add_constant(xs)
        if degree > 1:
            poly = PolynomialFeatures(degree=degree, include_bias=False)
            X_poly = poly.fit_transform(xs)
            X_sm = sm.add_constant(X_poly) # Add constant to polynomial features
            
        # Fit OLS model
        try:
            model = sm.OLS(ys, X_sm)
            results = model.fit()
        except Exception as e:
            ax.text(0.5, 0.5, f"Ошибка при построении модели: {e}",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12, color='red')
            self.canvas.draw()
            return

        # Generate points for prediction curve
        x_min, x_max = xs.min(), xs.max()
        x_pred_range = np.linspace(x_min, x_max, 200).reshape(-1, 1)

        # Prepare prediction range for statsmodels
        X_pred_sm = sm.add_constant(x_pred_range)
        if degree > 1:
            poly_pred = PolynomialFeatures(degree=degree, include_bias=False)
            X_pred_sm = sm.add_constant(poly_pred.fit_transform(x_pred_range))
            
        # Get predictions and confidence intervals
        predictions = results.get_prediction(X_pred_sm)
        # alpha=0.05 for 95% confidence interval
        summary_frame = predictions.summary_frame(alpha=0.05) 

        # Plotting
        ax.scatter(xs, ys, color='blue', label='Исходные данные', s=50, alpha=0.7)
        ax.plot(x_pred_range, summary_frame['mean'], color='red', label='Линия предсказания')
        ax.fill_between(x_pred_range.flatten(), summary_frame['obs_ci_lower'], summary_frame['obs_ci_upper'],
                        color='red', alpha=0.2, label='95% Прогностический интервал')
        ax.fill_between(x_pred_range.flatten(), summary_frame['mean_ci_lower'], summary_frame['mean_ci_upper'],
                        color='green', alpha=0.2, label='95% Доверительный интервал среднего')

        ax.set_xlabel(f'{x_param}, {self.units.get(x_param, "")}')
        ax.set_ylabel(f'{y_param}, {self.units.get(y_param, "")}')
        ax.set_title(f'Прогноз D от {x_param} (степень {degree})')
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.6)

        self.figure.tight_layout()
        self.canvas.draw()

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    parsed_data = parse_data(data_raw)
    viewer = PredictivePlotter(parsed_data)
    viewer.show()
    sys.exit(app.exec_())