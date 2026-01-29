import sys
import numpy as np
import sounddevice as sd
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QSizePolicy, QMessageBox
)
from PyQt5.QtGui import QPainter, QColor, QPen
from PyQt5.QtCore import Qt, QSize, QPointF, QRect

# --- КОНСТАНТЫ И НАСТРОЙКИ ---
SAMPLE_RATE = 44100  # Частота дискретизации
WAVE_POINTS = 256    # Количество точек в одном цикле формы волны
DEFAULT_AMPLITUDE = 0.9 # Громкость

# Параметры Piano Roll
BPM = 120.0
BEATS_PER_BAR = 4
NOTE_HEIGHT = 20    # Высота одной ноты/клавиши в пикселях
TOTAL_BARS = 8      # Увеличим до 8 тактов
NOTE_DURATION_16TH = (60.0 / BPM) * 0.25 # Базовая длительность: шестнадцатая нота (0.125 сек при 120 BPM)
NOTE_BASE_FREQ = 440.0 # Базовая частота для расчета
START_MIDI = 60     # MIDI-номер C4
NUM_NOTES = 12      # Одна октава (C4-B4)

# Маппинг MIDI-номеров на частоты
def midi_to_freq(midi_note):
    """Конвертирует MIDI-номер в частоту (Гц)."""
    return NOTE_BASE_FREQ * (2**((midi_note - 69) / 12.0))

# --- ЧАСТЬ 1: WAVEFORM EDITOR (Без изменений) ---

class WaveformEditor(QWidget):
    """Виджет для рисования пользователем одного цикла формы волны."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.points = np.zeros(WAVE_POINTS)
        self.drawing = False
        self.setMinimumSize(400, 150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def sizeHint(self): return QSize(400, 150)

    def get_waveform(self):
        """Возвращает нормализованный массив формы волны (от -1.0 до 1.0)."""
        max_val = np.max(np.abs(self.points))
        if max_val < 0.001: 
            return np.zeros(WAVE_POINTS)
        return self.points / max_val

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drawing = True
            self.update_point(event.pos())
        elif event.button() == Qt.RightButton:
            self.points.fill(0)
            self.update()

    def mouseMoveEvent(self, event):
        if self.drawing:
            self.update_point(event.pos())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drawing = False

    def update_point(self, pos):
        width = self.width()
        height = self.height()
        index = int(pos.x() * WAVE_POINTS / width)
        value = 1.0 - 2.0 * (pos.y() / height)
        if 0 <= index < WAVE_POINTS:
            self.points[index] = value
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        width = self.width()
        height = self.height()
        center_y = height / 2

        painter.fillRect(self.rect(), QColor(30, 30, 30))
        painter.setPen(QPen(QColor(60, 60, 60), 1))
        painter.drawLine(0, int(center_y), width, int(center_y))

        painter.setPen(QPen(QColor(0, 255, 0), 2))
        waveform = self.points 
        if len(waveform) > 1:
            for i in range(len(waveform) - 1):
                x1 = int(i * width / WAVE_POINTS)
                x2 = int((i + 1) * width / WAVE_POINTS)
                y1 = int(center_y - (waveform[i] * center_y))
                y2 = int(center_y - (waveform[i+1] * center_y))
                painter.drawLine(x1, y1, x2, y2)

# --- ЧАСТЬ 2: PIANO ROLL EDITOR ---

class PianoRollEditor(QWidget):
    """Виджет для визуального редактирования мелодии."""
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # --- МЕЛОДИЯ ПО УМОЛЧАНИЮ (Бетховен - К Элизе, фрагмент) ---
        # MIDI-ноты: E5, D#5, E5, D#5, E5, B4, D5, C5, A4 (69 - A4)
        
        T16 = NOTE_DURATION_16TH # Длительность одной шестнадцатой
        
        # NOTE: Ноты E5(76), D#5(75), D5(74), C5(72) выходят за пределы START_MIDI=60 + NUM_NOTES=12
        # Мы оставляем их, чтобы показать воспроизведение более высоких частот.
        
        default_notes = [
            # Нота (MIDI), Время_начала (сек), Длительность (сек)
            # Такт 1
            (76, 0 * T16, T16),  (75, 1 * T16, T16),  (76, 2 * T16, T16),  (75, 3 * T16, T16),
            (76, 4 * T16, T16),  (71, 5 * T16, T16),  (74, 6 * T16, T16),  (72, 7 * T16, T16),
            (69, 8 * T16, 4 * T16), # A4 (четвертная нота)
            (60, 12 * T16, T16), (60, 13 * T16, T16), (60, 14 * T16, T16), (60, 15 * T16, T16), # Арпеджио
            
            # Такт 2 (немного упростим, чтобы не усложнять код)
            (64, 16 * T16, 4 * T16), # E4 (четвертная нота)
            (67, 20 * T16, 4 * T16), # G4
            (71, 24 * T16, 4 * T16), # B4
            (69, 28 * T16, 4 * T16), # A4 (заканчиваем такт)
            
            # Такт 3 (повтор начала)
            (76, 32 * T16, T16),  (75, 33 * T16, T16),  (76, 34 * T16, T16),  (75, 35 * T16, T16),
            (76, 36 * T16, T16),  (71, 37 * T16, T16),  (74, 38 * T16, T16),  (72, 39 * T16, T16),
            (69, 40 * T16, 4 * T16), # A4 (четвертная нота)
            (60, 44 * T16, T16), (60, 45 * T16, T16), (60, 46 * T16, T16), (60, 47 * T16, T16),
        ]
        
        self.notes = default_notes
        self.setMinimumHeight(NUM_NOTES * NOTE_HEIGHT)
        self.note_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        
        self.play_head_time = 0.0
        self.is_playing = False
        
    def get_notes(self):
        return self.notes
    
    def set_playing(self, is_playing, current_time=0.0):
        self.is_playing = is_playing
        self.play_head_time = current_time
        self.update() 

    def update_play_head(self, time):
        self.play_head_time = time
        self.update()
        
    def total_time(self):
        """Общая длительность Piano Roll в секундах."""
        return (60.0 / BPM) * BEATS_PER_BAR * TOTAL_BARS

    def time_to_x(self, time):
        return int(time * self.width() / self.total_time())

    def y_to_midi(self, y_coord):
        note_index = NUM_NOTES - 1 - (y_coord // NOTE_HEIGHT)
        return START_MIDI + note_index

    def paintEvent(self, event):
        painter = QPainter(self)
        width = self.width()
        height = self.height()
        
        # 1. Сетка нот
        for i in range(NUM_NOTES):
            midi = START_MIDI + NUM_NOTES - 1 - i
            note_name = self.note_names[midi % 12]
            y_pos = i * NOTE_HEIGHT
            
            if "#" in note_name: 
                painter.fillRect(0, y_pos, width, NOTE_HEIGHT, QColor(40, 40, 40))
            else: 
                painter.fillRect(0, y_pos, width, NOTE_HEIGHT, QColor(55, 55, 55))
            
            painter.setPen(QPen(QColor(80, 80, 80), 1))
            painter.drawLine(0, y_pos, width, y_pos)
            painter.setPen(QPen(QColor(180, 180, 180)))
            painter.drawText(QRect(5, y_pos, 40, NOTE_HEIGHT), Qt.AlignLeft | Qt.AlignVCenter, note_name)
            
        # 2. Временная сетка (такты и доли)
        bar_time = (60.0 / BPM) * BEATS_PER_BAR
        for bar in range(TOTAL_BARS):
            bar_x = self.time_to_x(bar * bar_time)
            painter.setPen(QPen(QColor(150, 150, 150), 2))
            painter.drawLine(bar_x, 0, bar_x, height)
            for beat in range(1, BEATS_PER_BAR):
                beat_x = self.time_to_x(bar * bar_time + beat * (bar_time / BEATS_PER_BAR))
                painter.setPen(QPen(QColor(100, 100, 100), 1))
                painter.drawLine(beat_x, 0, beat_x, height)

        # 3. Отрисовка нот
        for note in self.notes:
            midi_note, start_time, duration = note
            
            # Расчет y-координаты. Если нота выходит за пределы, y_index будет отрицательным/слишком большим
            y_index = NUM_NOTES - 1 - (midi_note - START_MIDI)
            y_pos = y_index * NOTE_HEIGHT
            
            start_x = self.time_to_x(start_time)
            end_x = self.time_to_x(start_time + duration)
            
            # Рисуем ноты, даже если они за пределами видимой области (для отладки)
            if 0 <= y_index < NUM_NOTES:
                note_rect = QRect(start_x + 1, y_pos + 1, end_x - start_x - 1, NOTE_HEIGHT - 1)
                
                painter.fillRect(note_rect, QColor(50, 150, 255)) 
                painter.setPen(QPen(QColor(200, 200, 255), 1))
                painter.drawRect(note_rect)
            
        # 4. Ползунок воспроизведения
        if self.is_playing:
            play_head_x = self.time_to_x(self.play_head_time)
            painter.setPen(QPen(QColor(255, 50, 50), 3)) 
            painter.drawLine(play_head_x, 0, play_head_x, height)


    def mousePressEvent(self, event):
        if self.is_playing: return

        x = event.x()
        y = event.y()
        
        midi_note = self.y_to_midi(y)
        if not (START_MIDI <= midi_note < START_MIDI + NUM_NOTES):
            return

        # Квантизация: привязываем ноту к ближайшей ШЕСТНАДЦАТОЙ доле
        total_time = self.total_time()
        clicked_time = x * total_time / self.width()
        
        # Квантование по T16
        quantized_time = round(clicked_time / NOTE_DURATION_16TH) * NOTE_DURATION_16TH
        
        new_note = (midi_note, quantized_time, NOTE_DURATION_16TH)

        if event.button() == Qt.LeftButton:
            note_to_remove = None
            for i, note in enumerate(self.notes):
                n_midi, n_start, n_dur = note
                # Проверка: нота того же MIDI, начинается в то же квантованное время и имеет ту же длительность
                if n_midi == midi_note and n_start == quantized_time and n_dur == NOTE_DURATION_16TH:
                    note_to_remove = i
                    break
            
            if note_to_remove is not None:
                self.notes.pop(note_to_remove)
            else:
                 self.notes.append(new_note)
            
            self.notes.sort(key=lambda x: x[1]) 
            self.update() 

# --- ЧАСТЬ 3: SYNTHESIZER (Аудио-движок, без изменений, использует note list) ---

class Synthesizer:
    def __init__(self, waveform_editor: WaveformEditor, piano_roll: PianoRollEditor):
        self.waveform_editor = waveform_editor
        self.piano_roll = piano_roll
        self.stream = None
        
        self.phase = 0.0
        self.waveform = np.zeros(WAVE_POINTS)
        self.waveform_len = WAVE_POINTS
        self.current_time = 0.0

        self._print_devices() 

    def _print_devices(self):
        print("-" * 50)
        print("Доступные аудиоустройства (Output):")
        devices = sd.query_devices()
        output_devices = [d for d in devices if d['max_output_channels'] > 0]
        for i, d in enumerate(output_devices):
            is_default = " (DEFAULT)" if d.get('hostApi') and sd.default.device and d['index'] == sd.default.device[1] else ""
            print(f"  [{d['index']}] {d['name']} {is_default}")
        print("-" * 50)
    
    def callback(self, outdata, frames, time, status):
        if status:
            print(f"Sounddevice Status: {status}")
            
        self.waveform = self.waveform_editor.get_waveform()
        self.waveform_len = len(self.waveform)
        outdata.fill(0)
        
        if np.all(self.waveform == 0):
            return

        buffer_time = frames / SAMPLE_RATE
        
        for i in range(frames):
            
            sample_time = self.current_time + (i / SAMPLE_RATE)
            current_frequency = 0.0
            
            # Поиск активной ноты
            for midi_note, start_time, duration in self.piano_roll.get_notes():
                if start_time <= sample_time < (start_time + duration):
                    current_frequency = midi_to_freq(midi_note)
                    break
            
            # Генерация одной точки осциллятора (Wavetable Synthesis)
            if current_frequency > 0.0:
                phase_step = current_frequency * self.waveform_len / SAMPLE_RATE
                
                index_int = int(self.phase)
                index_frac = self.phase - index_int
                
                # Линейная интерполяция
                value = (1 - index_frac) * self.waveform[index_int % self.waveform_len] + \
                         index_frac * self.waveform[(index_int + 1) % self.waveform_len]
                         
                outdata[i, 0] = value * DEFAULT_AMPLITUDE
                
                self.phase = (self.phase + phase_step) % self.waveform_len
            
            else:
                outdata[i, 0] = 0.0

        self.current_time += buffer_time
        
        # Циклическое воспроизведение (Loop)
        if self.current_time >= self.piano_roll.total_time():
            self.current_time = 0.0
            
        self.piano_roll.update_play_head(self.current_time)


    def start_stream(self):
        try:
            self.waveform = self.waveform_editor.get_waveform()
            self.waveform_len = len(self.waveform)
            self.phase = 0.0
            self.current_time = 0.0
            self.piano_roll.set_playing(True, 0.0)

            if self.stream is None:
                self.stream = sd.OutputStream(
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    callback=self.callback
                )
            
            self.stream.start()
            print(f">>> Аудиопоток ЗАПУЩЕН. BPM: {BPM}")
        except Exception as e:
            QMessageBox.critical(None, "Ошибка Аудио", 
                                 f"Не удалось запустить аудиопоток: {e}")
            self.stream = None
            self.piano_roll.set_playing(False)


    def stop_stream(self):
        if self.stream and self.stream.active:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            self.piano_roll.set_playing(False)
            print(">>> Аудиопоток ОСТАНОВЛЕН.")

# --- ЧАСТЬ 4: ГЛАВНОЕ ОКНО PYQT5 ---

class MainSynthesizerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Python Synthesizer (PyQt5 + Sounddevice)")
        self.setGeometry(100, 100, 1000, 700)
        
        self.is_playing = False

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # 1. Инициализация виджетов
        self.waveform_editor = WaveformEditor()
        self.piano_roll_editor = PianoRollEditor()
        self.synthesizer = Synthesizer(self.waveform_editor, self.piano_roll_editor)
        
        # 2. Секция Редактора Формы Сигнала
        waveform_label = QLabel("Редактор формы сигнала (ЛКМ - рисовать, ПКМ - очистить)")
        waveform_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(waveform_label)
        main_layout.addWidget(self.waveform_editor)
        
        # 3. Элементы управления
        control_layout = QHBoxLayout()
        
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.toggle_playback)
        control_layout.addWidget(self.play_button)
        
        control_layout.addWidget(QLabel(f"Темп (BPM): {BPM}"))
        control_layout.addStretch(1)
        
        main_layout.addLayout(control_layout)
        
        # 4. Piano Roll Editor
        label_text = f"Piano Roll (Октава C4-B4). ЛКМ - поставить/убрать ноту. Квантизация: {NOTE_DURATION_16TH:.3f} сек (1/16 ноты)"
        piano_roll_label = QLabel(label_text)
        piano_roll_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(piano_roll_label)
        main_layout.addWidget(self.piano_roll_editor)
        
    def toggle_playback(self):
        if self.is_playing:
            self.stop_playback()
        else:
            self.start_playback()

    def start_playback(self):
        self.synthesizer.start_stream()
        
        if self.synthesizer.stream is not None:
            self.is_playing = True
            self.play_button.setText("Pause")

    def stop_playback(self):
        self.synthesizer.stop_stream()
        self.is_playing = False
        self.play_button.setText("Play")

    def closeEvent(self, event):
        self.synthesizer.stop_stream()
        super().closeEvent(event)


if __name__ == '__main__':
    if not QApplication.instance():
        app = QApplication(sys.argv)
    else:
        app = QApplication.instance()
        
    window = MainSynthesizerApp()
    window.show()
    sys.exit(app.exec_())