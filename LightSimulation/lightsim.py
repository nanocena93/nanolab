import sys
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QSlider, QLabel, QGroupBox, QPushButton, QComboBox)
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QPainterPath, QPolygonF

# --- Математика векторов ---
class Vector:
    def __init__(self, x, y): self.x, self.y = x, y
    def __add__(self, o): return Vector(self.x + o.x, self.y + o.y)
    def __sub__(self, o): return Vector(self.x - o.x, self.y - o.y)
    def __mul__(self, s): return Vector(self.x * s, self.y * s)
    def dot(self, o): return self.x * o.x + self.y * o.y
    def length(self): return math.sqrt(self.x**2 + self.y**2)
    def normalize(self):
        l = self.length()
        return Vector(self.x/l, self.y/l) if l > 0 else Vector(0,0)
    def to_qpoint(self): return QPointF(self.x, self.y)

def refract(direction, normal, n1, n2):
    eta = n1 / n2
    cos_i = max(-1.0, min(1.0, -normal.dot(direction)))
    sin2_t = eta * eta * (1 - cos_i * cos_i)
    if sin2_t > 1.0: return None # Полное внутреннее отражение
    cos_t = math.sqrt(1.0 - sin2_t)
    return direction * eta + normal * (eta * cos_i - cos_t)

# --- Класс Линзы ---
class Lens:
    def __init__(self, x, y, ltype="Собирающая"):
        self.pos = Vector(x, y)
        self.ltype = ltype
        self.h = 180      
        self.w = 40       
        self.r = 250      
        self.ior = 1.5
        self.selected = False

    def get_path(self):
        path = QPainterPath()
        w2, h2 = self.w/2, self.h/2
        
        if self.ltype == "Рассеивающая":
            path.moveTo(self.pos.x - w2, self.pos.y - h2)
            path.lineTo(self.pos.x + w2, self.pos.y - h2)
            c_r = Vector(self.pos.x + self.r + w2, self.pos.y)
            ang = math.degrees(math.asin(h2/self.r))
            path.arcTo(c_r.x-self.r, c_r.y-self.r, self.r*2, self.r*2, 180-ang, ang*2)
            path.lineTo(self.pos.x - w2, self.pos.y + h2)
            c_l = Vector(self.pos.x - self.r - w2, self.pos.y)
            path.arcTo(c_l.x-self.r, c_l.y-self.r, self.r*2, self.r*2, -ang, ang*2)
            path.closeSubpath()
            
        elif self.ltype == "Асферическая":
            pts = []
            k = w2 / (h2**2)
            # Левая парабола
            for y in range(-int(h2), int(h2)+1, 4):
                pts.append(QPointF(self.pos.x - w2 + k*(y**2), self.pos.y + y))
            # Правая парабола
            for y in range(int(h2), -int(h2)-1, -4):
                pts.append(QPointF(self.pos.x + w2 - k*(y**2), self.pos.y + y))
            path.addPolygon(QPolygonF(pts))
            path.closeSubpath()
            
        else: # Собирающая
            c1 = self.pos.x + (self.r - w2)
            c2 = self.pos.x - (self.r - w2)
            ang = math.degrees(math.asin(h2/self.r))
            path.arcMoveTo(c1-self.r, self.pos.y-self.r, self.r*2, self.r*2, 180-ang)
            path.arcTo(c1-self.r, self.pos.y-self.r, self.r*2, self.r*2, 180-ang, ang*2)
            path.arcTo(c2-self.r, self.pos.y-self.r, self.r*2, self.r*2, -ang, ang*2)
            path.closeSubpath()
        return path

    def intersect(self, orig, direct):
        res = []
        w2, h2 = self.w/2, self.h/2
        
        if self.ltype == "Собирающая":
            for side in [-1, 1]:
                c = Vector(self.pos.x - side*(self.r - w2), self.pos.y)
                oc = orig - c
                a, b = direct.dot(direct), 2.0 * oc.dot(direct)
                disc = b*b - 4*a*(oc.dot(oc) - self.r**2)
                if disc >= 0:
                    sd = math.sqrt(disc)
                    for t in [(-b-sd)/(2*a), (-b+sd)/(2*a)]:
                        if t > 0.1:
                            p = orig + direct * t
                            if abs(p.y - self.pos.y) <= h2:
                                if (side == -1 and p.x <= self.pos.x + 2) or (side == 1 and p.x >= self.pos.x - 2):
                                    res.append((t, (p - c).normalize()))

        elif self.ltype == "Рассеивающая":
            # Центры вынесены наружу для вогнутости
            centers = [(Vector(self.pos.x - self.r - w2, self.pos.y), 1), 
                       (Vector(self.pos.x + self.r + w2, self.pos.y), -1)]
            for c, side in centers:
                oc = orig - c
                a, b = direct.dot(direct), 2.0 * oc.dot(direct)
                disc = b*b - 4*a*(oc.dot(oc) - self.r**2)
                if disc >= 0:
                    sd = math.sqrt(disc)
                    for t in [(-b-sd)/(2*a), (-b+sd)/(2*a)]:
                        if t > 0.1:
                            p = orig + direct * t
                            if abs(p.y - self.pos.y) <= h2:
                                if (side == 1 and p.x <= self.pos.x) or (side == -1 and p.x >= self.pos.x):
                                    # Нормаль к вогнутой поверхности смотрит к центру сферы
                                    res.append((t, (c - p).normalize()))

        elif self.ltype == "Асферическая":
            k = w2 / (h2**2)
            for side in [-1, 1]:
                dy0 = orig.y - self.pos.y
                A = side * k * direct.y**2
                B = 2 * side * k * dy0 * direct.y - direct.x
                C = side * k * dy0**2 + self.pos.x - side * w2 - orig.x
                
                if abs(A) < 1e-10:
                    if abs(B) > 1e-10:
                        t = -C / B
                        if t > 0.1:
                            p = orig + direct * t
                            if abs(p.y - self.pos.y) <= h2:
                                norm = Vector(1, -2 * side * k * (p.y - self.pos.y)).normalize()
                                if side == 1: norm = norm * -1
                                res.append((t, norm))
                else:
                    disc = B*B - 4*A*C
                    if disc >= 0:
                        sd = math.sqrt(disc)
                        for t in [(-B-sd)/(2*A), (-B+sd)/(2*A)]:
                            if t > 0.1:
                                p = orig + direct * t
                                if abs(p.y - self.pos.y) <= h2:
                                    norm = Vector(1, -2 * side * k * (p.y - self.pos.y)).normalize()
                                    if side == 1: norm = norm * -1
                                    res.append((t, norm))
        return sorted(res, key=lambda x: x[0])

# --- Поле ---
class SimulationCanvas(QWidget):
    def __init__(self, parent):
        super().__init__(); self.parent_ui = parent
        self.setStyleSheet("background-color: black;")
        self.lenses = [Lens(500, 300)]; self.light_pos = Vector(100, 300)
        self.selected_lens = self.lenses[0]; self.selected_lens.selected = True
        self.drag_obj = None

    def mousePressEvent(self, e):
        m = Vector(e.x(), e.y())
        if (m - self.light_pos).length() < 25: self.drag_obj = self.light_pos
        else:
            for l in self.lenses:
                if abs(m.x - l.pos.x) < 40 and abs(m.y - l.pos.y) < l.h/2:
                    for x in self.lenses: x.selected = False
                    self.selected_lens = l; l.selected = True; self.drag_obj = l.pos
                    self.parent_ui.update_properties_panel(); break
        self.update()

    def mouseMoveEvent(self, e):
        if self.drag_obj: self.drag_obj.x, self.drag_obj.y = e.x(), e.y(); self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        for l in self.lenses:
            p.setPen(QPen(QColor(255,255,255) if l.selected else QColor(0,180,255), 2))
            p.setBrush(QBrush(QColor(0,120,255,40))); p.drawPath(l.get_path())
        
        p.setBrush(QBrush(QColor(255,255,180))); p.drawEllipse(self.light_pos.to_qpoint(), 6, 6)

        p.setPen(QPen(QColor(255,245,160,50), 1))
        rays = 600; spread = math.pi/2.5
        for i in range(rays):
            angle = -spread/2 + (spread * i / rays)
            cdir, cpos = Vector(math.cos(angle), math.sin(angle)).normalize(), self.light_pos
            for _ in range(8):
                hit = None; mt = 1e9
                for l in self.lenses:
                    isects = l.intersect(cpos, cdir)
                    if isects and isects[0][0] < mt:
                        mt, norm = isects[0]; hit = (l, mt, norm)
                if hit:
                    lens, t, norm = hit; phit = cpos + cdir * t
                    p.drawLine(cpos.to_qpoint(), phit.to_qpoint())
                    ent = cdir.dot(norm) < 0
                    ndir = refract(cdir, norm if ent else norm*-1, 1.0 if ent else lens.ior, lens.ior if ent else 1.0)
                    if ndir: cpos, cdir = phit, ndir
                    else: break
                else:
                    p.drawLine(cpos.to_qpoint(), (cpos + cdir * 1500).to_qpoint()); break

# --- UI ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OpticSim 3.1 Fixed")
        self.resize(1100, 750); self.setStyleSheet("background-color: #121212; color: white;")
        self.canvas = SimulationCanvas(self)
        self.toolbar = QVBoxLayout(); self.setup_ui()
        l = QHBoxLayout(); l.addLayout(self.toolbar, 1); l.addWidget(self.canvas, 4)
        w = QWidget(); w.setLayout(l); self.setCentralWidget(w)

    def setup_ui(self):
        self.type_cb = QComboBox()
        self.type_cb.addItems(["Собирающая", "Рассеивающая", "Асферическая"])
        add_b = QPushButton("➕ Добавить"); add_b.clicked.connect(self.add_l)
        del_b = QPushButton("❌ Удалить"); del_b.clicked.connect(self.del_l)
        self.toolbar.addWidget(QLabel("Тип:")); self.toolbar.addWidget(self.type_cb)
        self.toolbar.addWidget(add_b); self.toolbar.addWidget(del_b)
        self.props = QGroupBox("Параметры"); self.prop_l = QVBoxLayout(); self.props.setLayout(self.prop_l)
        self.toolbar.addWidget(self.props); self.toolbar.addStretch()
        self.update_properties_panel()

    def add_l(self):
        self.canvas.lenses.append(Lens(400, 300, self.type_cb.currentText()))
        self.canvas.update()

    def del_l(self):
        if self.canvas.selected_lens in self.canvas.lenses:
            self.canvas.lenses.remove(self.canvas.selected_lens)
            self.canvas.selected_lens = self.canvas.lenses[-1] if self.canvas.lenses else None
            self.update_properties_panel(); self.canvas.update()

    def update_properties_panel(self):
        for i in reversed(range(self.prop_l.count())): self.prop_l.itemAt(i).widget().setParent(None)
        l = self.canvas.selected_lens
        if not l: return
        self.add_sld("IOR", 110, 250, int(l.ior*100), lambda v: setattr(l, 'ior', v/100))
        self.add_sld("Кривизна", 100, 600, l.r, lambda v: setattr(l, 'r', v))
        self.add_sld("Толщина", 20, 100, l.w, lambda v: setattr(l, 'w', v))

    def add_sld(self, t, mn, mx, cur, cb):
        self.prop_l.addWidget(QLabel(t))
        s = QSlider(Qt.Horizontal); s.setRange(mn, mx); s.setValue(cur)
        s.valueChanged.connect(lambda v: [cb(v), self.canvas.update()]); self.prop_l.addWidget(s)

if __name__ == "__main__":
    app = QApplication(sys.argv); w = MainWindow(); w.show(); sys.exit(app.exec_())