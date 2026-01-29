import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import numpy as np


# Пользовательская панель инструментов для отключения показа координат курсора
class CustomToolbar(NavigationToolbar2Tk):
    def _mouse_move(self, event):
        # Переопределяем метод _mouse_move, чтобы он не передавал координаты в статусбар.
        pass

    def set_message(self, s):
        # Переопределяем метод set_message, чтобы он ничего не делал,
        # гарантируя, что никакие сообщения (включая координаты) не отображаются.
        pass


class HysteresisAnalyzer:
    def __init__(self, master):
        self.master = master
        master.title("Hysteresis Loop Analyzer")

        self.in_plane_data_raw = None
        self.out_of_plane_data_raw = None
        # Процессированные данные для отрисовки (могут быть нормированы и с вычтенным наклоном)
        self.in_plane_data_processed = None
        self.out_of_plane_data_processed = None
        
        # Данные с вычтенным наклоном, но НЕ нормированные, для расчетов Ms, Hc, Mr
        self.in_plane_data_slope_corrected = None
        self.out_of_plane_data_slope_corrected = None


        self.ms_in_plane_val = None
        self.hc_in_plane_val = None
        self.mr_in_plane_val = None
        self.ms_out_of_plane_val = None
        self.hc_out_of_plane_val = None
        self.mr_out_of_plane_val = None

        self.effective_anisotropy_keff = None
        self.effective_anisotropy_hk = None

        self.normalize_state = False

        self.in_plane_auto_slope_active = False
        self.out_of_plane_auto_slope_active = False
        self.auto_slope_global_toggle = False

        self.manual_slope_mode = False
        self.manual_slope_points = []
        self.manual_slope_clicked_figure = None
        self.manual_slope_markers = []

        self.in_plane_applied_slope = 0.0
        self.out_of_plane_applied_slope = 0.0

        self._cid_in_plane = None
        self._cid_out_of_plane = None

        # Переменные для стиля графика
        self.show_markers = tk.BooleanVar(value=False) # По умолчанию маркеры отключены
        self.line_color = tk.StringVar(value='black') # По умолчанию черный цвет
        self.line_width = tk.DoubleVar(value=1.5) # Начальная толщина линии

        # Переменная для выбора метода расчета анизотропии
        # 'Hk_method' или 'Area_method'
        self.anisotropy_method = tk.StringVar(value='Hk_method') 

        self.create_widgets()
        # Устанавливаем размер окна после создания виджетов, чтобы winfo_width/height работали корректно
        self.master.geometry("1230x850")
        # Центрирование окна
        self.center_window(master)

        self.update_plots()

    def center_window(self, master):
        master.update_idletasks()
        width = master.winfo_width()
        height = master.winfo_height()
        x = (master.winfo_screenwidth() // 2) - (width // 2)
        y = (master.winfo_screenheight() // 2) - (height // 2)
        master.geometry(f'+{x}+{y}') # Устанавливаем только позицию, размер уже установлен

    def create_widgets(self):
        main_frame = ttk.Frame(self.master, padding="5")
        main_frame.grid(row=0, column=0, sticky="nsew")
        self.master.grid_rowconfigure(0, weight=1)
        self.master.grid_columnconfigure(0, weight=1)

        plot_frame_in_plane = ttk.LabelFrame(main_frame, text="IP loop")
        plot_frame_in_plane.grid(row=0, column=0, padx=3, pady=3, sticky="nsew")
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        plot_frame_out_of_plane = ttk.LabelFrame(main_frame, text="OP loop")
        plot_frame_out_of_plane.grid(row=0, column=1, padx=3, pady=3, sticky="nsew")
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        self.fig_in_plane, self.ax_in_plane = plt.subplots(figsize=(4.5, 4.5), dpi=90) 
        self.canvas_in_plane = FigureCanvasTkAgg(self.fig_in_plane, master=plot_frame_in_plane)
        self.canvas_in_plane_widget = self.canvas_in_plane.get_tk_widget()
        self.canvas_in_plane_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        # Используем CustomToolbar
        self.toolbar_in_plane = CustomToolbar(self.canvas_in_plane, plot_frame_in_plane)
        self.toolbar_in_plane.update()
        self.canvas_in_plane_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.fig_out_of_plane, self.ax_out_of_plane = plt.subplots(figsize=(4.5, 4.5), dpi=90)
        self.canvas_out_of_plane = FigureCanvasTkAgg(self.fig_out_of_plane, master=plot_frame_out_of_plane)
        self.canvas_out_of_plane_widget = self.canvas_out_of_plane.get_tk_widget()
        self.canvas_out_of_plane_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        # Используем CustomToolbar
        self.toolbar_out_of_plane = CustomToolbar(self.canvas_out_of_plane, plot_frame_out_of_plane)
        self.toolbar_out_of_plane.update()
        self.canvas_out_of_plane_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        control_frame = ttk.LabelFrame(main_frame, text="Controls and Analysis", padding="5")
        control_frame.grid(row=1, column=0, columnspan=2, padx=3, pady=3, sticky="ew")
        
        # Разделяем control_frame на три логические колонки
        control_frame.grid_columnconfigure(0, weight=1) # Для кнопок загрузки/обработки
        control_frame.grid_columnconfigure(1, weight=1) # Для стиля графика
        control_frame.grid_columnconfigure(2, weight=2) # Для результатов анализа (позволяет ему занимать больше места)

        # --- Section: Data Loading and Basic Processing (Column 0) ---
        processing_controls_frame = ttk.Frame(control_frame)
        processing_controls_frame.grid(row=0, column=0, rowspan=3, pady=2, sticky="nw") # Размещаем все кнопки в одну колонку слева
        
        load_frame = ttk.Frame(processing_controls_frame)
        load_frame.pack(anchor="w", pady=2)
        self.load_in_plane_button = ttk.Button(load_frame, text="Load IP data", command=self.load_in_plane_data)
        self.load_in_plane_button.pack(side=tk.LEFT, padx=3)
        self.load_out_of_plane_button = ttk.Button(load_frame, text="Load OP data", command=self.load_out_of_plane_data)
        self.load_out_of_plane_button.pack(side=tk.LEFT, padx=3)

        process_button_frame = ttk.Frame(processing_controls_frame)
        process_button_frame.pack(anchor="w", pady=2)

        self.normalize_button = ttk.Button(process_button_frame, text="Normalize", command=self.toggle_normalization)
        self.normalize_button.pack(side=tk.LEFT, padx=3)
        self.normalize_indicator = ttk.Label(process_button_frame, text="Off", foreground="red", font=('TkDefaultFont', 8))
        self.normalize_indicator.pack(side=tk.LEFT, padx=1)

        self.subtract_slope_button = ttk.Button(process_button_frame, text="Auto subtraction", command=self.toggle_auto_subtraction_global)
        self.subtract_slope_button.pack(side=tk.LEFT, padx=3)
        self.slope_indicator = ttk.Label(process_button_frame, text="Off", foreground="red", font=('TkDefaultFont', 8))
        self.slope_indicator.pack(side=tk.LEFT, padx=1)

        self.manual_slope_button = ttk.Button(process_button_frame, text="Subtract manual", command=self.start_manual_slope_subtraction)
        self.manual_slope_button.pack(side=tk.LEFT, padx=3)
        self.manual_slope_indicator = ttk.Label(process_button_frame, text="Ready", foreground="black", font=('TkDefaultFont', 8))
        self.manual_slope_indicator.pack(side=tk.LEFT, padx=1)

        save_button_frame = ttk.Frame(processing_controls_frame)
        save_button_frame.pack(anchor="w", pady=2)
        self.save_in_plane_button = ttk.Button(save_button_frame, text="Save IP data (Processed)", command=lambda: self.save_processed_data(self.in_plane_data_processed, "IP"))
        self.save_in_plane_button.pack(side=tk.LEFT, padx=3)
        self.save_out_of_plane_button = ttk.Button(save_button_frame, text="Save OP data (Processed)", command=lambda: self.save_processed_data(self.out_of_plane_data_processed, "OP"))
        self.save_out_of_plane_button.pack(side=tk.LEFT, padx=3)

        # --- New Section: Plot Style Controls (Column 1) ---
        plot_style_frame = ttk.LabelFrame(control_frame, text="Plot Style", padding="5")
        plot_style_frame.grid(row=0, column=1, rowspan=3, padx=3, pady=3, sticky="nw")
        
        # Checkbox для маркеров
        ttk.Checkbutton(plot_style_frame, text="Show Markers", variable=self.show_markers, command=self.update_plots).pack(anchor="w", pady=2)

        # Выбор цвета
        color_frame = ttk.Frame(plot_style_frame)
        color_frame.pack(anchor="w", pady=2)
        ttk.Label(color_frame, text="Line Color:").pack(side=tk.LEFT)
        self.color_preview = tk.Canvas(color_frame, width=20, height=20, bg=self.line_color.get(), relief="sunken", borderwidth=1)
        self.color_preview.pack(side=tk.LEFT, padx=5)
        ttk.Button(color_frame, text="Choose Color", command=self.choose_line_color).pack(side=tk.LEFT)

        # Толщина линии
        width_frame = ttk.Frame(plot_style_frame)
        width_frame.pack(anchor="w", pady=2)
        ttk.Label(width_frame, text="Line Width:").pack(side=tk.LEFT)
        self.line_width_spinbox = ttk.Spinbox(width_frame, from_=0.5, to=5.0, increment=0.5, textvariable=self.line_width, command=self.update_plots, width=5)
        self.line_width_spinbox.pack(side=tk.LEFT, padx=5)


        # --- Analysis Results Section (Column 2) ---
        analysis_main_frame = ttk.LabelFrame(control_frame, text="Analysis Results", padding="5")
        analysis_main_frame.grid(row=0, column=2, rowspan=4, padx=3, pady=3, sticky="nsew", columnspan=1)
        analysis_main_frame.grid_columnconfigure(0, weight=1)
        analysis_main_frame.grid_columnconfigure(1, weight=1)

        # Радиокнопки для выбора метода расчета анизотропии
        anisotropy_method_frame = ttk.LabelFrame(analysis_main_frame, text="Anisotropy Calculation Method", padding="3")
        anisotropy_method_frame.grid(row=0, column=0, columnspan=2, padx=3, pady=3, sticky="ew")
        
        ttk.Radiobutton(anisotropy_method_frame, text="Hk Method", variable=self.anisotropy_method, value='Hk_method', command=self.update_plots).pack(anchor="w")
        ttk.Radiobutton(anisotropy_method_frame, text="Area Method", variable=self.anisotropy_method, value='Area_method', command=self.update_plots).pack(anchor="w")


        ip_analysis_frame = ttk.LabelFrame(analysis_main_frame, text="In-Plane", padding="3")
        ip_analysis_frame.grid(row=1, column=0, padx=3, pady=3, sticky="nsew")
        ip_analysis_frame.grid_columnconfigure(0, weight=1)

        self.ms_in_plane_label = ttk.Label(ip_analysis_frame, text="Ms: N/A", font=('TkDefaultFont', 9))
        self.hc_in_plane_label = ttk.Label(ip_analysis_frame, text="Hc: N/A", font=('TkDefaultFont', 9))
        self.mr_in_plane_label = ttk.Label(ip_analysis_frame, text="Mr: N/A", font=('TkDefaultFont', 9))
        self.mr_ms_in_plane_label = ttk.Label(ip_analysis_frame, text="Mr/Ms: N/A", font=('TkDefaultFont', 9))

        self.ms_in_plane_label.pack(anchor="w", padx=3, pady=1)
        self.hc_in_plane_label.pack(anchor="w", padx=3, pady=1)
        self.mr_in_plane_label.pack(anchor="w", padx=3, pady=1)
        self.mr_ms_in_plane_label.pack(anchor="w", padx=3, pady=1)

        op_analysis_frame = ttk.LabelFrame(analysis_main_frame, text="Out-of-Plane", padding="3")
        op_analysis_frame.grid(row=1, column=1, padx=3, pady=3, sticky="nsew")
        op_analysis_frame.grid_columnconfigure(0, weight=1)

        self.ms_out_of_plane_label = ttk.Label(op_analysis_frame, text="Ms: N/A", font=('TkDefaultFont', 9))
        self.hc_out_of_plane_label = ttk.Label(op_analysis_frame, text="Hc: N/A", font=('TkDefaultFont', 9))
        self.mr_out_of_plane_label = ttk.Label(op_analysis_frame, text="Mr: N/A", font=('TkDefaultFont', 9))
        self.mr_ms_out_of_plane_label = ttk.Label(op_analysis_frame, text="Mr/Ms: N/A", font=('TkDefaultFont', 9))

        self.ms_out_of_plane_label.pack(anchor="w", padx=3, pady=1)
        self.hc_out_of_plane_label.pack(anchor="w", padx=3, pady=1)
        self.mr_out_of_plane_label.pack(anchor="w", padx=3, pady=1)
        self.mr_ms_out_of_plane_label.pack(anchor="w", padx=3, pady=1)

        self.keff_label = ttk.Label(analysis_main_frame, text="K_eff: N/A", font=('TkDefaultFont', 9, 'bold'))
        self.keff_label.grid(row=2, column=0, columnspan=2, padx=3, pady=2, sticky="ew")

        self.hk_label = ttk.Label(analysis_main_frame, text="Hk: N/A", font=('TkDefaultFont', 9, 'bold'))
        self.hk_label.grid(row=3, column=0, columnspan=2, padx=3, pady=2, sticky="ew")


    def update_indicators(self):
        if self.normalize_state:
            self.normalize_indicator.config(text="On", foreground="green")
        else:
            self.normalize_indicator.config(text="Off", foreground="red")

        if self.auto_slope_global_toggle:
            self.slope_indicator.config(text="On", foreground="green")
        else:
            self.slope_indicator.config(text="Off", foreground="red")

        if self.manual_slope_mode:
            self.manual_slope_indicator.config(text="Click 2 points...", foreground="blue")
        else:
            self.manual_slope_indicator.config(text="Ready", foreground="black")

    def choose_line_color(self):
        color_code = colorchooser.askcolor(title="Choose line color", initialcolor=self.line_color.get())
        if color_code[1]: # color_code[1] contains the hex string
            self.line_color.set(color_code[1])
            self.color_preview.config(bg=color_code[1])
            self.update_plots()

    def load_data(self):
        """Загружает данные из файла через диалог выбора файла."""
        file_path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if not file_path:
            return None, None

        fields = []
        moments = []
        try:
            with open(file_path, 'r') as f:
                data_started = False
                for line in f:
                    if "***DATA***" in line:
                        data_started = True
                        continue
                    if data_started and line.strip() and not line.strip().startswith("Field(Oe)"):
                        parts = line.strip().split()
                        if len(parts) == 2:
                            fields.append(float(parts[0]))
                            moments.append(float(parts[1]))
            return np.array(fields), np.array(moments)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load data from {file_path}: {e}")
            return None, None

    def load_in_plane_data(self):
        self.in_plane_data_raw = self.load_data()
        self.in_plane_auto_slope_active = False
        self.in_plane_applied_slope = 0.0
        self.in_plane_data_processed = None
        self.in_plane_data_slope_corrected = None # Сброс скорректированных данных
        self.disconnect_manual_slope_listeners()
        self.manual_slope_mode = False
        self.update_plots()

    def load_out_of_plane_data(self):
        self.out_of_plane_data_raw = self.load_data()
        self.out_of_plane_auto_slope_active = False
        self.out_of_plane_applied_slope = 0.0
        self.out_of_plane_data_processed = None
        self.out_of_plane_data_slope_corrected = None # Сброс скорректированных данных
        self.disconnect_manual_slope_listeners()
        self.manual_slope_mode = False
        self.update_plots()

    def update_plots(self):
        self.clear_manual_slope_markers()
        self.apply_processing_to_data() # Здесь происходит вся обработка и сохранение в _processed и _slope_corrected

        marker_style = 'o' if self.show_markers.get() else ''
        line_color = self.line_color.get()
        line_width = self.line_width.get()

        # Для анализа данных используем данные, скорректированные по наклону, но НЕ нормированные
        self.plot_data(self.ax_in_plane, self.in_plane_data_processed, "IP loop", 'Field (Oe)', 'Moment', self.canvas_in_plane, marker_style, line_color, line_width)
        self.analyze_data(self.in_plane_data_slope_corrected, "in_plane") # Analyze using slope-corrected, non-normalized data

        self.plot_data(self.ax_out_of_plane, self.out_of_plane_data_processed, "OP loop", 'Field (Oe)', 'Moment', self.canvas_out_of_plane, marker_style, line_color, line_width)
        self.analyze_data(self.out_of_plane_data_slope_corrected, "out_of_plane") # Analyze using slope-corrected, non-normalized data

        # Вызываем соответствующий метод расчета анизотропии
        if self.anisotropy_method.get() == 'Hk_method':
            self.calculate_effective_anisotropy_hk_method(self.in_plane_data_slope_corrected, self.out_of_plane_data_slope_corrected)
        elif self.anisotropy_method.get() == 'Area_method':
            self.calculate_effective_anisotropy_area_method(self.in_plane_data_slope_corrected, self.out_of_plane_data_slope_corrected)

        self.update_indicators()

    def apply_processing_to_data(self):
        # Обработка In-Plane данных
        if self.in_plane_data_raw is not None and self.in_plane_data_raw[0] is not None:
            fields_ip_raw, moments_ip_raw = np.copy(self.in_plane_data_raw[0]), np.copy(self.in_plane_data_raw[1])
            
            subtracted_moments_ip = moments_ip_raw

            if self.in_plane_auto_slope_active:
                _, subtracted_moments_ip = self.subtract_slope_auto(fields_ip_raw, moments_ip_raw)
            elif self.in_plane_applied_slope != 0.0:
                subtracted_moments_ip = moments_ip_raw - (self.in_plane_applied_slope * fields_ip_raw)
            
            self.in_plane_data_slope_corrected = (fields_ip_raw, subtracted_moments_ip) # Сохраняем скорректированные, не нормированные данные

            if self.normalize_state:
                self.in_plane_data_processed = (fields_ip_raw, self.normalize_moment(subtracted_moments_ip))
            else:
                self.in_plane_data_processed = (fields_ip_raw, subtracted_moments_ip) # Для отрисовки
        else:
            self.in_plane_data_processed = None
            self.in_plane_data_slope_corrected = None

        # Обработка Out-of-Plane данных
        if self.out_of_plane_data_raw is not None and self.out_of_plane_data_raw[0] is not None:
            fields_oop_raw, moments_oop_raw = np.copy(self.out_of_plane_data_raw[0]), np.copy(self.out_of_plane_data_raw[1])

            subtracted_moments_oop = moments_oop_raw

            if self.out_of_plane_auto_slope_active:
                _, subtracted_moments_oop = self.subtract_slope_auto(fields_oop_raw, moments_oop_raw)
            elif self.out_of_plane_applied_slope != 0.0:
                subtracted_moments_oop = moments_oop_raw - (self.out_of_plane_applied_slope * fields_oop_raw)
            
            self.out_of_plane_data_slope_corrected = (fields_oop_raw, subtracted_moments_oop) # Сохраняем скорректированные, не нормированные данные

            if self.normalize_state:
                self.out_of_plane_data_processed = (fields_oop_raw, self.normalize_moment(subtracted_moments_oop))
            else:
                self.out_of_plane_data_processed = (fields_oop_raw, subtracted_moments_oop) # Для отрисовки
        else:
            self.out_of_plane_data_processed = None
            self.out_of_plane_data_slope_corrected = None

    def plot_data(self, ax, data, title, xlabel, ylabel_base, canvas, marker_style, line_color, line_width):
        ax.clear()
        if data is not None and data[0] is not None and len(data[0]) > 0:
            ax.plot(data[0], data[1], marker=marker_style, linestyle='-', markersize=2, color=line_color, linewidth=line_width)
            ax.set_title(title)
            ax.set_xlabel(xlabel)
            ylabel = "M/Ms" if self.normalize_state else ylabel_base + " (emu)"
            ax.set_ylabel(ylabel)
            ax.grid(True)
            ax.ticklabel_format(axis='y', style='sci', scilimits=(0,0))
        else:
            ax.text(0.5, 0.5, "No Data Loaded", horizontalalignment='center', verticalalignment='center', transform=ax.transAxes, fontsize=14, color='gray')
            ax.set_title(title)
            ax.set_xlabel(xlabel)
            ylabel = "M/Ms" if self.normalize_state else ylabel_base + " (emu)"
            ax.set_ylabel(ylabel)
            ax.grid(True)
            ax.ticklabel_format(axis='y', style='sci', scilimits=(0,0))
        canvas.draw_idle()

    def toggle_normalization(self):
        self.normalize_state = not self.normalize_state
        self.update_plots()

    def toggle_auto_subtraction_global(self):
        self.auto_slope_global_toggle = not self.auto_slope_global_toggle
        
        self.in_plane_auto_slope_active = self.auto_slope_global_toggle
        self.out_of_plane_auto_slope_active = self.auto_slope_global_toggle

        if self.auto_slope_global_toggle:
            self.in_plane_applied_slope = 0.0
            self.out_of_plane_applied_slope = 0.0
        
        self.manual_slope_mode = False
        self.disconnect_manual_slope_listeners()

        self.update_plots()

    def normalize_moment(self, moments):
        if len(moments) == 0:
            return moments
        ms = np.mean(np.abs(moments[np.argsort(np.abs(moments))[-min(5, len(moments)):]]))
        if ms == 0:
            return np.zeros_like(moments)
        return moments / ms

    def subtract_slope_auto(self, fields, moments):
        if len(fields) < 10:
             return fields, moments

        num_points = len(fields)
        points_for_fit = max(5, int(num_points * 0.05))

        sorted_indices = np.argsort(fields)
        fields_sorted = fields[sorted_indices]
        moments_sorted = moments[sorted_indices]

        pos_fields_fit = fields_sorted[-points_for_fit:]
        pos_moments_fit = moments_sorted[-points_for_fit:]

        neg_fields_fit = fields_sorted[:points_for_fit]
        neg_moments_fit = moments_sorted[:points_for_fit:]

        slope_pos = 0
        if len(pos_fields_fit) > 1:
            try:
                slope_pos, _ = np.polyfit(pos_fields_fit, pos_moments_fit, 1)
            except np.linalg.LinAlgError:
                slope_pos = 0

        slope_neg = 0
        if len(neg_fields_fit) > 1:
            try:
                slope_neg, _ = np.polyfit(neg_fields_fit, neg_moments_fit, 1)
            except np.linalg.LinAlgError:
                slope_neg = 0

        avg_slope = (slope_pos + slope_neg) / 2
        subtracted_moments = moments - (avg_slope * fields)
        return fields, subtracted_moments

    def start_manual_slope_subtraction(self):
        if self.in_plane_data_raw is None and self.out_of_plane_data_raw is None:
            messagebox.showwarning("No Data", "Please load data first to subtract manual slope.")
            return

        self.manual_slope_mode = True
        self.auto_slope_global_toggle = False

        self.update_indicators()

        self.disconnect_manual_slope_listeners()
        self._cid_in_plane = self.fig_in_plane.canvas.mpl_connect('button_press_event', self.on_manual_slope_click)
        self._cid_out_of_plane = self.fig_out_of_plane.canvas.mpl_connect('button_press_event', self.on_manual_slope_click)

        self.manual_slope_points = []
        self.manual_slope_clicked_figure = None
        self.clear_manual_slope_markers()

    def disconnect_manual_slope_listeners(self):
        if self._cid_in_plane:
            self.fig_in_plane.canvas.mpl_disconnect(self._cid_in_plane)
            self._cid_in_plane = None
        if self._cid_out_of_plane:
            self.fig_out_of_plane.canvas.mpl_disconnect(self._cid_out_of_plane)
            self._cid_out_of_plane = None

    def clear_manual_slope_markers(self):
        for marker in self.manual_slope_markers:
            if marker.axes:
                marker.remove()
        self.manual_slope_markers = []
        if self.canvas_in_plane: self.canvas_in_plane.draw_idle()
        if self.canvas_out_of_plane: self.canvas_out_of_plane.draw_idle()


    def on_manual_slope_click(self, event):
        if not self.manual_slope_mode:
            return

        if event.inaxes:
            x, y = event.xdata, event.ydata
            self.manual_slope_points.append((x, y))
            self.manual_slope_clicked_figure = event.canvas.figure

            current_ax = None
            if event.canvas.figure == self.fig_in_plane:
                current_ax = self.ax_in_plane
            elif event.canvas.figure == self.fig_out_of_plane:
                current_ax = self.ax_out_of_plane

            if current_ax:
                marker, = current_ax.plot(x, y, 'rx', markersize=10, mew=2)
                self.manual_slope_markers.append(marker)
                current_ax.figure.canvas.draw_idle()

            if len(self.manual_slope_points) == 2:
                self.disconnect_manual_slope_listeners()

                p1_x, p1_y = self.manual_slope_points[0]
                p2_x, p2_y = self.manual_slope_points[1]

                if p2_x == p1_x:
                    messagebox.showwarning("Error", "Cannot subtract slope: The two selected points have the same X-coordinate.")
                    self.manual_slope_mode = False
                    self.update_indicators()
                    self.clear_manual_slope_markers()
                    return

                manual_slope = (p2_y - p1_y) / (p2_x - p1_x)

                if self.manual_slope_clicked_figure == self.fig_in_plane:
                    self.in_plane_applied_slope = manual_slope
                    self.in_plane_auto_slope_active = False
                elif self.manual_slope_clicked_figure == self.fig_out_of_plane:
                    self.out_of_plane_applied_slope = manual_slope
                    self.out_of_plane_auto_slope_active = False
                else:
                    messagebox.showwarning("Manual Slope", "Could not determine which plot was clicked.")

                self.manual_slope_mode = False
                self.update_plots()
        else:
            messagebox.showwarning("Manual Slope", "Click inside the plot area to select points.")


    def analyze_data(self, data, data_type):
        # 'data' здесь - это уже slope_corrected, не нормированные данные.
        if data is None or data[0] is None or len(data[0]) == 0:
            if data_type == "in_plane":
                self.ms_in_plane_val = None
                self.hc_in_plane_val = None
                self.mr_in_plane_val = None
                self.ms_in_plane_label.config(text="Ms: N/A")
                self.hc_in_plane_label.config(text="Hc: N/A")
                self.mr_in_plane_label.config(text="Mr: N/A")
                self.mr_ms_in_plane_label.config(text="Mr/Ms: N/A")
            elif data_type == "out_of_plane":
                self.ms_out_of_plane_val = None
                self.hc_out_of_plane_val = None
                self.mr_out_of_plane_val = None
                self.ms_out_of_plane_label.config(text="Ms: N/A")
                self.hc_out_of_plane_label.config(text="Hc: N/A")
                self.mr_out_of_plane_label.config(text="Mr: N/A")
                self.mr_ms_out_of_plane_label.config(text="Mr/Ms: N/A")
            return

        fields, moments = data

        # Ms берется из скорректированных, но не нормированных данных
        ms = np.mean(np.abs(moments[np.argsort(np.abs(fields))[-min(5, len(fields)):]]))
        if ms == 0: # Предотвратить деление на ноль, если Ms по какой-то причине оказалась 0
            ms = 1e-12 # Маленькое положительное число для избежания деления на ноль, хотя это и означает проблему с данными

        hc = 0
        if np.min(moments) < 0 and np.max(moments) > 0:
            # Ищем пересечения с 0 для коэрцитивной силы на обоих ветвях петли
            # Проход от положительных полей к отрицательным (первая часть петли)
            idx_neg_to_pos = np.where(np.diff(np.sign(moments)))[0] # Ищем смену знака
            
            hc_values = []

            for idx in idx_neg_to_pos:
                if idx + 1 < len(moments):
                    m1, m2 = moments[idx], moments[idx+1]
                    h1, h2 = fields[idx], fields[idx+1]
                    if (m2 - m1) != 0:
                        hc_val = h1 - m1 * (h2 - h1) / (m2 - m1)
                        if abs(hc_val) < np.max(np.abs(fields)): # Проверка на разумность значения
                           hc_values.append(hc_val)

            if len(hc_values) > 0:
                hc = np.mean(np.abs(hc_values))
            else:
                hc = 0
        
        mr_values_at_zero = []
        if len(fields) > 1:
            zero_crossing_indices = np.where(np.diff(np.sign(fields)))[0]

            for idx in zero_crossing_indices:
                if idx + 1 < len(fields):
                    h1, h2 = fields[idx], fields[idx+1]
                    m1, m2 = moments[idx], moments[idx+1]

                    if h2 - h1 != 0:
                        mr_interpolated = m1 + (0 - h1) * (m2 - m1) / (h2 - h1)
                        mr_values_at_zero.append(mr_interpolated)
            
            if len(mr_values_at_zero) > 0:
                mr = np.mean(np.abs(mr_values_at_zero))
            else:
                # Если 0 поля нет, возьмем значение момента при ближайшем к 0 поле
                closest_zero_idx = np.argmin(np.abs(fields))
                mr = np.abs(moments[closest_zero_idx])

        else:
            mr = 0

        mr_ms_ratio = "N/A"
        if ms > 0:
            mr_ms_ratio = f"{mr / ms:.3f}"

        if data_type == "in_plane":
            self.ms_in_plane_val = ms
            self.hc_in_plane_val = hc
            self.mr_in_plane_val = mr
            self.ms_in_plane_label.config(text=f"Ms: {ms:.6f} emu")
            self.hc_in_plane_label.config(text=f"Hc: {hc:.2f} Oe")
            self.mr_in_plane_label.config(text=f"Mr: {mr:.6f} emu")
            self.mr_ms_in_plane_label.config(text=f"Mr/Ms: {mr_ms_ratio}")
        elif data_type == "out_of_plane":
            self.ms_out_of_plane_val = ms
            self.hc_out_of_plane_val = hc
            self.mr_out_of_plane_val = mr
            self.ms_out_of_plane_label.config(text=f"Ms: {ms:.6f} emu")
            self.hc_out_of_plane_label.config(text=f"Hc: {hc:.2f} Oe")
            self.mr_out_of_plane_label.config(text=f"Mr: {mr:.6f} emu")
            self.mr_ms_out_of_plane_label.config(text=f"Mr/Ms: {mr_ms_ratio}")

    def calculate_effective_anisotropy_hk_method(self, in_plane_data, out_of_plane_data):
        self.effective_anisotropy_keff = None
        self.effective_anisotropy_hk = None

        if in_plane_data is None or out_of_plane_data is None:
            self.keff_label.config(text="K_eff: Load both loops to calculate (Hk Method).")
            self.hk_label.config(text="Hk: Load both loops to calculate (Hk Method).")
            print("DEBUG (Hk Method): Data not loaded for both IP and OP.")
            return

        # Ms для Hk метода берется из OP петли (скорректированной по наклону)
        ms_for_keff = self.ms_out_of_plane_val
        
        if ms_for_keff is None or ms_for_keff <= 0:
            self.keff_label.config(text="K_eff: Cannot determine Ms (OP) for K_eff calculation (Hk Method).")
            self.hk_label.config(text="Hk: Cannot determine Ms (OP) for K_eff calculation (Hk Method).")
            print(f"DEBUG (Hk Method): Ms_OP is problematic: {ms_for_keff}")
            return

        oop_fields, oop_moments = out_of_plane_data[0], out_of_plane_data[1]

        # Для Hk метода нам нужен участок петли по твердой оси от 0 до насыщения.
        # Обычно это положительная часть поля.
        positive_fields_oop = oop_fields[oop_fields >= 0]
        positive_moments_oop = oop_moments[oop_fields >= 0]

        if len(positive_fields_oop) < 2:
            self.keff_label.config(text="K_eff: Insufficient positive field data for OoP (Hk Method).")
            self.hk_label.config(text="Hk: Insufficient positive field data for OoP (Hk Method).")
            print("DEBUG (Hk Method): No positive field data for OoP.")
            return

        sort_indices = np.argsort(positive_fields_oop)
        positive_fields_oop_sorted = positive_fields_oop[sort_indices]
        positive_moments_oop_sorted = positive_moments_oop[sort_indices]

        # Hk - это поле, при котором намагниченность по твердой оси достигает Ms.
        # Или, более точно, поле насыщения по твердой оси.
        # Часто берут точку, где M достигает 90-95% от Ms.
        # Мы ищем поле, где момент становится близок к Ms.

        # Ищем Hk как поле, где петля по твердой оси достигает ~90-95% от Ms_for_keff
        # (или просто Ms, если она уже нормирована).
        # Предполагается, что `ms_for_keff` - это абсолютная величина намагниченности насыщения.
        target_moment_for_hk = 0.95 * ms_for_keff # 95% от Ms

        Hk = 0
        # Найдем индексы, где момент становится больше или равен target_moment_for_hk
        idx_above_target = np.where(positive_moments_oop_sorted >= target_moment_for_hk)[0]
        
        if len(idx_above_target) > 0:
            idx = idx_above_target[0] # Берем первый такой индекс
            if idx > 0:
                # Интерполируем Hk
                h1, h2 = positive_fields_oop_sorted[idx-1], positive_fields_oop_sorted[idx]
                m1, m2 = positive_moments_oop_sorted[idx-1], positive_moments_oop_sorted[idx]
                
                if (m2 - m1) != 0:
                    Hk = h1 + (target_moment_for_hk - m1) * (h2 - h1) / (m2 - m1)
                else: # Если моменты одинаковы, берем меньшее поле
                    Hk = h1
            else: # Если первая точка уже выше или равна target_moment_for_hk
                Hk = positive_fields_oop_sorted[0]
        else:
            # Если петля не достигает target_moment_for_hk, берем максимальное поле как Hk
            Hk = np.max(positive_fields_oop_sorted) if len(positive_fields_oop_sorted) > 0 else 0
            # Если Hk оказался очень близким к 0 (например, из-за плохих данных),
            # или если Ms_for_keff очень мала, а петля не насыщается,
            # то Hk может быть неинформативным.
            if Hk < 1e-6: # Добавим порог для Hk, чтобы избежать деления на ноль или бессмысленных значений
                 Hk = 0

        if Hk > 0 and ms_for_keff > 0:
            self.effective_anisotropy_keff = 0.5 * ms_for_keff * Hk
            self.effective_anisotropy_hk = Hk
            self.keff_label.config(text=f"K_eff: {self.effective_anisotropy_keff:.6f} erg/emu (Hk Method)")
            self.hk_label.config(text=f"Hk: {self.effective_anisotropy_hk:.2f} Oe (Hk Method)")
            print(f"DEBUG (Hk Method): Calculated K_eff: {self.effective_anisotropy_keff}, Hk: {self.effective_anisotropy_hk}")
        else:
            self.keff_label.config(text="K_eff: Hk Method: Calculation requires saturated hard axis or valid Ms/Hk.")
            self.hk_label.config(text="Hk: Hk Method: Calculation requires saturated hard axis or valid Ms/Hk.")
            print(f"DEBUG (Hk Method): Hk or Ms_for_keff is not valid (Hk={Hk}, Ms_for_keff={ms_for_keff}).")

    def calculate_effective_anisotropy_area_method(self, in_plane_data_sc, out_of_plane_data_sc):
        # 'data_sc' означает slope-corrected, не нормированные данные
        self.effective_anisotropy_keff = None
        self.effective_anisotropy_hk = "N/A (Area Method)" # Hk не рассчитывается этим методом

        self.hk_label.config(text=self.effective_anisotropy_hk) # Обновляем сразу

        if in_plane_data_sc is None or out_of_plane_data_sc is None:
            self.keff_label.config(text="K_eff: Load both loops to calculate (Area Method).")
            print("DEBUG (Area Method): Data not loaded for both IP and OP.")
            return

        # Ms для нормализации площади берется из OP петли (скорректированной по наклону)
        ms_for_keff_area = self.ms_out_of_plane_val
        
        if ms_for_keff_area is None or ms_for_keff_area <= 0:
            self.keff_label.config(text="K_eff: Cannot determine Ms (OP) for Area Method.")
            print(f"DEBUG (Area Method): Ms_OP is problematic: {ms_for_keff_area}")
            return

        fields_ip, moments_ip = in_plane_data_sc
        fields_oop, moments_oop = out_of_plane_data_sc

        # Для расчета площади нам нужны кривые, которые идут от H=0 до насыщения.
        # Обычно это положительная ветвь петли.
        
        # IP Data (Easy Axis):
        # Сортируем и выбираем только положительную часть поля
        ip_positive_indices = np.where(fields_ip >= 0)[0]
        if len(ip_positive_indices) < 2:
            self.keff_label.config(text="K_eff: Insufficient positive field data in IP for Area Method.")
            print("DEBUG (Area Method): Insufficient positive field data in IP.")
            return

        ip_positive_fields = fields_ip[ip_positive_indices]
        ip_positive_moments = moments_ip[ip_positive_indices]
        ip_sort_indices = np.argsort(ip_positive_fields)
        ip_positive_fields_sorted = ip_positive_fields[ip_sort_indices]
        ip_positive_moments_sorted = ip_positive_moments[ip_sort_indices]
        
        # OP Data (Hard Axis):
        # Сортируем и выбираем только положительную часть поля
        oop_positive_indices = np.where(fields_oop >= 0)[0]
        if len(oop_positive_indices) < 2:
            self.keff_label.config(text="K_eff: Insufficient positive field data in OP for Area Method.")
            print("DEBUG (Area Method): Insufficient positive field data in OP.")
            return

        oop_positive_fields = fields_oop[oop_positive_indices]
        oop_positive_moments = moments_oop[oop_positive_indices]
        oop_sort_indices = np.argsort(oop_positive_fields)
        oop_positive_fields_sorted = oop_positive_fields[oop_sort_indices]
        oop_positive_moments_sorted = oop_positive_moments[oop_sort_indices]

        # Определяем общий диапазон полей для интерполяции
        min_h_common = max(np.min(ip_positive_fields_sorted), np.min(oop_positive_fields_sorted))
        max_h_common = min(np.max(ip_positive_fields_sorted), np.max(oop_positive_fields_sorted))
        
        print(f"DEBUG (Area Method): IP positive fields range: [{np.min(ip_positive_fields_sorted):.2f}, {np.max(ip_positive_fields_sorted):.2f}]")
        print(f"DEBUG (Area Method): OP positive fields range: [{np.min(oop_positive_fields_sorted):.2f}, {np.max(oop_positive_fields_sorted):.2f}]")
        print(f"DEBUG (Area Method): Common field range: [{min_h_common:.2f}, {max_h_common:.2f}]")


        if max_h_common <= min_h_common: # Нет перекрытия или только одна точка
             self.keff_label.config(text="K_eff: Field ranges do not overlap for Area Method. Ensure loops cover similar positive field range.")
             print("DEBUG (Area Method): Field ranges do not overlap.")
             return

        # Используем достаточно мелкую сетку для интерполяции
        common_fields = np.linspace(min_h_common, max_h_common, 500) # 500 точек для хорошей интерполяции

        # Интерполируем моменты на общую сетку полей
        ip_moments_interp = np.interp(common_fields, ip_positive_fields_sorted, ip_positive_moments_sorted)
        oop_moments_interp = np.interp(common_fields, oop_positive_fields_sorted, oop_positive_moments_sorted)

        # Площадь - это интеграл (M_easy_axis - M_hard_axis) dH
        # Предполагается, что In-Plane - это легкая ось (easy axis), Out-of-Plane - твердая ось (hard axis).
        # В этом случае энергия анизотропии K_eff = Интеграл (M_IP - M_OP) dH.
        # Если моменты в emu, а поле в Oe, то площадь будет в erg.
        
        # Интегрируем численно (метод трапеций)
        area = np.trapz(ip_moments_interp - oop_moments_interp, common_fields)

        # Чтобы получить K_eff в единицах "энергия на единицу момента" (erg/emu),
        # аналогично Hk методу (0.5 * Ms * Hk), где Ms в emu.
        # K_eff_area = Area / Ms_for_keff_area
        # Это дает K_eff в erg/emu, как и Hk метод, что позволяет сравнивать.
        
        # Важно: Area может быть отрицательной, если IP петля ниже OP петли (что указывает на то, что
        # выбранные оси IP/OP не соответствуют легкой/трудной оси, или если намагниченность OP выше IP).
        # Константа анизотропии обычно положительна, поэтому берем абсолютное значение площади.
        
        self.effective_anisotropy_keff = abs(area) / ms_for_keff_area
        self.keff_label.config(text=f"K_eff: {self.effective_anisotropy_keff:.6f} erg/emu (Area Method)")
        print(f"DEBUG (Area Method): Calculated Area: {area:.6f} erg, Ms_for_keff_area: {ms_for_keff_area:.6f} emu, K_eff: {self.effective_anisotropy_keff:.6f} erg/emu")


    def save_processed_data(self, data, data_type):
        if data is None or data[0] is None or len(data[0]) == 0:
            messagebox.showwarning("No Data", f"No processed {data_type} data available to save.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not file_path:
            return

        fields, moments = data
        try:
            with open(file_path, 'w') as f:
                f.write("Field(Oe)\tMoment(emu)\n")
                for field, moment in zip(fields, moments):
                    f.write(f"{field}\t{moment}\n")
            messagebox.showinfo("Success", f"Processed {data_type} data saved to {file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save processed {data_type} data: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = HysteresisAnalyzer(root)
    root.mainloop()