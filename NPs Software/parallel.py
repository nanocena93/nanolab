import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import random
import numpy as np

def parse_custom_data(filepath):
    rows = []
    with open(filepath, encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split(';')
            if not parts or len(parts) < 2:
                continue
            row = {}
            row['id'] = parts[0].strip()
            for part in parts[1:]:
                if '•' in part:
                    k, v = part.split('•')
                    k = k.strip()
                    v = v.strip().replace(',', '.')
                    # Преобразуем к числу, если возможно
                    try:
                        v = float(v)
                    except ValueError:
                        pass
                    # Приводим PrOH к EtOH для унификации
                    if k == 'PrOH':
                        k = 'EtOH'
                    row[k] = v
            rows.append(row)
    return pd.DataFrame(rows)

class ParallelCoordinatesApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("График параллельных координат")
        self.setGeometry(100, 100, 900, 700)

        self.canvas = FigureCanvas(plt.Figure(figsize=(10, 6)))
        self.button = QPushButton("Показать график")
        self.button.clicked.connect(self.plot_parallel_coordinates)

        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        layout.addWidget(self.button)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        self.lines = []
        self.df_vis = None

        # Для обработки событий мыши
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

    def normalize_df(self, df, cols):
        normed = df[cols].copy()
        for col in cols:
            vals = normed[col].values.astype(float)
            minv, maxv = np.nanmin(vals), np.nanmax(vals)
            if maxv > minv:
                normed[col] = (vals - minv) / (maxv - minv)
            else:
                normed[col] = 0.5
        return normed

    def plot_parallel_coordinates(self):
        ax = self.canvas.figure.clear()
        ax = self.canvas.figure.add_subplot(111)

        datafile = os.path.join(os.path.dirname(__file__), "data.txt")
        df = parse_custom_data(datafile)
        cols = ['D', 'EtOH', 'H2O', 'NH4OH', 'TEOS']
        self.df_vis = self.normalize_df(df, cols)
        self.df_vis['id'] = df['id']

        ax.set_title('График параллельных координат (нормировано)')
        ax.grid(True)

        self.lines = []
        for idx, row in self.df_vis.iterrows():
            values = [row[c] for c in cols]
            color = [random.random(), random.random(), random.random()]
            line, = ax.plot(cols, values, color=color, linewidth=2, alpha=0.7, picker=5)
            self.lines.append((line, idx))

        ax.set_ylabel('Нормированные значения')
        self.canvas.draw()

    def on_hover(self, event):
        if not self.lines or self.df_vis is None or event.inaxes is None:
            self.setWindowTitle("График параллельных координат")
            return

        found = False
        for line, idx in self.lines:
            cont, _ = line.contains(event)
            if cont:
                # Подсветить линию
                line.set_linewidth(4)
                line.set_alpha(1)
                # Показать параметры в заголовке
                params = self.df_vis.iloc[idx]
                txt = f"id: {params['id']}; D: {params['D']:.2f}; EtOH: {params['EtOH']:.2f}; H2O: {params['H2O']:.2f}; NH4OH: {params['NH4OH']:.2f}; TEOS: {params['TEOS']:.2f}"
                self.setWindowTitle(txt)
                found = True
            else:
                line.set_linewidth(2)
                line.set_alpha(0.7)
        if not found:
            self.setWindowTitle("График параллельных координат")
        self.canvas.draw_idle()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ParallelCoordinatesApp()
    window.show()
    sys.exit(app.exec_())