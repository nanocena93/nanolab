import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import random
import string

# --- Константы и настройки файла ---
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data.txt')
COLUMNS_DISPLAY = ["#", "D, nm", "EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]
COLUMNS_INTERNAL = ["#", "D", "EtOH", "H2O", "NH4OH", "TEOS"]

GRAPH_PARAMETERS = ["EtOH, ml", "H2O, ml", "NH4OH, ml", "TEOS, ml"]

DISPLAY_TO_INTERNAL_MAP = {
    "D, nm": "D",
    "EtOH, ml": "EtOH",
    "H2O, ml": "H2O",
    "NH4OH, ml": "NH4OH",
    "TEOS, ml": "TEOS"
}
INTERNAL_TO_DISPLAY_MAP = {v: k for k, v in DISPLAY_TO_INTERNAL_MAP.items()}
INTERNAL_TO_DISPLAY_MAP["#"] = "#"

# Color definitions for D values (new constant for better organization)
D_COLOR_RANGES = [
    {"range": (170, 190), "color": "#E0BBE4", "label": "170-190 nm"},
    {"range": (190, 210), "color": "#9EDFFB", "label": "190-210 nm"},
    {"range": (210, 240), "color": "#B2F8BA", "label": "210-240 nm"},
    {"range": (240, 250), "color": "#FFFFB0", "label": "240-250 nm"},
    {"range": (250, 265), "color": "#FFD2A8", "label": "250-265 nm"},
    {"range": (265, 320), "color": "#FFB3B3", "label": "265-320 nm"},
]

# --- Функции для работы с данными ---

def parse_line(line):
    parts = line.strip().split(';')
    if len(parts) < 2:
        return None, False

    data = {}
    data[COLUMNS_INTERNAL[0]] = parts[0].strip()
    is_proh = False

    for part in parts[1:]:
        if '•' in part:
            key_val = part.split('•')
            if len(key_val) == 2:
                key = key_val[0].strip()
                value = key_val[1].strip()

                if key in COLUMNS_INTERNAL[1:]:
                    data[key] = value
                elif key == "D":
                    data["D"] = value
                elif key == "PrOH":
                    data["EtOH"] = value
                    is_proh = True

    for col_internal in COLUMNS_INTERNAL:
        if col_internal not in data:
            data[col_internal] = ""
    return data, is_proh

def format_data_to_line(data_dict, is_proh_row=False):
    parts = [data_dict[COLUMNS_INTERNAL[0]]]

    if data_dict.get("D"):
        parts.append(f"D•{data_dict['D']}")
    
    if data_dict.get("EtOH"):
        if is_proh_row:
            parts.append(f"PrOH•{data_dict['EtOH']}")
        else:
            parts.append(f"EtOH•{data_dict['EtOH']}")

    if data_dict.get("H2O"):
        parts.append(f"H2O•{data_dict['H2O']}")
    if data_dict.get("NH4OH"):
        parts.append(f"NH4OH•{data_dict['NH4OH']}")
    if data_dict.get("TEOS"):
        parts.append(f"TEOS•{data_dict['TEOS']}")
    return "; ".join(parts) + ";\n"

def load_data():
    data = []
    proh_flags = []
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                parsed, is_proh = parse_line(line)
                if parsed:
                    data.append(parsed)
                    proh_flags.append(is_proh)
    return data, proh_flags

def save_data(original_data_list, original_proh_flags_list):
    print(f"[DEBUG] Attempting to save to: {os.path.abspath(DATA_FILE)}")
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:    
            for i, item in enumerate(original_data_list):
                f.write(format_data_to_line(item, original_proh_flags_list[i]))
        print("[DEBUG] Data successfully written to file.")
    except Exception as e:
        print(f"[ERROR] Failed to save data: {e}")
        messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные в файл {DATA_FILE}.\nОшибка: {e}")

# --- Класс приложения ---

class DataApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Синтез наночастиц SiO2")
        self.root.geometry("1000x650")

        self.data = []
        self.proh_flags = []

        self.original_order_data = []
        self.original_order_proh_flags = []

        self.sort_column = None
        self.sort_reverse = False
        self.sort_hash_reverse = True

        # --- Настройка стилей для Treeview ---
        self.style = ttk.Style()
        self.style.configure("Treeview", rowheight=25)
        
        self.style.map("Treeview",
            background=[('selected', 'blue')],    
            foreground=[('selected', 'white')],
            fieldbackground=[('!selected', 'white')],
            font=[('selected', ('TkDefaultFont', 10, 'bold'))]
        )
        self.style.map("Treeview.Heading",
            foreground=[('active', 'black')],
            background=[('active', 'lightgray')]
        )
        
        # --- Создаем две основные секции ---
        self.main_pane = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        self.main_pane.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # --- Левая секция: Таблица и кнопки ---
        self.left_frame = ttk.Frame(self.main_pane, relief=tk.RAISED, borderwidth=1)
        self.main_pane.add(self.left_frame, weight=0)

        self.tree = ttk.Treeview(self.left_frame, columns=COLUMNS_DISPLAY, show="headings", selectmode='extended')
        
        # --- Настройка тегов для цветов фона в столбце '#' ---
        # Использование D_COLOR_RANGES для динамического создания тегов
        for color_info in D_COLOR_RANGES:
            tag_name = f"{color_info['color'].replace('#', '')}_background"
            self.tree.tag_configure(tag_name, background=color_info["color"])

        # Теги для текста
        self.tree.tag_configure("proh_row_text", foreground="blue", font=('TkDefaultFont', 10))
        self.tree.tag_configure("xxx_d_text", foreground="red", font=('TkDefaultFont', 10, 'bold'))

        column_widths = {
            "#": 40,
            "D, nm": 70,
            "EtOH, ml": 70,
            "H2O, ml": 70,
            "NH4OH, ml": 80,
            "TEOS, ml": 70
        }
        for col in COLUMNS_DISPLAY:
            if col == "#":    
                self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_hash_column(c))
            else:
                self.tree.heading(col, text=col, command=lambda c=col: self.sort_column_data(c))
            self.tree.column(col, width=column_widths.get(col, 60), anchor='center')
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.scrollbar = ttk.Scrollbar(self.left_frame, orient="vertical", command=self.tree.yview)
        self.scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=self.scrollbar.set)

        # --- Цветовая шкала ---
        self.color_scale_frame = ttk.LabelFrame(self.left_frame, text="D, nm Цветовая шкала")
        self.color_scale_frame.pack(fill=tk.X, padx=5, pady=(0, 5))

        # Создаем Canvas для отрисовки всех цветных блоков в одной строке
        self.color_canvas = tk.Canvas(self.color_scale_frame, height=30, bg="white", highlightthickness=0)
        self.color_canvas.pack(fill=tk.X, pady=2)

        # Привязываем событие изменения размера к функции отрисовки шкалы
        self.color_canvas.bind("<Configure>", self.draw_color_scale)

        self.button_frame = tk.Frame(self.left_frame)
        self.button_frame.pack(pady=10)

        self.add_button = tk.Button(self.button_frame, text="Добавить запись", command=self.add_record)
        self.add_button.pack(side=tk.LEFT, padx=5)

        self.delete_button = tk.Button(self.button_frame, text="Удалить запись", command=self.delete_selected_records)
        self.delete_button.pack(side=tk.LEFT, padx=5)
        
        self.calculate_avg_button = tk.Button(self.button_frame, text="Расчет среднего D", command=self.open_average_calculator)
        self.calculate_avg_button.pack(side=tk.LEFT, padx=5)

        self.exit_button = tk.Button(self.button_frame, text="Выйти", command=self.root.quit)
        self.exit_button.pack(side=tk.RIGHT, padx=5)

        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<<TreeviewSelect>>", self.update_graph) # Обновление графика при выборе строк

        self.entry_editor = None
        self.current_item = None
        self.current_column_id = None

        self.right_frame = ttk.Frame(self.main_pane, relief=tk.RAISED, borderwidth=1)
        self.main_pane.add(self.right_frame, weight=1)

        self.graph_control_frame = ttk.Frame(self.right_frame)
        self.graph_control_frame.pack(pady=10, padx=5)

        tk.Label(self.graph_control_frame, text="Параметр для X оси:").pack(side=tk.LEFT, padx=5)
        self.param_selector = ttk.Combobox(self.graph_control_frame, values=GRAPH_PARAMETERS, state="readonly")
        self.param_selector.set(GRAPH_PARAMETERS[3])
        self.param_selector.pack(side=tk.LEFT, padx=5)
        self.param_selector.bind("<<ComboboxSelected>>", self.update_graph)

        self.figure, self.ax = plt.subplots(figsize=(5, 4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.right_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.menubar = tk.Menu(root)
        root.config(menu=self.menubar)
        
        self.load_initial_data()    
        
        # Начальная сортировка и загрузка данных в Treeview
        self.sort_by_hash_column(COLUMNS_DISPLAY[0], update_reverse=False, force_reverse=True, reapply_sort=False)

        # Изначальное состояние графика - пустое с сообщением
        self.ax.clear()
        self.ax.text(0.5, 0.5, 'Выберите строки и выберите параметр для построения графика',    
                               horizontalalignment='center', verticalalignment='center',    
                               transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)
        self.canvas.draw()

    def draw_color_scale(self, event=None):
        """Отрисовывает цветовую шкалу на Canvas."""
        self.color_canvas.delete("all") # Очищаем Canvas перед перерисовкой
        canvas_width = self.color_canvas.winfo_width()
        segment_width = canvas_width / len(D_COLOR_RANGES)
        
        for i, color_info in enumerate(D_COLOR_RANGES):
            x1 = i * segment_width
            y1 = 0
            x2 = (i + 1) * segment_width
            y2 = self.color_canvas.winfo_height()

            # Draw color rectangle
            self.color_canvas.create_rectangle(x1, y1, x2, y2, fill=color_info["color"], outline="gray", width=0.5)
            
            # Add label text
            text_x = x1 + segment_width / 2
            text_y = y1 + y2 / 2
            self.color_canvas.create_text(text_x, text_y, text=color_info["label"], 
                                          font=('TkDefaultFont', 8), fill="black", anchor="center")

    def load_initial_data(self):
        """Загружает данные из файла при запуске приложения."""
        self.data, self.proh_flags = load_data()
        self.original_order_data = [item.copy() for item in self.data]    
        self.original_order_proh_flags = list(self.proh_flags)

    def load_data_to_tree(self):
        """Загружает данные в виджет Treeview."""
        self.tree.selection_remove(self.tree.selection()) # Снимаем выделение
        
        for item in self.tree.get_children():
            self.tree.delete(item)

        for i in range(len(self.data)):
            row_data_internal = self.data[i]
            is_proh = self.proh_flags[i]
            
            values = []
            for col_display in COLUMNS_DISPLAY:
                internal_key = DISPLAY_TO_INTERNAL_MAP.get(col_display, col_display)
                values.append(row_data_internal.get(internal_key, ""))
            
            tags = []
            if is_proh:
                tags.append('proh_row_text') 
            
            d_value_str = row_data_internal.get("D", "").strip().replace(',', '.')
            
            # Логика назначения тегов на основе D_COLOR_RANGES
            if d_value_str:
                if d_value_str.lower() == "xxx":
                    tags.append('xxx_d_text') 
                else:
                    try:
                        d_val = float(d_value_str)
                        for color_info in D_COLOR_RANGES:
                            # Проверяем, находится ли значение в текущем диапазоне
                            if color_info["range"][0] <= d_val < color_info["range"][1]:
                                tags.append(f"{color_info['color'].replace('#', '')}_background") 
                                break
                            # Отдельная проверка для верхней границы последнего диапазона, чтобы включить ее
                            if d_val == D_COLOR_RANGES[-1]["range"][1] and color_info == D_COLOR_RANGES[-1]:
                                tags.append(f"{color_info['color'].replace('#', '')}_background")
                                break
                    except ValueError:
                        pass # Если значение не число, тег цвета не применяется
            
            self.tree.insert("", "end", values=values, tags=tuple(tags))
        
        self.update_sort_indicators() # Обновляем индикаторы сортировки

    def on_tree_click(self, event):
        """Снимает выделение, если клик был не по строке."""
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            self.tree.selection_remove(self.tree.selection())

    def add_record(self):
        """Добавляет новую запись в данные и сохраняет файл."""
        new_hash = ''.join(random.choices(string.ascii_uppercase, k=3))
        new_record_data = {col: "XXX" for col in COLUMNS_INTERNAL}
        new_record_data[COLUMNS_INTERNAL[0]] = new_hash 
        self.original_order_data.append(new_record_data)
        self.original_order_proh_flags.append(False) 
        save_data(self.original_order_data, self.original_order_proh_flags)
        
        # Перезагружаем данные с учетом текущей сортировки
        if self.sort_column == "#":
            self.sort_by_hash_column("#", update_reverse=False, reapply_sort=False)    
        elif self.sort_column:
            self.sort_column_data(self.sort_column, reapply_sort=False)    
        else:
            self.sort_by_hash_column("#", update_reverse=False, force_reverse=True, reapply_sort=False)    
        self.update_graph() # Обновляем график

    def delete_selected_records(self):
        """Удаляет выбранные записи из таблицы и файла."""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Удаление", "Выберите одну или несколько записей для удаления.")
            return

        if not messagebox.askyesno("Подтверждение удаления",    
                                   f"Вы действительно хотите удалить {len(selected_items)} выбранных записей?"):
            return

        temp_original_data = []
        temp_original_proh_flags = []
        
        selected_hash_values = [self.tree.item(iid, 'values')[0] for iid in selected_items]

        # Создаем новые списки, исключая удаляемые элементы
        for i, original_row in enumerate(self.original_order_data):
            if original_row.get(COLUMNS_INTERNAL[0]) not in selected_hash_values:
                temp_original_data.append(original_row)
                temp_original_proh_flags.append(self.original_order_proh_flags[i])
        
        self.original_order_data = temp_original_data
        self.original_order_proh_flags = temp_original_proh_flags

        save_data(self.original_order_data, self.original_order_proh_flags)
        
        # Перезагружаем данные с учетом текущей сортировки
        if self.sort_column == "#":
            self.sort_by_hash_column("#", update_reverse=False, reapply_sort=False)
        elif self.sort_column:
            self.sort_column_data(self.sort_column, reapply_sort=False)
        else:
            self.sort_by_hash_column("#", update_reverse=False, force_reverse=True, reapply_sort=False)

        self.update_graph() # Обновляем график

    def on_double_click(self, event):
        """Обрабатывает двойной клик для редактирования ячейки."""
        print("[DEBUG] Double click detected.")
        if self.entry_editor:
            print("[DEBUG] Existing editor found, saving current edit.")
            self.save_edit()

        region = self.tree.identify_region(event.x, event.y)
        if region == "heading": # Не реагируем на двойной клик по заголовку
            print("[DEBUG] Click on heading, returning.")
            return

        column = self.tree.identify_column(event.x)
        self.current_column_id = int(column.replace("#", "")) - 1
        
        self.current_item = self.tree.identify_row(event.y)
        
        if not self.current_item: # Если нет выбранного элемента
            print("[DEBUG] No item selected, returning.")
            return

        current_value = self.tree.item(self.current_item, 'values')[self.current_column_id]
        print(f"[DEBUG] Editing item: {self.current_item}, column: {self.current_column_id}, current value: '{current_value}'")

        x, y, width, height = self.tree.bbox(self.current_item, column)
        
        if x is None: # Если элемент не виден (bbox вернул None)
            print("[DEBUG] Item not visible (x is None), returning.")
            return

        self.entry_editor = tk.Entry(self.tree, justify='center')
        self.entry_editor.insert(0, current_value)
        self.entry_editor.place(x=x, y=y, width=width, height=height)
        self.entry_editor.focus_set()

        self.entry_editor.bind("<Return>", self.save_edit)
        self.entry_editor.bind("<FocusOut>", self.save_edit)
        self.entry_editor.bind("<Button-3>", self.show_context_menu)

        print("[DEBUG] Entry editor created and bound.")

    def paste_to_entry(self, event=None):
        """Вставляет содержимое буфера обмена в активное поле ввода."""
        if not self.entry_editor:
            print("[DEBUG] paste_to_entry called, but no entry_editor active.")
            return "break"

        try:
            clipboard_content = self.root.clipboard_get()
            print(f"[DEBUG] Attempting to paste content: '{clipboard_content}'")
            self.entry_editor.delete(0, tk.END)
            self.entry_editor.insert(0, clipboard_content)
            print("[DEBUG] Paste successful.")
        except tk.TclError as e:
            print(f"[DEBUG] Clipboard is empty or inaccessible. Error: {e}")
            pass
        return "break"

    def show_context_menu(self, event):
        """Отображает контекстное меню для поля ввода."""
        print("[DEBUG] Right-click detected, showing context menu.")
        menu = tk.Menu(self.entry_editor, tearoff=0)
        menu.add_command(label="Вставить", command=self.paste_to_entry)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def save_edit(self, event=None):
        """Сохраняет отредактированное значение ячейки."""
        print("[DEBUG] save_edit called.")
        if not self.entry_editor:
            print("[DEBUG] No entry_editor active, returning from save_edit.")
            return

        new_value = self.entry_editor.get().strip()
        
        # Получаем хеш-значение редактируемой строки из Treeview
        hash_value_of_edited_row = self.tree.item(self.current_item, 'values')[0]
        print(f"[DEBUG] Saving edit for row with #: '{hash_value_of_edited_row}', new value: '{new_value}'")

        original_idx_to_update = -1
        # Находим соответствующую строку в исходных данных
        for i, original_row_data_internal in enumerate(self.original_order_data):
            if original_row_data_internal.get(COLUMNS_INTERNAL[0]) == hash_value_of_edited_row:
                original_idx_to_update = i
                break

        if original_idx_to_update != -1:
            col_name_display = COLUMNS_DISPLAY[self.current_column_id]
            col_name_internal = DISPLAY_TO_INTERNAL_MAP.get(col_name_display, col_name_display)
            print(f"[DEBUG] Found original index: {original_idx_to_update}, internal column: {col_name_internal}")
            
            # Специальная обработка для столбца EtOH (PrOH)
            if col_name_internal == "EtOH":
                if "proh" in new_value.lower():
                    self.original_order_proh_flags[original_idx_to_update] = True
                    numeric_val = new_value.replace("PrOH", "").replace("proh", "").strip()
                    self.original_order_data[original_idx_to_update][col_name_internal] = numeric_val if numeric_val else "0"
                else:
                    self.original_order_proh_flags[original_idx_to_update] = False
                    self.original_order_data[original_idx_to_update][col_name_internal] = new_value
            else:
                self.original_order_data[original_idx_to_update][col_name_internal] = new_value
            
            save_data(self.original_order_data, self.original_order_proh_flags)
            
            # Перезагружаем данные с учетом текущей сортировки
            if self.sort_column == "#":
                self.sort_by_hash_column("#", update_reverse=False, reapply_sort=False)    
            elif self.sort_column:
                self.sort_column_data(self.sort_column, reapply_sort=False)    
            else:
                self.sort_by_hash_column("#", update_reverse=False, force_reverse=True, reapply_sort=False)

            self.update_graph() # Обновляем график после сохранения
            
        else:
            print(f"[ERROR] Не удалось найти соответствующий элемент в self.original_order_data для обновления.")

        # Удаляем поле ввода после сохранения
        self.entry_editor.destroy()
        self.entry_editor = None
        self.current_item = None
        self.current_column_id = None
        print("[DEBUG] Editor destroyed.")

    def update_graph(self, event=None):
        """Обновляет график на основе выбранных строк и параметра."""
        selected_param_display = self.param_selector.get()
        if not selected_param_display:
            return

        selected_param_internal = DISPLAY_TO_INTERNAL_MAP.get(selected_param_display, selected_param_display)

        x_values = []
        y_values = []
        
        selected_tree_iids = self.tree.selection() # Получаем ID выбранных строк
        
        source_data = []
        if selected_tree_iids: # Если выбраны строки, берем данные только из них
            selected_hash_values_from_tree = [self.tree.item(iid, 'values')[0] for iid in selected_tree_iids]
            
            for row_data_internal in self.data:
                if row_data_internal.get(COLUMNS_INTERNAL[0]) in selected_hash_values_from_tree:
                    source_data.append(row_data_internal)
        # ВАЖНОЕ ИЗМЕНЕНИЕ: Если selected_tree_iids пуст, source_data останется пустым.
        # Это предотвращает построение графика по всем данным, если ничего не выбрано.

        plot_data = []
        for row_data_internal in source_data:
            try:
                d_val_str = row_data_internal.get("D", "").strip().replace(',', '.')
                if d_val_str.lower() == 'xxx' or not d_val_str: 
                    d_val = 0.0 # Используем 0.0 для 'XXX' или пустых D-значений на графике
                else:
                    d_val = float(d_val_str)

                x_val_str = row_data_internal.get(selected_param_internal, "").strip().replace(',', '.')
                if not x_val_str:
                    continue # Пропускаем строки без значения для выбранного X параметра
                x_val = float(x_val_str)
                
                plot_data.append({'x': x_val, 'y': d_val})
            except ValueError:
                # Пропускаем строки, где значения не могут быть преобразованы в число
                continue
            except KeyError:
                # Пропускаем строки, где отсутствует нужный параметр (хотя это должно быть обработано выше)
                continue

        plot_data.sort(key=lambda item: item['x']) # Сортируем данные для графика по оси X

        x_values = [item['x'] for item in plot_data]
        y_values = [item['y'] for item in plot_data]

        self.ax.clear() # Очищаем текущий график
        
        if x_values and y_values: # Если есть данные для построения
            self.ax.plot(x_values, y_values, 'o-')
            self.ax.set_xlabel(selected_param_display)
            self.ax.set_ylabel("D, nm")
            self.ax.set_title(f"Зависимость D от {selected_param_display}")
            self.ax.grid(True)
        else: # Если данных нет, показываем информационное сообщение
            self.ax.text(0.5, 0.5, 'Нет данных для построения графика\n(Выберите строки и выберите параметр)',    
                                    horizontalalignment='center', verticalalignment='center',    
                                    transform=self.ax.transAxes, fontsize=10, color='gray', wrap=True)

        self.figure.tight_layout() # Автоматическая настройка макета графика
        self.canvas.draw() # Перерисовываем Canvas

    def open_average_calculator(self):
        """Открывает новое окно для расчета среднего D и погрешности."""
        avg_window = tk.Toplevel(self.root)
        avg_window.title("Среднее D и погрешность")
        avg_window.transient(self.root) # Делает окно зависимым от основного
        avg_window.geometry("350x100") 
        avg_window.resizable(False, False) # Запрещаем изменение размера

        main_frame = ttk.Frame(avg_window, padding="5")
        main_frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(main_frame, text="Значения D (через пробел):").pack(pady=1, anchor='w', padx=20) 
        
        self.d_values_entry = tk.Entry(main_frame, width=40)
        self.d_values_entry.pack(pady=(1, 5), fill=tk.X, padx=20) 
        self.d_values_entry.bind("<KeyRelease>", self.calculate_average) # Расчет при вводе

        self.average_d_value = None    

        result_frame = tk.Frame(main_frame)
        result_frame.pack(pady=(5, 2), anchor='w') 

        self.copy_button = tk.Button(result_frame, text="Копировать", command=self.copy_average_d_to_clipboard)
        self.copy_button.pack(side=tk.LEFT, padx=(20, 5)) 
        self.copy_button.config(state=tk.DISABLED)

        self.result_label = tk.Label(result_frame, text="Среднее D: ? ± ?",    
                                     font=("Arial", 12, "bold"), fg="blue") 
        self.result_label.pack(side=tk.LEFT)
        
        self.calculate_average() # Начальный расчет при открытии окна

        # Центрирование всплывающего окна
        avg_window.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (avg_window.winfo_width() // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (avg_window.winfo_height() // 2)
        avg_window.geometry(f"+{x}+{y}")
        avg_window.grab_set() # Захват фокуса, пока окно открыто
        self.root.wait_window(avg_window) # Ждем закрытия окна

    def calculate_average(self, event=None):
        """Рассчитывает среднее значение D и стандартное отклонение."""
        input_string = self.d_values_entry.get().strip()
        
        self.average_d_value = None
        self.copy_button.config(state=tk.DISABLED)

        if not input_string:
            self.result_label.config(text="Среднее D: ? ± ?", fg="blue")
            return

        parts = input_string.split()
        values = []
        has_error = False

        for part in parts:
            try:
                val_str = part.strip().replace(',', '.')
                if val_str.lower() == 'xxx':
                    values.append(0.0) 
                    continue
                if not val_str:
                    continue
                val = float(val_str)
                values.append(val)
            except ValueError:
                has_error = True
                break
        
        if has_error:
            self.result_label.config(text="Среднее D: ? ± ?", fg="red")
            return
            
        if not values:
            self.result_label.config(text="Среднее D: ? ± ?", fg="blue")
            return

        try:
            average = np.mean(values)
            std_dev = np.std(values)
            self.average_d_value = average
            self.result_label.config(text=f"Среднее D: {average:.2f} ± {std_dev:.2f}", fg="green")
            self.copy_button.config(state=tk.NORMAL)
        except Exception:
            self.result_label.config(text="Среднее D: ? ± ?", fg="red")
            self.copy_button.config(state=tk.DISABLED)

    def copy_average_d_to_clipboard(self):
        """Копирует округленное среднее значение D в буфер обмена."""
        if self.average_d_value is not None:
            rounded_d = round(self.average_d_value)
            self.root.clipboard_clear()
            self.root.clipboard_append(str(int(rounded_d)))

    def update_sort_indicators(self):
        """Обновляет индикаторы сортировки (треугольники) в заголовках столбцов."""
        for col_display in COLUMNS_DISPLAY:
            current_text = self.tree.heading(col_display, "text")
            
            clean_text = current_text.replace(" ▲", "").replace(" ▼", "")

            if self.sort_column == col_display:
                if self.sort_column == "#":
                    if self.sort_hash_reverse:
                        self.tree.heading(col_display, text=f"{clean_text} ▼")
                    else:
                        self.tree.heading(col_display, text=f"{clean_text} ▲")
                else:
                    if self.sort_reverse:
                        self.tree.heading(col_display, text=f"{clean_text} ▼")
                    else:
                        self.tree.heading(col_display, text=f"{clean_text} ▲")
            else:
                self.tree.heading(col_display, text=clean_text)

    def sort_column_data(self, column_display_name, reapply_sort=True):    
        """Сортирует данные по выбранному столбцу."""
        self.sort_hash_reverse = False    

        if reapply_sort and self.sort_column == column_display_name:    
            self.sort_reverse = not self.sort_reverse
        elif reapply_sort:    
            self.sort_column = column_display_name
            self.sort_reverse = False

        def get_sort_value(data_row_internal):
            internal_key = DISPLAY_TO_INTERNAL_MAP.get(column_display_name, column_display_name)
            value_str = data_row_internal.get(internal_key, "").strip()

            if internal_key in ["D", "EtOH", "H2O", "NH4OH", "TEOS"]: 
                try:
                    return float(value_str.replace(',', '.'))
                except ValueError:
                    if value_str.lower() == 'xxx':
                        return 0.0 
                    else:
                        return float('-inf') 
            
            return value_str.lower() 

        combined_data = list(zip(self.original_order_data, self.original_order_proh_flags))
        
        combined_data.sort(key=lambda x: get_sort_value(x[0]), reverse=self.sort_reverse)
        
        self.data, self.proh_flags = zip(*combined_data)
        self.data = list(self.data)    
        self.proh_flags = list(self.proh_flags)    

        self.load_data_to_tree()
        self.update_graph()

    def sort_by_hash_column(self, column_display_name, update_reverse=True, force_reverse=False, reapply_sort=True):    
        """Сортирует данные по столбцу '#' (по оригинальному порядку или обратному)."""
        self.sort_column = column_display_name

        if reapply_sort:    
            if update_reverse:
                self.sort_hash_reverse = not self.sort_hash_reverse
            
            if force_reverse:
                self.sort_hash_reverse = True

        if self.sort_hash_reverse:
            self.data = [item.copy() for item in reversed(self.original_order_data)]
            self.proh_flags = list(reversed(self.original_order_proh_flags))
        else:
            self.data = [item.copy() for item in self.original_order_data]
            self.proh_flags = list(self.original_order_proh_flags)

        self.sort_reverse = self.sort_hash_reverse

        self.load_data_to_tree()
        self.update_graph()

# --- Запуск приложения ---
if __name__ == "__main__":
    root = tk.Tk()
    app = DataApp(root)
    root.mainloop()