import sys
import os # --- ИЗМЕНЕНИЕ 1: Импортируем модуль os ---
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton, QHBoxLayout,
    QMessageBox
)
from PyQt5.QtCore import Qt

class DataViewerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data = []
        self.is_concentration_mode = False
        
        # --- ИЗМЕНЕНИЕ 2: Формируем абсолютный путь к файлу ---
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.filename = os.path.join(base_dir, "c_data.txt")
        
        self.initUI()
        self.load_data(self.filename)

    def initUI(self):
        self.setWindowTitle("Просмотрщик данных")
        self.setGeometry(100, 100, 600, 400)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        main_layout = QVBoxLayout()
        main_widget.setLayout(main_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Номер образца", "Объем A", "Объем B", "Объем C"])
        main_layout.addWidget(self.table)
        
        self.table.cellChanged.connect(self.handle_cell_changed)
        self.table.itemDoubleClicked.connect(self.handle_double_click)

        button_layout = QHBoxLayout()
        self.toggle_button = QPushButton("Переключить на концентрации")
        self.toggle_button.clicked.connect(self.toggle_display_mode)
        button_layout.addWidget(self.toggle_button)
        main_layout.addLayout(button_layout)

    def load_data(self, filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        try:
                            parts = line.strip().split(';')
                            sample_num = int(parts[0])
                            vols = {}
                            for part in parts[1:]:
                                key, value = part.strip().split(':')
                                vols[key.strip()] = float(value)
                            
                            self.data.append({
                                "sample_num": sample_num,
                                "a": vols.get('a', 0.0),
                                "b": vols.get('b', 0.0),
                                "c": vols.get('c', 0.0)
                            })
                        except (IndexError, ValueError) as e:
                            print(f"Ошибка парсинга строки: '{line.strip()}' -> {e}")
            self.update_table()
        except FileNotFoundError:
            QMessageBox.critical(self, "Ошибка", f"Файл '{filename}' не найден.")
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка при чтении файла: {e}")
            self.close()

    def update_table(self):
        self.table.cellChanged.disconnect(self.handle_cell_changed)
        
        self.table.setRowCount(len(self.data))
        for row, row_data in enumerate(self.data):
            sample_num = row_data["sample_num"]
            vol_a = row_data["a"]
            vol_b = row_data["b"]
            vol_c = row_data["c"]

            item_sample_num = QTableWidgetItem(str(sample_num))
            item_sample_num.setFlags(item_sample_num.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 0, item_sample_num)

            if self.is_concentration_mode:
                total_vol = vol_a + vol_b + vol_c
                if total_vol > 0:
                    conc_a = vol_a / total_vol * 100
                    conc_b = vol_b / total_vol * 100
                    conc_c = vol_c / total_vol * 100
                else:
                    conc_a, conc_b, conc_c = 0.0, 0.0, 0.0
                
                item_a = QTableWidgetItem(f"{conc_a:.2f}%")
                item_b = QTableWidgetItem(f"{conc_b:.2f}%")
                item_c = QTableWidgetItem(f"{conc_c:.2f}%")
            else:
                item_a = QTableWidgetItem(str(vol_a))
                item_b = QTableWidgetItem(str(vol_b))
                item_c = QTableWidgetItem(str(vol_c))
            
            item_a.setFlags(item_a.flags() | Qt.ItemIsEditable)
            item_b.setFlags(item_b.flags() | Qt.ItemIsEditable)
            item_c.setFlags(item_c.flags() | Qt.ItemIsEditable)

            self.table.setItem(row, 1, item_a)
            self.table.setItem(row, 2, item_b)
            self.table.setItem(row, 3, item_c)
            
        self.table.cellChanged.connect(self.handle_cell_changed)
        
    def handle_double_click(self, item):
        row, col = item.row(), item.column()
        if self.is_concentration_mode and col in [1, 2, 3]:
            key = ["a", "b", "c"][col - 1]
            original_value = self.data[row][key]
            ml_item = QTableWidgetItem(str(original_value))
            ml_item.setFlags(self.table.item(row, col).flags() | Qt.ItemIsEditable)
            self.table.setItem(row, col, ml_item)

    def toggle_display_mode(self):
        self.is_concentration_mode = not self.is_concentration_mode
        self.update_table()
        
        if self.is_concentration_mode:
            self.toggle_button.setText("Переключить на объемы (мл)")
            self.table.setHorizontalHeaderLabels(["Номер образца", "Концентрация A", "Концентрация B", "Концентрация C"])
        else:
            self.toggle_button.setText("Переключить на концентрации")
            self.table.setHorizontalHeaderLabels(["Номер образца", "Объем A", "Объем B", "Объем C"])

    def handle_cell_changed(self, row, column):
        if column == 0:
            return
        
        try:
            new_value_text = self.table.item(row, column).text()
            new_value = float(new_value_text)

            data_row = self.data[row]
            if column == 1:
                data_row["a"] = new_value
            elif column == 2:
                data_row["b"] = new_value
            elif column == 3:
                data_row["c"] = new_value
                
            self.update_table()

        except (ValueError, IndexError):
            QMessageBox.warning(self, "Ошибка ввода", "Введите корректное числовое значение.")
            self.update_table()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = DataViewerApp()
    ex.show()
    sys.exit(app.exec_())