import sys
import math
import random
import numpy as np
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit, QSlider, QCheckBox, QProgressBar, QGroupBox, QComboBox
from PyQt5.QtCore import QTimer, Qt, QElapsedTimer
from PyQt5.QtGui import QColor, QPainter, QBrush, QPen
from numba import cuda
from numba.cuda.random import xoroshiro128p_uniform_float32, create_xoroshiro128p_states
from collections import deque
import cmath

# --- КЛАСС ДЛЯ ПРЕПЯТСТВИЙ ---
class Obstacle:
    def __init__(self, x, y, width, height, color=QColor(200, 200, 200)):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.color = color

# --- CUDA-ЯДРО: РЕШЕНИЕ ОГРАНИЧЕНИЙ (PBD + ТРЕНИЕ + УПРУГОСТЬ) ---
@cuda.jit
def constraint_solver_kernel(ball_data, elasticity, friction_factor, collision_elasticity_factor, position_correction_factor, obstacle_data, random_state, collision_margin_factor):
    index = cuda.grid(1)
    num_balls = ball_data.shape[0]
    num_obstacles = obstacle_data.shape[0]

    if index >= num_balls:
        return

    # Смещения полей в массиве
    POS_X = 0
    POS_Y = 1
    VEL_X = 2
    VEL_Y = 3
    RADIUS = 4
    MASS = 5

    # Решение ограничений между шариками
    for i in range(num_balls):
        if i == index:
            continue
        
        dx = ball_data[i, POS_X] - ball_data[index, POS_X]
        dy = ball_data[i, POS_Y] - ball_data[index, POS_Y]
        distance = math.sqrt(dx*dx + dy*dy)
        # ИЗМЕНЕНИЕ: Добавлен множитель отступа коллизии к минимальному расстоянию
        min_distance = (ball_data[index, RADIUS] + ball_data[i, RADIUS]) * (1.0 + collision_margin_factor)

        # Если шарики перекрываются
        if distance < min_distance and distance > 0.0001:
            # --- 1. Трение и упругость ---
            rel_vel_x = ball_data[index, VEL_X] - ball_data[i, VEL_X]
            rel_vel_y = ball_data[index, VEL_Y] - ball_data[i, VEL_Y]
            
            normal_x = dx / distance
            normal_y = dy / distance
            
            rel_vel_normal = rel_vel_x * normal_x + rel_vel_y * normal_y
            
            vel_normal_x = rel_vel_normal * normal_x
            vel_normal_y = rel_vel_normal * normal_y
            
            vel_tangent_x = rel_vel_x - vel_normal_x
            vel_tangent_y = rel_vel_y - vel_normal_y
            
            if math.sqrt(vel_tangent_x**2 + vel_tangent_y**2) > 0.0001:
                friction_impulse_x = friction_factor * -vel_tangent_x
                friction_impulse_y = friction_factor * -vel_tangent_y
                
                ball_data[index, VEL_X] += friction_impulse_x
                ball_data[index, VEL_Y] += friction_impulse_y
                ball_data[i, VEL_X] -= friction_impulse_x
                ball_data[i, VEL_Y] -= friction_impulse_y

            impulse_x = (1 + collision_elasticity_factor) * vel_normal_x * (ball_data[i, MASS] / (ball_data[index, MASS] + ball_data[i, MASS]))
            impulse_y = (1 + collision_elasticity_factor) * vel_normal_y * (ball_data[i, MASS] / (ball_data[index, MASS] + ball_data[i, MASS]))
            
            ball_data[index, VEL_X] -= impulse_x
            ball_data[index, VEL_Y] -= impulse_y
            ball_data[i, VEL_X] += impulse_x
            ball_data[i, VEL_Y] += impulse_y

            # --- 2. Разрешение перекрытия ---
            overlap = min_distance - distance
            
            ball_data[index, POS_X] -= normal_x * overlap * position_correction_factor * (ball_data[i, MASS] / (ball_data[index, MASS] + ball_data[i, MASS]))
            ball_data[index, POS_Y] -= normal_y * overlap * position_correction_factor * (ball_data[i, MASS] / (ball_data[index, MASS] + ball_data[i, MASS]))


    # --- Решение ограничений между шариками и препятствиями ---
    for i in range(num_obstacles):
        obs_x = obstacle_data[i, 0]
        obs_y = obstacle_data[i, 1]
        obs_w = obstacle_data[i, 2]
        obs_h = obstacle_data[i, 3]

        ball_x = ball_data[index, POS_X]
        ball_y = ball_data[index, POS_Y]
        ball_r = ball_data[index, RADIUS]

        # Находим ближайшую точку на прямоугольнике к центру шарика
        closest_x = max(obs_x, min(ball_x, obs_x + obs_w))
        closest_y = max(obs_y, min(ball_y, obs_y + obs_h))

        dx = ball_x - closest_x
        dy = ball_y - closest_y
        distance_sq = dx*dx + dy*dy

        # Если шарик перекрывает препятствие
        # ИЗМЕНЕНИЕ: Учитываем отступ при проверке коллизии с препятствием
        if distance_sq < (ball_r * (1.0 + collision_margin_factor))**2:
            distance = math.sqrt(distance_sq)
            overlap = ball_r - distance

            # Избегаем деления на ноль
            if distance > 0.0001:
                normal_x = dx / distance
                normal_y = dy / distance
            else: 
                # Использование Numba CUDA Random
                rand_x = xoroshiro128p_uniform_float32(random_state, index) * 2 - 1
                rand_y = xoroshiro128p_uniform_float32(random_state, index) * 2 - 1
                dist_temp = math.sqrt(rand_x**2 + rand_y**2)
                normal_x = rand_x / dist_temp
                normal_y = rand_y / dist_temp

            # Коррекция позиции
            ball_data[index, POS_X] += normal_x * overlap * position_correction_factor
            ball_data[index, POS_Y] += normal_y * overlap * position_correction_factor
            
            # Обновление скорости (эффект "отскока")
            rel_vel_x = ball_data[index, VEL_X]
            rel_vel_y = ball_data[index, VEL_Y]
            
            # Скорость вдоль нормали
            rel_vel_normal = rel_vel_x * normal_x + rel_vel_y * normal_y
            
            # Импульс
            impulse_x = (1 + collision_elasticity_factor) * rel_vel_normal * normal_x
            impulse_y = (1 + collision_elasticity_factor) * rel_vel_normal * normal_y
            
            ball_data[index, VEL_X] -= impulse_x
            ball_data[index, VEL_Y] -= impulse_y

# --- НОВОЕ: CUDA-ЯДРО ДЛЯ ВЫЧИСЛЕНИЯ BOND ORDER PARAMETER (Ψ₆) ---
# ИЗМЕНЕНИЕ: Добавлен параметр collision_margin_factor
@cuda.jit
def psi6_kernel(ball_data, psi6_values_out, num_balls, collision_margin_factor):
    index = cuda.grid(1)
    
    if index >= num_balls:
        return

    # Смещения полей в массиве
    POS_X = 0
    POS_Y = 1
    RADIUS = 4
    
    neighbors_count = 0
    sum_real = 0.0
    sum_imag = 0.0

    for i in range(num_balls):
        if i == index:
            continue
        
        dx = ball_data[i, POS_X] - ball_data[index, POS_X]
        dy = ball_data[i, POS_Y] - ball_data[index, POS_Y]
        dist = math.sqrt(dx*dx + dy*dy)

        # Проверка, является ли шарик соседом
        # ИЗМЕНЕНИЕ: Теперь учитываем отступ коллизии
        if dist < (ball_data[index, RADIUS] + ball_data[i, RADIUS]) * (1.0 + collision_margin_factor):
            neighbors_count += 1
            angle = math.atan2(dy, dx)
            sum_real += math.cos(6.0 * angle)
            sum_imag += math.sin(6.0 * angle)
    
    if neighbors_count > 0:
        psi6_values_out[index] = math.sqrt(sum_real**2 + sum_imag**2) / neighbors_count
    else:
        psi6_values_out[index] = 0.0


# Класс для виджета, который будет отрисовывать симуляцию
class SimulationWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.balls_data_np = None
        self.is_running = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_simulation)
        self.gravity = 9.8
        # НОВОЕ: Множитель гравитации
        self.gravity_factor = 1.0
        # НОВОЕ: Тип гравитации
        self.gravity_type = 'vertical'
        self.ball_radius = 5
        self.ball_radius_dispersion = 0.0
        self.min_y_spawn = 50
        self.max_y_spawn = 100
        # НОВОЕ: Интервал спавна в микросекундах (us)
        self.spawn_interval_us = 1000
        # НОВОЕ: Количество частиц для спавна за один кадр
        self.spawn_rate_per_second = 0
        self.max_balls = 0
        self.balls_spawned = 0
        self.ball_color = QColor(0, 150, 255)
        self.time_step = 0.05
        self.damping_factor = 0.995
        # Удалены переменные трения и упругости
        self.friction_factor = 1.0
        self.collision_elasticity_factor = 1.0
        self.sleep_threshold = 0.1
        self.position_correction_factor = 0.35
        self.obstacles = []
        self.random_state = None
        
        self.ball_colors = None
        self.grain_colors = {}
        self.crystallinity_threshold = 0.7
        # НОВОЕ: Множитель отступа коллизии
        self.collision_margin_factor = 0.0

        # Переменные для перетаскивания
        self.dragging_obstacle = None
        self.dragged_ball_index = None
        self.drag_start_pos = None
        self.drag_offset = None

        # Переменные для дефектов
        self.is_defects_enabled = False
        self.defect_count = 0
        self.defects_spawned = 0
        self.defect_size_factor = 1.5
        self.defect_ball_indices = set()
        self.defect_color = QColor(255, 50, 50)
        
        # --- НОВОЕ: Ссылка на виджет прогресс-бара ---
        self.progress_bar = None
        
        # НОВОЕ: Таймер для отслеживания времени между спавнами
        self.spawn_elapsed_timer = QElapsedTimer()
        self.time_since_last_spawn = 0

    def set_progress_bar(self, progress_bar):
        self.progress_bar = progress_bar

    # Добавлен метод для установки интервала спавна в микросекундах
    def set_spawn_interval(self, interval_us):
        self.spawn_interval_us = interval_us

    # НОВОЕ: Метод для установки множителя гравитации
    def set_gravity_factor(self, factor):
        self.gravity_factor = factor

    # НОВОЕ: Метод для установки множителя отступа коллизии
    def set_collision_margin_factor(self, factor):
        self.collision_margin_factor = factor
        
    # НОВОЕ: Метод для установки типа гравитации
    def set_gravity_type(self, type_str):
        self.gravity_type = type_str

    # Обработка событий мыши
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            x = event.x()
            y = event.y()
            new_obstacle = Obstacle(x - 15, y - 15, 30, 30)
            self.obstacles.append(new_obstacle)
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # --- ПЕРВОНАЧАЛЬНЫЙ ПРИОРИТЕТ: ПЕРЕТАСКИВАНИЕ ШАРИКОВ ---
            if self.balls_data_np is not None:
                for i in range(self.balls_spawned):
                    ball_x, ball_y, _, _, radius, _ = self.balls_data_np[i]
                    dx = event.x() - ball_x
                    dy = event.y() - ball_y
                    distance = math.sqrt(dx*dx + dy*dy)
                    
                    if distance <= radius:
                        self.dragged_ball_index = i
                        self.drag_offset = (dx, dy)
                        self.balls_data_np[self.dragged_ball_index, 2] = 0.0
                        self.balls_data_np[self.dragged_ball_index, 3] = 0.0
                        return
            
            # ЕСЛИ ШАРИК НЕ НАЙДЕН, ПРОВЕРЯЕМ ПРЕПЯТСТВИЯ
            for obstacle in self.obstacles:
                if obstacle.x <= event.x() <= obstacle.x + obstacle.width and \
                   obstacle.y <= event.y() <= obstacle.y + obstacle.height:
                    self.dragging_obstacle = obstacle
                    self.drag_start_pos = event.pos()
                    break

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton:
            if self.dragged_ball_index is not None:
                self.balls_data_np[self.dragged_ball_index, 0] = event.x() - self.drag_offset[0]
                self.balls_data_np[self.dragged_ball_index, 1] = event.y() - self.drag_offset[1]
                self.balls_data_np[self.dragged_ball_index, 2] = 0.0
                self.balls_data_np[self.dragged_ball_index, 3] = 0.0
                self.update()
            elif self.dragging_obstacle:
                delta = event.pos() - self.drag_start_pos
                self.dragging_obstacle.x += delta.x()
                self.dragging_obstacle.y += delta.y()
                self.drag_start_pos = event.pos()
                self.update()

    # --- ИЗМЕНЕНИЕ: Добавлен mouseReleaseEvent для обработки удаления по правому клику ---
    def mouseReleaseEvent(self, event):
        # Если была отпущена левая кнопка, сбрасываем состояние перетаскивания
        if event.button() == Qt.LeftButton:
            self.dragged_ball_index = None
            self.drag_offset = None
            self.dragging_obstacle = None
            self.drag_start_pos = None

        # Если была отпущена правая кнопка, пытаемся удалить объект
        elif event.button() == Qt.RightButton:
            # 1. Проверяем, был ли клик на шарике
            ball_to_remove = -1
            if self.balls_data_np is not None:
                for i in range(self.balls_spawned):
                    ball_x, ball_y, _, _, radius, _ = self.balls_data_np[i]
                    dx = event.x() - ball_x
                    dy = event.y() - ball_y
                    distance = math.sqrt(dx*dx + dy*dy)
                    if distance <= radius:
                        ball_to_remove = i
                        break
            
            if ball_to_remove != -1:
                # Удаляем шарик из всех соответствующих структур данных
                # Создаем маску для всех шариков, кроме того, который нужно удалить
                mask = np.ones(self.balls_data_np.shape[0], dtype=bool)
                mask[ball_to_remove] = False
                
                self.balls_data_np = self.balls_data_np[mask]
                self.balls_spawned -= 1
                
                # --- ИСПРАВЛЕНИЕ: Также уменьшаем максимальное количество шариков
                self.max_balls -= 1

                # Обновляем массивы цветов и дефектов
                if self.ball_colors is not None:
                    self.ball_colors = self.ball_colors[mask]

                # Обновляем индексы дефектных шариков, если они были
                new_defect_indices = set()
                for index in self.defect_ball_indices:
                    if index < ball_to_remove:
                        new_defect_indices.add(index)
                    elif index > ball_to_remove:
                        new_defect_indices.add(index - 1)
                self.defect_ball_indices = new_defect_indices

                print(f"Шарик {ball_to_remove} удален. Осталось шариков: {self.balls_spawned}")
                self.update()
                return # Если шарик удален, не нужно проверять препятствия

            # 2. Если шарик не найден, проверяем препятствия
            obstacle_to_remove = None
            for obstacle in self.obstacles:
                if obstacle.x <= event.x() <= obstacle.x + obstacle.width and \
                   obstacle.y <= event.y() <= obstacle.y + obstacle.height:
                    obstacle_to_remove = obstacle
                    break
            
            if obstacle_to_remove:
                self.obstacles.remove(obstacle_to_remove)
                print("Препятствие удалено.")
                self.update()


    def add_obstacle(self, x, y, width, height):
        self.obstacles.append(Obstacle(x, y, width, height))
        self.update()

    def clear_obstacles(self):
        self.obstacles = []
        self.update()

    def set_max_balls(self, count):
        self.max_balls = count

    def set_ball_radius(self, radius, dispersion):
        self.ball_radius = radius
        self.ball_radius_dispersion = dispersion
        
    def set_damping_factor(self, factor):
        self.damping_factor = factor
        
    def set_friction_factor(self, factor):
        self.friction_factor = factor
        
    def set_collision_elasticity_factor(self, factor):
        self.collision_elasticity_factor = factor
        
    def set_sleep_threshold(self, threshold):
        self.sleep_threshold = threshold

    def set_position_correction_factor(self, factor):
        self.position_correction_factor = factor
        
    def set_crystallinity_threshold(self, value):
        self.crystallinity_threshold = value

    def set_defects_enabled(self, enabled):
        self.is_defects_enabled = enabled
    
    def set_defect_count(self, count):
        self.defect_count = count
    
    def set_defect_size_factor(self, factor):
        self.defect_size_factor = factor
    
    def start_simulation(self):
        self.is_running = True
        self.timer.start(16)
        # НОВОЕ: Запускаем таймер для отсчёта времени спавна
        self.spawn_elapsed_timer.start()

    def pause_simulation(self):
        self.is_running = False
        self.timer.stop()
        # НОВОЕ: Остановка таймера и сброс времени
        self.spawn_elapsed_timer.invalidate()
        self.time_since_last_spawn = 0

    def reset_simulation(self):
        self.pause_simulation()
        self.balls_data_np = None
        self.balls_spawned = 0
        self.defects_spawned = 0
        self.defect_ball_indices = set()
        self.ball_colors = None
        self.grain_colors = {}
        if self.progress_bar:
            self.progress_bar.setValue(0)
        self.update()
        self.time_since_last_spawn = 0

    def add_balls_based_on_time(self):
        if self.balls_spawned >= self.max_balls:
            return

        # Получаем время, прошедшее с последнего вызова, в микросекундах
        time_delta_us = self.spawn_elapsed_timer.elapsed() * 1000
        self.spawn_elapsed_timer.restart()
        
        # Добавляем к накопленному времени
        self.time_since_last_spawn += time_delta_us

        # Вычисляем, сколько шариков нужно добавить
        balls_to_add = 0
        if self.spawn_interval_us > 0:
            balls_to_add = int(self.time_since_last_spawn / self.spawn_interval_us)
            
        # Обновляем накопленное время, чтобы учесть только целые добавления
        self.time_since_last_spawn %= self.spawn_interval_us
        
        # Ограничиваем количество добавляемых шариков
        balls_to_add = min(balls_to_add, self.max_balls - self.balls_spawned)

        if balls_to_add > 0:
            new_balls_data = []
            new_ball_colors = []
            
            for _ in range(balls_to_add):
                dispersion_factor = self.ball_radius_dispersion / 100.0
                
                is_defect = False
                if self.is_defects_enabled and self.defects_spawned < self.defect_count:
                    remaining_balls_to_spawn = self.max_balls - self.balls_spawned
                    remaining_defects_to_spawn = self.defect_count - self.defects_spawned
                    
                    if remaining_balls_to_spawn > 0:
                        probability = remaining_defects_to_spawn / remaining_balls_to_spawn
                        if random.random() < probability:
                            is_defect = True
                            
                if is_defect:
                    new_radius = self.ball_radius * self.defect_size_factor
                    self.defects_spawned += 1
                else:
                    new_radius = self.ball_radius * (1 + random.uniform(-dispersion_factor, dispersion_factor))

                new_mass = math.pi * new_radius**2
                
                x_pos = random.randint(int(new_radius), self.width() - int(new_radius))
                y_pos = random.randint(self.min_y_spawn, self.max_y_spawn)
                
                new_balls_data.append([x_pos, y_pos, 0.0, 0.0, float(new_radius), new_mass])
                new_ball_colors.append(0)
                
                if is_defect:
                    self.defect_ball_indices.add(self.balls_spawned + len(new_balls_data) - 1)
            
            new_balls_np = np.array(new_balls_data, dtype=np.float32)
            new_colors_np = np.array(new_ball_colors, dtype=np.int32)
            
            if self.balls_data_np is None:
                self.balls_data_np = new_balls_np
                self.ball_colors = new_colors_np
            else:
                self.balls_data_np = np.vstack([self.balls_data_np, new_balls_np])
                self.ball_colors = np.append(self.ball_colors, new_colors_np)
            
            self.balls_spawned += balls_to_add

            if self.progress_bar:
                progress = int((self.balls_spawned / self.max_balls) * 100)
                self.progress_bar.setValue(progress)

    def update_simulation(self):
        if not self.is_running or self.balls_data_np is None:
            # НОВОЕ: Добавляем сюда проверку и спавн частиц
            if self.balls_spawned < self.max_balls:
                self.add_balls_based_on_time()
            return

        # НОВОЕ: Если симуляция идёт, также добавляем частицы
        if self.balls_spawned < self.max_balls:
            self.add_balls_based_on_time()
        
        old_pos = self.balls_data_np[:, :2].copy()

        # ИЗМЕНЕНИЕ: Добавление гравитации в зависимости от выбранного типа
        if self.gravity_type == 'vertical':
            # Применяем вертикальную гравитацию
            self.balls_data_np[:, 3] += self.gravity * self.gravity_factor * self.time_step
        elif self.gravity_type == 'point':
            # Применяем гравитацию как точку притяжения в центре
            center_x = self.width() / 2
            center_y = self.height() / 2
            
            # Векторизованные вычисления для всех шариков сразу
            dx = center_x - self.balls_data_np[:, 0]
            dy = center_y - self.balls_data_np[:, 1]
            
            dist = np.sqrt(dx**2 + dy**2)
            
            # Избегаем деления на ноль, если частица находится точно в центре
            dist[dist == 0] = 1e-6
            
            # Применяем ускорение в направлении центра
            accel_x = (dx / dist) * self.gravity * self.gravity_factor
            accel_y = (dy / dist) * self.gravity * self.gravity_factor
            
            self.balls_data_np[:, 2] += accel_x * self.time_step
            self.balls_data_np[:, 3] += accel_y * self.time_step

        self.balls_data_np[:, 0] += self.balls_data_np[:, 2] * self.time_step
        self.balls_data_np[:, 1] += self.balls_data_np[:, 3] * self.time_step
        
        balls_device = cuda.to_device(self.balls_data_np)
        
        obstacle_np = np.array([[o.x, o.y, o.width, o.height] for o in self.obstacles], dtype=np.float32)
        if len(self.obstacles) > 0:
            obstacle_device = cuda.to_device(obstacle_np)
        else:
            obstacle_device = cuda.to_device(np.empty((0, 4), dtype=np.float32))

        threads_per_block = 256
        blocks_per_grid = (self.balls_spawned + (threads_per_block - 1)) // threads_per_block
        
        if self.random_state is None or self.random_state.size < threads_per_block * blocks_per_grid:
            self.random_state = cuda.random.create_xoroshiro128p_states(threads_per_block * blocks_per_grid, seed=random.randint(0, 1000))
        
        for _ in range(20):
            # ИЗМЕНЕНИЕ: Передаем новый параметр в CUDA-ядро
            constraint_solver_kernel[blocks_per_grid, threads_per_block](balls_device, 1.0, self.friction_factor, self.collision_elasticity_factor, self.position_correction_factor, obstacle_device, self.random_state, self.collision_margin_factor)
        
        self.balls_data_np = balls_device.copy_to_host()
        
        self.balls_data_np[:, 2] = (self.balls_data_np[:, 0] - old_pos[:, 0]) / self.time_step
        self.balls_data_np[:, 3] = (self.balls_data_np[:, 1] - old_pos[:, 1]) / self.time_step
        
        self.balls_data_np[:, 2] *= self.damping_factor
        self.balls_data_np[:, 3] *= self.damping_factor
        
        velocities = np.sqrt(self.balls_data_np[:, 2]**2 + self.balls_data_np[:, 3]**2)
        sleeping_mask = velocities < self.sleep_threshold
        self.balls_data_np[sleeping_mask, 2] = 0.0
        self.balls_data_np[sleeping_mask, 3] = 0.0

        # Убрана переменная self.elasticity, вместо неё используем 1.0
        mask_left = self.balls_data_np[:, 0] - self.balls_data_np[:, 4] < 0
        self.balls_data_np[mask_left, 0] = self.balls_data_np[mask_left, 4]
        self.balls_data_np[mask_left, 2] *= -1.0
        
        mask_right = self.balls_data_np[:, 0] + self.balls_data_np[:, 4] > self.width()
        self.balls_data_np[mask_right, 0] = self.width() - self.balls_data_np[mask_right, 4]
        self.balls_data_np[mask_right, 2] *= -1.0
        
        mask_bottom = self.balls_data_np[:, 1] + self.balls_data_np[:, 4] > self.height()
        self.balls_data_np[mask_bottom, 1] = self.height() - self.balls_data_np[mask_bottom, 4]
        self.balls_data_np[mask_bottom, 3] *= -1.0
        
        mask_top = self.balls_data_np[:, 1] - self.balls_data_np[:, 4] < 0
        self.balls_data_np[mask_top, 1] = self.balls_data_np[mask_top, 4]
        self.balls_data_np[mask_top, 3] *= -1.0
        
        self.update()

    def detect_crystalline_grains(self):
        if self.balls_data_np is None or self.balls_spawned < 10:
            return

        num_balls = self.balls_spawned
        
        # --- ВЫЧИСЛЕНИЯ ПЕРЕНЕСЕНЫ НА GPU ---
        
        # 1. Отправляем данные на GPU
        balls_device = cuda.to_device(self.balls_data_np)
        
        # 2. Создаем буфер для результатов на GPU
        psi6_values_device = cuda.device_array(num_balls, dtype=np.float32)
        
        # 3. Запускаем ядро
        threads_per_block = 256
        blocks_per_grid = (num_balls + (threads_per_block - 1)) // threads_per_block
        
        # ИЗМЕНЕНИЕ: Передаем множитель отступа коллизии в ядро
        psi6_kernel[blocks_per_grid, threads_per_block](balls_device, psi6_values_device, num_balls, self.collision_margin_factor)
        
        # 4. Копируем результаты обратно на CPU
        psi6_values = psi6_values_device.copy_to_host()
        
        # --- ОСНОВНАЯ ЛОГИКА ГРУППИРОВКИ (ОСТАЕТСЯ НА CPU) ---
        visited = np.zeros(num_balls, dtype=bool)
        grain_id = 0
        self.grain_colors = {}
        
        # ВЫЧИСЛЕНИЕ КОЛИЧЕСТВА СОСЕДЕЙ НА CPU
        neighbors_count = np.zeros(num_balls, dtype=np.int32)
        for i in range(num_balls):
            for j in range(num_balls):
                if i == j:
                    continue
                dx = self.balls_data_np[i, 0] - self.balls_data_np[j, 0]
                dy = self.balls_data_np[i, 1] - self.balls_data_np[j, 1]
                dist = np.sqrt(dx**2 + dy**2)
                if dist < (self.balls_data_np[i, 4] + self.balls_data_np[j, 4]) * (1.0 + self.collision_margin_factor):
                    neighbors_count[i] += 1

        for i in range(num_balls):
            # ИЗМЕНЕНИЕ: Начинаем новое зерно только с "твердого" ядра
            if not visited[i] and psi6_values[i] > self.crystallinity_threshold and neighbors_count[i] >= 4:
                grain_id += 1
                self.grain_colors[grain_id] = QColor(random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))
                
                queue = deque([i])
                visited[i] = True
                self.ball_colors[i] = grain_id
                
                while queue:
                    current_ball = queue.popleft()
                    
                    for j in range(num_balls):
                        # ИЗМЕНЕНИЕ: Расширяем зерно, используя только пороговое значение Psi6
                        if not visited[j] and psi6_values[j] > self.crystallinity_threshold:
                            dx = self.balls_data_np[current_ball, 0] - self.balls_data_np[j, 0]
                            dy = self.balls_data_np[current_ball, 1] - self.balls_data_np[j, 1]
                            dist = np.sqrt(dx**2 + dy**2)
                            
                            if dist < (self.balls_data_np[current_ball, 4] + self.balls_data_np[j, 4]) * (1.0 + self.collision_margin_factor):
                                visited[j] = True
                                self.ball_colors[j] = grain_id
                                queue.append(j)
        
        # Шарики, не попавшие в зерна, помечаем как "некристаллические"
        for i in range(num_balls):
            if self.ball_colors is not None and self.ball_colors[i] == 0:
                self.ball_colors[i] = -1

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), self.palette().color(self.backgroundRole()))
        
        # --- Убрана отрисовка полосы загрузки ---
        
        for obstacle in self.obstacles:
            painter.setPen(QPen(Qt.black, 1))
            painter.setBrush(QBrush(obstacle.color, Qt.SolidPattern))
            painter.drawRect(obstacle.x, obstacle.y, obstacle.width, obstacle.height)
        
        if self.balls_data_np is None:
            return
        
        for i in range(self.balls_spawned):
            pos_x, pos_y, _, _, radius, _ = self.balls_data_np[i]
            if not math.isnan(pos_x) and not math.isnan(pos_y):
                current_color = self.ball_color
                if i in self.defect_ball_indices:
                    current_color = self.defect_color
                elif self.ball_colors is not None and i < len(self.ball_colors):
                    grain_id = self.ball_colors[i]
                    if grain_id != -1 and grain_id in self.grain_colors:
                        current_color = self.grain_colors[grain_id]
                    
                # ИЗМЕНЕНИЕ: Установка обводки на 50% темнее цвета заливки
                pen_color = current_color.darker(150)
                painter.setPen(QPen(pen_color, 1))
                painter.setBrush(QBrush(current_color, Qt.SolidPattern))
                
                painter.drawEllipse(int(pos_x - radius), int(pos_y - radius), int(2 * radius), int(2 * radius))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ball Simulation (CUDA)")
        self.setGeometry(100, 100, 580, 600)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        
        simulation_container = QHBoxLayout()
        
        self.simulation_widget = SimulationWidget()
        simulation_container.addWidget(self.simulation_widget, 1)

        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        control_panel.setMaximumWidth(200)

        # --- Кнопки управления ---
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.progress_bar.setStyleSheet("QProgressBar { height: 10px; }")
        self.progress_bar.setTextVisible(False)
        self.simulation_widget.set_progress_bar(self.progress_bar)
        
        control_layout.addWidget(self.progress_bar)

        self.start_btn = QPushButton("Start")
        self.pause_btn = QPushButton("Pause")
        self.reset_btn = QPushButton("Reset")
        self.start_btn.clicked.connect(self.start_simulation)
        self.pause_btn.clicked.connect(self.simulation_widget.pause_simulation)
        self.reset_btn.clicked.connect(self.simulation_widget.reset_simulation)
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.pause_btn)
        control_layout.addWidget(self.reset_btn)
        
        control_layout.addStretch()

        # --- НОВЫЙ БЛОК: Физические параметры ---
        physics_group = QGroupBox("Физические параметры")
        physics_layout = QVBoxLayout(physics_group)

        # НОВОЕ: Выпадающий список для выбора типа гравитации
        gravity_type_layout = QHBoxLayout()
        gravity_type_label = QLabel("Тип гравитации:")
        self.gravity_type_combo = QComboBox()
        self.gravity_type_combo.addItems(["Вертикальная", "Точечная"])
        gravity_type_layout.addWidget(gravity_type_label)
        gravity_type_layout.addWidget(self.gravity_type_combo)
        physics_layout.addLayout(gravity_type_layout)
        self.gravity_type_combo.currentIndexChanged.connect(self.update_gravity_type)

        # ИЗМЕНЕНИЕ: Ползунок для гравитации
        gravity_layout = QHBoxLayout()
        gravity_label = QLabel("Гравитация:")
        self.gravity_slider = QSlider(Qt.Horizontal)
        self.gravity_slider.setRange(0, 1000)
        self.gravity_slider.setValue(100)
        self.gravity_value_label = QLabel("1.0x")
        gravity_layout.addWidget(gravity_label)
        gravity_layout.addWidget(self.gravity_slider)
        physics_layout.addLayout(gravity_layout)
        physics_layout.addWidget(self.gravity_value_label)
        self.gravity_slider.valueChanged.connect(self.update_gravity_factor)
        
        damping_layout = QHBoxLayout()
        damping_label = QLabel("Затухание:")
        self.damping_slider = QSlider(Qt.Horizontal)
        self.damping_slider.setRange(0, 1000)
        self.damping_slider.setValue(995)
        self.damping_value_label = QLabel("0.995")
        damping_layout.addWidget(damping_label)
        damping_layout.addWidget(self.damping_slider)
        physics_layout.addLayout(damping_layout)
        physics_layout.addWidget(self.damping_value_label)
        self.damping_slider.valueChanged.connect(self.update_damping_factor)
        
        sleep_layout = QHBoxLayout()
        sleep_label = QLabel("Порог сна:")
        self.sleep_slider = QSlider(Qt.Horizontal)
        self.sleep_slider.setRange(0, 100)
        self.sleep_slider.setValue(100)
        self.sleep_value_label = QLabel("0.100")
        sleep_layout.addWidget(sleep_label)
        sleep_layout.addWidget(self.sleep_slider)
        physics_layout.addLayout(sleep_layout)
        physics_layout.addWidget(self.sleep_value_label)
        self.sleep_slider.valueChanged.connect(self.update_sleep_threshold)

        pos_correction_layout = QHBoxLayout()
        pos_correction_label = QLabel("Коррекция позиций:")
        self.pos_correction_slider = QSlider(Qt.Horizontal)
        self.pos_correction_slider.setRange(0, 100)
        self.pos_correction_slider.setValue(35)
        self.pos_correction_value_label = QLabel("0.35")
        pos_correction_layout.addWidget(pos_correction_label)
        pos_correction_layout.addWidget(self.pos_correction_slider)
        physics_layout.addLayout(pos_correction_layout)
        physics_layout.addWidget(self.pos_correction_value_label)
        self.pos_correction_slider.valueChanged.connect(self.update_position_correction_factor)
        
        # Убраны ползунки трения и упругости

        control_layout.addWidget(physics_group)
        
        # --- НОВЫЙ БЛОК: Настройки спавна ---
        spawn_group = QGroupBox("Настройки спавна")
        spawn_layout = QVBoxLayout(spawn_group)

        balls_count_layout = QHBoxLayout()
        balls_count_label = QLabel("Количество:")
        self.balls_count_input = QLineEdit("500")
        balls_count_layout.addWidget(balls_count_label)
        balls_count_layout.addWidget(self.balls_count_input)
        spawn_layout.addLayout(balls_count_layout)

        ball_radius_layout = QHBoxLayout()
        ball_radius_label = QLabel("Радиус:")
        self.ball_radius_input = QLineEdit("5")
        ball_radius_layout.addWidget(ball_radius_label)
        ball_radius_layout.addWidget(self.ball_radius_input)
        spawn_layout.addLayout(ball_radius_layout)
        
        spawn_speed_layout = QHBoxLayout()
        spawn_speed_label = QLabel("Интервал спавна:")
        self.spawn_speed_slider = QSlider(Qt.Horizontal)
        self.spawn_speed_slider.setRange(50, 1000)
        self.spawn_speed_slider.setValue(1000) 
        self.spawn_speed_value_label = QLabel("1000 мкс")
        spawn_speed_layout.addWidget(spawn_speed_label)
        spawn_speed_layout.addWidget(self.spawn_speed_slider)
        spawn_layout.addLayout(spawn_speed_layout)
        spawn_layout.addWidget(self.spawn_speed_value_label)
        self.spawn_speed_slider.valueChanged.connect(self.update_spawn_speed)
        
        dispersion_layout = QHBoxLayout()
        dispersion_label = QLabel("Дисперсия (%):")
        self.dispersion_slider = QSlider(Qt.Horizontal)
        self.dispersion_slider.setRange(0, 100)
        self.dispersion_slider.setValue(0)
        self.dispersion_value_label = QLabel("0%")
        dispersion_layout.addWidget(dispersion_label)
        dispersion_layout.addWidget(self.dispersion_slider)
        spawn_layout.addLayout(dispersion_layout)
        spawn_layout.addWidget(self.dispersion_value_label)
        self.dispersion_slider.valueChanged.connect(self.update_dispersion_factor)

        control_layout.addWidget(spawn_group)

        # --- НОВЫЙ БЛОК: Кристаллические зёрна ---
        grains_group = QGroupBox("Кристаллические зёрна")
        grains_layout = QVBoxLayout(grains_group)

        self.color_grains_btn = QPushButton("Определить зёрна")
        self.color_grains_btn.clicked.connect(self.simulation_widget.detect_crystalline_grains)
        grains_layout.addWidget(self.color_grains_btn)

        crystallinity_layout = QHBoxLayout()
        crystallinity_label = QLabel("Порог Ψ₆:")
        self.crystallinity_slider = QSlider(Qt.Horizontal)
        self.crystallinity_slider.setRange(0, 1000)
        self.crystallinity_slider.setValue(700)
        self.crystallinity_value_label = QLabel("0.700")
        crystallinity_layout.addWidget(crystallinity_label)
        crystallinity_layout.addWidget(self.crystallinity_slider)
        grains_layout.addLayout(crystallinity_layout)
        grains_layout.addWidget(self.crystallinity_value_label)
        self.crystallinity_slider.valueChanged.connect(self.update_crystallinity_threshold)
        
        control_layout.addWidget(grains_group)

        # --- НОВЫЙ БЛОК: Настройки дефектов ---
        defects_group = QGroupBox("Настройки дефектов")
        defects_layout = QVBoxLayout(defects_group)
        
        self.defects_enabled_checkbox = QCheckBox("Включить дефекты")
        self.defects_enabled_checkbox.stateChanged.connect(self.update_defects_enabled)
        defects_layout.addWidget(self.defects_enabled_checkbox)

        defect_count_layout = QHBoxLayout()
        defect_count_label = QLabel("Количество:")
        self.defect_count_input = QLineEdit("5")
        defect_count_layout.addWidget(defect_count_label)
        defect_count_layout.addWidget(self.defect_count_input)
        defects_layout.addLayout(defect_count_layout)
        
        defect_size_layout = QHBoxLayout()
        defect_size_label = QLabel("Множитель размера:")
        self.defect_size_slider = QSlider(Qt.Horizontal)
        self.defect_size_slider.setRange(50, 200)
        self.defect_size_slider.setValue(150)
        self.defect_size_value_label = QLabel("1.50x")
        defect_size_layout.addWidget(defect_size_label)
        defect_size_layout.addWidget(self.defect_size_slider)
        defects_layout.addLayout(defect_size_layout)
        defects_layout.addWidget(self.defect_size_value_label)
        self.defect_size_slider.valueChanged.connect(self.update_defect_size_factor)

        control_layout.addWidget(defects_group)

        # --- НОВЫЙ БЛОК: Настройки рендеринга ---
        render_group = QGroupBox("Настройки рендеринга")
        render_layout = QVBoxLayout(render_group)
        
        collision_margin_layout = QHBoxLayout()
        collision_margin_label = QLabel("Отступ коллизии:")
        self.collision_margin_slider = QSlider(Qt.Horizontal)
        self.collision_margin_slider.setRange(0, 100)
        self.collision_margin_slider.setValue(0)
        self.collision_margin_value_label = QLabel("0.00")
        collision_margin_layout.addWidget(collision_margin_label)
        collision_margin_layout.addWidget(self.collision_margin_slider)
        render_layout.addLayout(collision_margin_layout)
        render_layout.addWidget(self.collision_margin_value_label)
        self.collision_margin_slider.valueChanged.connect(self.update_collision_margin)

        control_layout.addWidget(render_group)

        # --- Управление препятствием (оставляем как есть) ---
        obstacle_group = QGroupBox("Управление препятствием")
        obstacle_layout = QVBoxLayout(obstacle_group)
        
        
        self.clear_obstacles_btn = QPushButton("Очистить препятствия")
        self.clear_obstacles_btn.clicked.connect(self.simulation_widget.clear_obstacles)
        obstacle_layout.addWidget(self.clear_obstacles_btn)

        control_layout.addWidget(obstacle_group)
        
        control_layout.addStretch()
        simulation_container.addWidget(control_panel)
        
        main_layout.addLayout(simulation_container)
        
    def start_simulation(self):
        try:
            balls_count = int(self.balls_count_input.text())
            ball_radius = int(self.ball_radius_input.text())
            ball_dispersion = self.dispersion_slider.value()
            
            if balls_count > 0 and ball_radius > 0:
                self.simulation_widget.set_max_balls(balls_count)
                self.simulation_widget.set_ball_radius(ball_radius, float(ball_dispersion))
                
                # Теперь трение и упругость заданы как константы внутри start_simulation
                self.simulation_widget.set_friction_factor(1.0)
                self.simulation_widget.set_collision_elasticity_factor(1.0)
                
                self.simulation_widget.set_sleep_threshold(self.sleep_slider.value() / 1000.0)
                self.simulation_widget.set_crystallinity_threshold(self.crystallinity_slider.value() / 1000.0)
                
                self.simulation_widget.set_spawn_interval(self.spawn_speed_slider.value())
                self.simulation_widget.set_gravity_factor(self.gravity_slider.value() / 100.0)
                self.simulation_widget.set_collision_margin_factor(self.collision_margin_slider.value() / 100.0)
                
                self.simulation_widget.set_defects_enabled(self.defects_enabled_checkbox.isChecked())
                self.simulation_widget.set_defect_count(int(self.defect_count_input.text()))
                self.simulation_widget.set_defect_size_factor(self.defect_size_slider.value() / 100.0)
                
                self.simulation_widget.reset_simulation()
                self.simulation_widget.start_simulation()
            else:
                print("Количество шариков и радиус должны быть больше 0.")
        except ValueError:
            print("Пожалуйста, введите корректные числа.")
            
    def update_spawn_speed(self, value):
        self.spawn_speed_value_label.setText(f"{value} мкс")
        self.simulation_widget.set_spawn_interval(value)

    def update_dispersion_factor(self, value):
        self.dispersion_value_label.setText(f"{value}%")
        self.simulation_widget.ball_radius_dispersion = float(value)

    def update_gravity_factor(self, value):
        factor = value / 100.0
        self.simulation_widget.set_gravity_factor(factor)
        self.gravity_value_label.setText(f"{factor:.1f}x")

    def update_damping_factor(self, value):
        factor = value / 1000.0
        self.simulation_widget.set_damping_factor(factor)
        self.damping_value_label.setText(f"{factor:.3f}")

    # Удалены обработчики для трения и упругости
    
    def update_sleep_threshold(self, value):
        threshold = value / 1000.0
        self.simulation_widget.set_sleep_threshold(threshold)
        self.sleep_value_label.setText(f"{threshold:.3f}")

    def update_position_correction_factor(self, value):
        factor = value / 100.0
        self.simulation_widget.set_position_correction_factor(factor)
        self.pos_correction_value_label.setText(f"{factor:.2f}")

    def update_collision_margin(self, value):
        factor = value / 100.0
        self.simulation_widget.set_collision_margin_factor(factor)
        self.collision_margin_value_label.setText(f"{factor:.2f}")

    def update_crystallinity_threshold(self, value):
        threshold = value / 1000.0
        self.simulation_widget.set_crystallinity_threshold(threshold)
        self.crystallinity_value_label.setText(f"{threshold:.3f}")

    def update_defects_enabled(self, state):
        self.simulation_widget.set_defects_enabled(state == Qt.Checked)
        
    def update_defect_size_factor(self, value):
        factor = value / 100.0
        self.simulation_widget.set_defect_size_factor(factor)
        self.defect_size_value_label.setText(f"{factor:.2f}x")
        
    # НОВОЕ: Обработчик для изменения типа гравитации
    def update_gravity_type(self, index):
        if index == 0:
            self.simulation_widget.set_gravity_type('vertical')
        elif index == 1:
            self.simulation_widget.set_gravity_type('point')
            
if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())