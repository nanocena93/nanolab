import numpy as np
import pandas as pd
from PyQt5 import QtWidgets, QtCore
import sys
import os

def read_data_file(filepath):
    with open(filepath, encoding="utf-8") as f:
        lines = f.readlines()
    return "\n".join(line for line in lines if "PrOH" not in line)

def parse_data_to_dataframe(raw_data):
    """Парсит строковые данные в pandas DataFrame."""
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
        if entry:
            parsed_list.append(entry)
    df = pd.DataFrame(parsed_list)
    numeric_cols = ["D", "EtOH", "H2O", "NH4OH", "TEOS"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    return df.dropna(subset=numeric_cols)

def get_correlation_matrix(df):
    return df.corr()

column_mapping = {
    "TEOS": "T",
    "NH4OH": "N",
    "H2O": "H",
    "EtOH": "E",
    "D": "D"
}

class CorrelationSquare(QtWidgets.QWidget):
    def __init__(self, name, value):
        super().__init__()
        hbox = QtWidgets.QHBoxLayout()
        hbox.setContentsMargins(0, 0, 0, 0)
        hbox.setSpacing(0)
        label_name = QtWidgets.QLabel(name)
        label_name.setStyleSheet("font-size: 14px; min-width: 24px; margin: 0; padding: 0;")
        hbox.addWidget(label_name)
        label_square = QtWidgets.QLabel(f"{value:5.2f}")
        label_square.setAlignment(QtCore.Qt.AlignCenter)
        label_square.setFixedSize(40, 40)
        label_square.setStyleSheet(
            f"""
            font-size: 14px;
            font-weight: normal;
            background-color: {self.corr_color(value)};
            color: #222;
            margin: 0; padding: 0;
            """
        )
        hbox.addWidget(label_square)
        self.setLayout(hbox)
        self.setFixedHeight(40)

    def corr_color(self, v):
        v = max(-1, min(1, v))
        if v < 0:
            r = 255
            g = int(255 * (1 + v))
            b = int(255 * (1 + v))
        else:
            r = int(255 * (1 - v))
            g = int(255 * (1 - v))
            b = 255
        return f"rgb({r},{g},{b})"

class CorrelationColumn(QtWidgets.QWidget):
    def __init__(self, corr_matrix, column_mapping):
        super().__init__()
        self.setWindowTitle("Корреляция с D")
        grid = QtWidgets.QGridLayout()
        grid.setSpacing(0)
        grid.setContentsMargins(0, 0, 0, 0)
        for i, col in enumerate(["T", "N", "H", "E"]):
            orig_col = [k for k, v in column_mapping.items() if v == col][0]
            corr_value = corr_matrix.loc[orig_col, "D"]
            square = CorrelationSquare(col, corr_value)
            grid.addWidget(square, i, 0)
        self.setLayout(grid)
        self.setFixedWidth(90)
        self.setFixedHeight(160)

def create_correlation_widget(data_filepath):
    """
    Возвращает готовый PyQt5-виджет для отображения корреляций с D.
    Используйте этот виджет в своем layout.
    """
    data_raw = read_data_file(data_filepath)
    df = parse_data_to_dataframe(data_raw)
    corr_matrix = get_correlation_matrix(df)
    widget = CorrelationColumn(corr_matrix, column_mapping)
    return widget

# Для использования в другой программе:
# 1. Импортируйте этот файл.
# 2. Используйте read_data_file, parse_data_to_dataframe, get_correlation_matrix, CorrelationColumn, CorrelationSquare.
# Пример:
# data_raw = read_data_file("путь_к_файлу")
# df = parse_data_to_dataframe(data_raw)
# corr_matrix = get_correlation_matrix(df)
# widget = CorrelationColumn(corr_matrix, column_mapping)
# main_layout.addWidget(create_correlation_widget("путь_к_файлу"))