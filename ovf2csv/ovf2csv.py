import sys
import os
import csv
from PyQt5.QtWidgets import (QApplication, QWidget, QPushButton, QVBoxLayout,
                             QLabel, QFileDialog, QLineEdit, QHBoxLayout, QMessageBox)
from PyQt5.QtCore import Qt

def parse_ovf_header(file_path):
    """
    Парсит заголовок OVF-файла, делая его более устойчивым к форматированию и кодировке.
    """
    header = {}
    data_start_line = -1
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        for i, line in enumerate(lines):
            clean_line = line.strip()
            if clean_line == '# Begin: Data Text':
                data_start_line = i + 1
                break
            
            if clean_line.startswith('#'):
                colon_index = clean_line.find(':')
                if colon_index != -1:
                    key = clean_line[1:colon_index].strip()
                    value = clean_line[colon_index+1:].strip()
                    header[key] = value

        for key in ['xnodes', 'ynodes', 'znodes']:
            if key in header:
                header[key] = int(header[key])
        
        for key in ['xmin', 'ymin', 'zmin', 'xmax', 'ymax', 'zmax', 'xstepsize', 'ystepsize', 'zstepsize']:
            if key in header:
                header[key] = float(header[key])

    except Exception as e:
        print(f"Ошибка при парсинге заголовка '{file_path}': {e}")
        return {}, -1

    return header, data_start_line

def ovf_to_csv_manual(ovf_file_path, csv_file_path):
    print(f"Попытка конвертации файла: {ovf_file_path}")
    try:
        header, data_start = parse_ovf_header(ovf_file_path)

        if data_start == -1:
            print(f"Ошибка: Не найден маркер '# Begin: Data Text' в файле '{ovf_file_path}'.")
            return False

        nx = header.get('xnodes')
        ny = header.get('ynodes')
        nz = header.get('znodes')
        xmin = header.get('xmin')
        ymin = header.get('ymin')
        zmin = header.get('zmin')
        xstep = header.get('xstepsize')
        ystep = header.get('ystepsize')
        zstep = header.get('zstepsize')

        required_params = ['xnodes', 'ynodes', 'znodes', 'xmin', 'ymin', 'zmin', 'xstepsize', 'ystepsize', 'zstepsize']
        if not all(param in header for param in required_params):
            print(f"Ошибка: Отсутствуют необходимые параметры сетки в заголовке файла '{ovf_file_path}'.")
            return False

        with open(ovf_file_path, 'r', encoding='utf-8') as infile, \
             open(csv_file_path, 'w', newline='', encoding='utf-8') as outfile:
            
            writer = csv.writer(outfile)
            writer.writerow(['x', 'y', 'z', 'vx', 'vy', 'vz'])
            
            for _ in range(data_start):
                next(infile)

            data_counter = 0
            for k in range(nz):
                for j in range(ny):
                    for i in range(nx):
                        try:
                            line = next(infile)
                            vx, vy, vz = map(float, line.split())
                            
                            x = xmin + i * xstep
                            y = ymin + j * ystep
                            z = zmin + k * zstep

                            # --- ИЗМЕНЕНИЯ ЗДЕСЬ ---
                            x_scaled = round(x * 1e8, 1)
                            y_scaled = round(y * 1e8, 1)
                            z_scaled = round(z * 1e8, 1)
                            # --- КОНЕЦ ИЗМЕНЕНИЙ ---

                            writer.writerow([x_scaled, y_scaled, z_scaled, vx, vy, vz])
                            data_counter += 1
                        except (StopIteration, ValueError) as e:
                            print(f"Ошибка данных в файле '{ovf_file_path}' на строке {data_start + data_counter + 1}: {e}")
                            return False
        print(f"Успешно сконвертирован: {ovf_file_path}")
        return True
    except Exception as e:
        print(f"Непредвиденная ошибка при конвертации '{ovf_file_path}': {e}")
        return False

class ConverterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.folder_path = ""

    def init_ui(self):
        self.setWindowTitle('OVF to CSV Converter')
        self.setGeometry(100, 100, 500, 150)
        main_layout = QVBoxLayout()
        folder_layout = QHBoxLayout()
        self.folder_label = QLabel('Путь к папке с файлами OVF:')
        self.folder_path_edit = QLineEdit()
        self.folder_path_edit.setReadOnly(True)
        self.browse_button = QPushButton('Выбрать папку')
        self.browse_button.clicked.connect(self.select_folder)
        folder_layout.addWidget(self.folder_label)
        folder_layout.addWidget(self.folder_path_edit)
        folder_layout.addWidget(self.browse_button)
        self.convert_button = QPushButton('Запустить конвертацию')
        self.convert_button.clicked.connect(self.start_conversion)
        self.convert_button.setEnabled(False)
        main_layout.addLayout(folder_layout)
        main_layout.addWidget(self.convert_button)
        self.setLayout(main_layout)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Выбрать папку с файлами OVF")
        if folder:
            self.folder_path = folder
            self.folder_path_edit.setText(self.folder_path)
            self.convert_button.setEnabled(True)

    def start_conversion(self):
        if not self.folder_path:
            QMessageBox.warning(self, "Ошибка", "Пожалуйста, выберите папку.")
            return

        output_folder = os.path.join(self.folder_path, "converted_csv")
        os.makedirs(output_folder, exist_ok=True)
        
        ovf_files = [f for f in os.listdir(self.folder_path) if f.lower().endswith('.ovf')]
        
        if not ovf_files:
            QMessageBox.information(self, "Информация", "В выбранной папке нет файлов .ovf.")
            return

        success_count = 0
        total_count = len(ovf_files)
        
        for ovf_file in ovf_files:
            ovf_path = os.path.join(self.folder_path, ovf_file)
            file_name_without_ext = os.path.splitext(ovf_file)[0]
            csv_path = os.path.join(output_folder, f"{file_name_without_ext}.csv")
            
            if ovf_to_csv_manual(ovf_path, csv_path):
                success_count += 1

        QMessageBox.information(self, "Готово!", 
                                f"Конвертация завершена. Успешно обработано {success_count} из {total_count} файлов.\n"
                                f"Файлы сохранены в папке: {output_folder}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = ConverterApp()
    ex.show()
    sys.exit(app.exec_())