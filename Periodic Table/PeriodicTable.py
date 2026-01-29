import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageDraw # Требуется Pillow: pip install Pillow

# --- Данные по элементам и их свойствам (без изменений) ---
periodic_table_data = {
    1: {"symbol": "H", "name": "Водород", "category": "nonmetal", "magnetic_property": "Диамагнитный", "electron_configuration": "1s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен (в нормальных условиях)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "15.4", "dielectric_constant": "1.00025", "superconducting_temp": "Н/Д", "notes": "Молекулярный водород (H2) диамагнитен."},
    2: {"symbol": "He", "name": "Гелий", "category": "noble gas", "magnetic_property": "Диамагнитный", "electron_configuration": "1s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "21.2", "dielectric_constant": "1.000065", "superconducting_temp": "Н/Д", "notes": "Замкнутая электронная оболочка."},
    3: {"symbol": "Li", "name": "Литий", "category": "alkali metal", "magnetic_property": "Парамагнитный (слабо)", "electron_configuration": "[He] 2s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (в соединениях может быть токсичен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "9.4 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый парамагнетизм проводимости."},
    4: {"symbol": "Be", "name": "Бериллий", "category": "alkaline earth metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[He] 2s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (канцероген)", "electrical_conductivity": "Высокая", "electrical_resistivity": "3.57 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Замкнутая s-оболочка."},
    5: {"symbol": "B", "name": "Бор", "category": "metalloid", "magnetic_property": "Диамагнитный", "electron_configuration": "[He] 2s² 2p¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "10^4 - 10^12", "band_gap": "0.5 - 1.5", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Несмотря на неспаренный электрон, атомные орбитали гибридизуются, что приводит к диамагнетизму в большинстве форм."},
    6: {"symbol": "C", "name": "Углерод", "category": "nonmetal", "magnetic_property": "Диамагнитный", "electron_configuration": "[He] 2s² 2p²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Различная (от изолятора до проводника)", "electrical_resistivity": "Алмаз: >10^13, Графит: 10^-5 (в плоскости)", "band_gap": "Алмаз: 5.5", "dielectric_constant": "Алмаз: 5.7", "superconducting_temp": "Н/Д", "notes": "Алмаз и графит диамагнитны. В графите наблюдается сильный диамагнетизм из-за делокализованных электронов."},
    7: {"symbol": "N", "name": "Азот", "category": "nonmetal", "magnetic_property": "Диамагнитный", "electron_configuration": "[He] 2s² 2p³", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "14.5", "dielectric_constant": "1.0005", "superconducting_temp": "Н/Д", "notes": "Молекулярный азот (N2) диамагнитен из-за спаривания электронов."},
    8: {"symbol": "O", "name": "Кислород", "category": "nonmetal", "magnetic_property": "Парамагнитный", "electron_configuration": "[He] 2s² 2p⁴", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "12.5", "dielectric_constant": "1.0005", "superconducting_temp": "Н/Д", "notes": "Молекулярный кислород (O2) является парамагнитным из-за двух неспаренных электронов в своих молекулярных орбиталях."},
    9: {"symbol": "F", "name": "Фтор", "category": "halogen", "magnetic_property": "Диамагнитный", "electron_configuration": "[He] 2s² 2p⁵", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (очень реактивен)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "10.0", "dielectric_constant": "1.0003", "superconducting_temp": "Н/Д", "notes": "Молекулярный фтор (F2) диамагнитен."},
    10: {"symbol": "Ne", "name": "Неон", "category": "noble gas", "magnetic_property": "Диамагнитный", "electron_configuration": "1s² 2s² 2p⁶", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "21.6", "dielectric_constant": "1.0001", "superconducting_temp": "Н/Д", "notes": "Полностью заполненные электронные оболочки."},
    11: {"symbol": "Na", "name": "Натрий", "category": "alkali metal", "magnetic_property": "Парамагнитный (слабо)", "electron_configuration": "[Ne] 3s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (реактивен с водой)", "electrical_conductivity": "Высокая", "electrical_resistivity": "4.75 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый парамагнетизм проводимости."},
    12: {"symbol": "Mg", "name": "Магний", "category": "alkaline earth metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ne] 3s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "4.45 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Полностью заполненная s-оболочка."},
    13: {"symbol": "Al", "name": "Алюминий", "category": "post-transition metal", "magnetic_property": "Парамагнитный (слабо)", "electron_configuration": "[Ne] 3s² 3p¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.82 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый парамагнетизм проводимости из-за свободных электронов."},
    14: {"symbol": "Si", "name": "Кремний", "category": "metalloid", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ne] 3s² 3p²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "2.3 x 10^3", "band_gap": "1.12", "dielectric_constant": "11.7", "superconducting_temp": "Н/Д", "notes": "Как полупроводник, в чистом виде диамагнитен."},
    15: {"symbol": "P", "name": "Фосфор", "category": "nonmetal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ne] 3s² 3p³", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (белый фосфор)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": "10^11 - 10^14", "band_gap": "2.0 (белый)", "dielectric_constant": "4.0 (красный)", "superconducting_temp": "Н/Д", "notes": "Белый фосфор диамагнитен."},
    16: {"symbol": "S", "name": "Сера", "category": "nonmetal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ne] 3s² 3p⁴", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (в чистом виде)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": "10^15 - 10^16", "band_gap": "2.5", "dielectric_constant": "3.4", "superconducting_temp": "Н/Д", "notes": "Ромбическая сера диамагнитна."},
    17: {"symbol": "Cl", "name": "Хлор", "category": "halogen", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ne] 3s² 3p⁵", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (раздражающий газ)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "Н/Д", "dielectric_constant": "1.0007", "superconducting_temp": "Н/Д", "notes": "Молекулярный хлор (Cl2) диамагнитен."},
    18: {"symbol": "Ar", "name": "Аргон", "category": "noble gas", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ne] 3s² 3p⁶", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "15.7", "dielectric_constant": "1.0005", "superconducting_temp": "Н/Д", "notes": "Полностью заполненные электронные оболочки."},
    19: {"symbol": "K", "name": "Калий", "category": "alkali metal", "magnetic_property": "Парамагнитный (слабо)", "electron_configuration": "[Ar] 4s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (реактивен с водой)", "electrical_conductivity": "Высокая", "electrical_resistivity": "7.2 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый парамагнетизм проводимости."},
    20: {"symbol": "Ca", "name": "Кальций", "category": "alkaline earth metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 4s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "3.36 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Полностью заполненная s-оболочка."},
    21: {"symbol": "Sc", "name": "Скандий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Ar] 3d¹ 4s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "5.0 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетизм свободных электронов."},
    22: {"symbol": "Ti", "name": "Титан", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Ar] 3d² 4s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "4.2 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.4 K", "notes": "Парамагнетизм свободных электронов."},
    23: {"symbol": "V", "name": "Ванадий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Ar] 3d³ 4s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Средняя (в соединениях)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.9 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "5.3 K", "notes": "Парамагнетизм свободных электронов."},
    24: {"symbol": "Cr", "name": "Хром", "category": "transition metal", "magnetic_property": "Антиферромагнитный", "electron_configuration": "[Ar] 3d⁵ 4s¹", "unpaired_electrons": 5, "curie_neel_temp": "TN=311 K", "toxicity": "Средняя/Высокая (шестивалентный хром)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.25 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Является антиферромагнетиком при комнатной температуре."},
    25: {"symbol": "Mn", "name": "Марганец", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Ar] 3d⁵ 4s²", "unpaired_electrons": 5, "curie_neel_temp": "TN=100 K (для альфа-Mn)", "toxicity": "Средняя (нейротоксин при избытке)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.85 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Альфа-Mn антиферромагнитен при низких температурах, при комнатной температуре - парамагнетен."},
    26: {"symbol": "Fe", "name": "Железо", "category": "transition metal", "magnetic_property": "Ферромагнитный", "electron_configuration": "[Ar] 3d⁶ 4s²", "unpaired_electrons": 4, "curie_neel_temp": "Tc=1043 K (770 °C)", "toxicity": "Низкая (необходим для жизни)", "electrical_conductivity": "Высокая", "electrical_resistivity": "9.71 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Один из трех классических ферромагнетиков при комнатной температуре."},
    27: {"symbol": "Co", "name": "Кобальт", "category": "transition metal", "magnetic_property": "Ферромагнитный", "electron_configuration": "[Ar] 3d⁷ 4s²", "unpaired_electrons": 3, "curie_neel_temp": "Tc=1388 K (1115 °C)", "toxicity": "Средняя (канцероген в некоторых формах)", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.24 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Сильный ферромагнетик."},
    28: {"symbol": "Ni", "name": "Никель", "category": "transition metal", "magnetic_property": "Ферромагнитный", "electron_configuration": "[Ar] 3d⁸ 4s²", "unpaired_electrons": 2, "curie_neel_temp": "Tc=627 K (354 °C)", "toxicity": "Средняя (аллерген, канцероген)", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.99 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Ферромагнетик."},
    29: {"symbol": "Cu", "name": "Медь", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s¹", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (необходим для жизни, избыток токсичен)", "electrical_conductivity": "Очень высокая", "electrical_resistivity": "1.68 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Доминирует диамагнетизм заполненной d-оболочки."},
    30: {"symbol": "Zn", "name": "Цинк", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (необходим для жизни, избыток токсичен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "5.90 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.85 K", "notes": "Полностью заполненные d- и s-оболочки."},
    31: {"symbol": "Ga", "name": "Галлий", "category": "post-transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s² 4p¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.7 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "1.08 K", "notes": "Слабый диамагнетизм."},
    32: {"symbol": "Ge", "name": "Германий", "category": "metalloid", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s² 4p²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "4.6 x 10^-1", "band_gap": "0.67", "dielectric_constant": "16", "superconducting_temp": "Н/Д", "notes": "В чистом виде диамагнитен."},
    33: {"symbol": "As", "name": "Мышьяк", "category": "metalloid", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s² 4p³", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (очень токсичен)", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "3.3 x 10^-7", "band_gap": "1.4", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый диамагнетизм."},
    34: {"symbol": "Se", "name": "Селен", "category": "nonmetal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s² 4p⁴", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Средняя (необходим, но токсичен в избытке)", "electrical_conductivity": "Полупроводник (фотопроводник)", "electrical_resistivity": "10^6 - 10^12", "band_gap": "1.7", "dielectric_constant": "6.1", "superconducting_temp": "Н/Д", "notes": "Диамагнитен в аморфной и кристаллической формах."},
    35: {"symbol": "Br", "name": "Бром", "category": "halogen", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s² 4p⁵", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (раздражитель)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "Н/Д", "dielectric_constant": "3.1", "superconducting_temp": "Н/Д", "notes": "Молекулярный бром (Br2) диамагнитен."},
    36: {"symbol": "Kr", "name": "Криптон", "category": "noble gas", "magnetic_property": "Диамагнитный", "electron_configuration": "[Ar] 3d¹⁰ 4s² 4p⁶", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "14.0", "dielectric_constant": "1.0002", "superconducting_temp": "Н/Д", "notes": "Полностью заполненные электронные оболочки."},
    37: {"symbol": "Rb", "name": "Рубидий", "category": "alkali metal", "magnetic_property": "Парамагнитный (слабо)", "electron_configuration": "[Kr] 5s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (реактивен с водой)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.25 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый парамагнетизм проводимости."},
    38: {"symbol": "Sr", "name": "Стронций", "category": "alkaline earth metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 5s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.3 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Полностью заполненная s-оболочка."},
    39: {"symbol": "Y", "name": "Иттрий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Kr] 4d¹ 5s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "5.7 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "2.7 K", "notes": "Парамагнетизм свободных электронов."},
    40: {"symbol": "Zr", "name": "Цирконий", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d² 5s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "4.2 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.6 K", "notes": "Слабый диамагнетизм при комнатной температуре."},
    41: {"symbol": "Nb", "name": "Ниобий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Kr] 4d⁴ 5s¹", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.3 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "9.26 K", "notes": "Парамагнетизм свободных электронов."},
    42: {"symbol": "Mo", "name": "Молибден", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Kr] 4d⁵ 5s¹", "unpaired_electrons": 5, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (в избытке токсичен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "5.34 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.92 K", "notes": "Парамагнетизм свободных электронов."},
    43: {"symbol": "Tc", "name": "Технеций", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Kr] 4d⁵ 5s²", "unpaired_electrons": 5, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.0 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "7.77 K", "notes": "Металлический технеций является слабым парамагнетиком."},
    44: {"symbol": "Ru", "name": "Рутений", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Kr] 4d⁷ 5s¹", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "7.1 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.49 K", "notes": "Парамагнетизм свободных электронов."},
    45: {"symbol": "Rh", "name": "Родий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Kr] 4d⁸ 5s¹", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "4.33 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетизм свободных электронов."},
    46: {"symbol": "Pd", "name": "Палладий", "category": "transition metal", "magnetic_property": "Парамагнитный (сильно)", "electron_configuration": "[Kr] 4d¹⁰", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.05 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Необычный сильный парамагнетизм из-за близкого расположения энергетических уровней и высокой плотности состояний на уровне Ферми."},
    47: {"symbol": "Ag", "name": "Серебро", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s¹", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (в избытке может быть токсичен)", "electrical_conductivity": "Очень высокая", "electrical_resistivity": "1.59 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Доминирует диамагнетизм заполненной d-оболочки."},
    48: {"symbol": "Cd", "name": "Кадмий", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (канцероген, нефротоксин)", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.8 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.52 K", "notes": "Полностью заполненные d- и s-оболочки."},
    49: {"symbol": "In", "name": "Индий", "category": "post-transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s² 5p¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "8.37 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "3.4 K", "notes": "Диамагнитен."},
    50: {"symbol": "Sn", "name": "Олово", "category": "post-transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s² 5p²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.1 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "3.72 K", "notes": "Белое олово диамагнитно."},
    51: {"symbol": "Sb", "name": "Сурьма", "category": "metalloid", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s² 5p³", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "3.9 x 10^-7", "band_gap": "0.1", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Один из наиболее диамагнитных простых веществ."},
    52: {"symbol": "Te", "name": "Теллур", "category": "metalloid", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s² 5p⁴", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Средняя (в соединениях)", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "10^-1 - 10^5", "band_gap": "0.34", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Диамагнитен."},
    53: {"symbol": "I", "name": "Йод", "category": "halogen", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s² 5p⁵", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Средняя (в избытке)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": "1.3 x 10^13", "band_gap": "1.3", "dielectric_constant": "4.9", "superconducting_temp": "Н/Д", "notes": "Молекулярный йод (I2) диамагнитен."},
    54: {"symbol": "Xe", "name": "Ксенон", "category": "noble gas", "magnetic_property": "Диамагнитный", "electron_configuration": "[Kr] 4d¹⁰ 5s² 5p⁶", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Нетоксичен", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "14.0", "dielectric_constant": "1.001", "superconducting_temp": "Н/Д", "notes": "Полностью заполненные электронные оболочки."},
    55: {"symbol": "Cs", "name": "Цезий", "category": "alkali metal", "magnetic_property": "Парамагнитный (слабо)", "electron_configuration": "[Xe] 6s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (реактивен с водой)", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.05 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Слабый парамагнетизм проводимости."},
    56: {"symbol": "Ba", "name": "Барий", "category": "alkaline earth metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 6s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (в растворимых соединениях)", "electrical_conductivity": "Высокая", "electrical_resistivity": "3.32 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Полностью заполненная s-оболочка."},
    57: {"symbol": "La", "name": "Лантан", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 5d¹ 6s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.15 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетизм свободных электронов."},
    58: {"symbol": "Ce", "name": "Церий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹ 5d¹ 6s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "7.3 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, но проявляет сложную магнитную упорядоченность при низких температурах."},
    59: {"symbol": "Pr", "name": "Празеодим", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f³ 6s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "7.0 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, но проявляет антиферромагнетизм при очень низких температурах."},
    60: {"symbol": "Nd", "name": "Неодим", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f⁴ 6s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.4 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, проявляет сложную магнитную упорядоченность при низких температурах."},
    61: {"symbol": "Pm", "name": "Прометий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f⁵ 6s²", "unpaired_electrons": 5, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "7.5 x 10^-7 (оценка)", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Все изотопы радиоактивны. Ожидается парамагнетизм."},
    62: {"symbol": "Sm", "name": "Самарий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f⁶ 6s²", "unpaired_electrons": 6, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "9.4 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, но проявляет антиферромагнетизм при очень низких температурах."},
    63: {"symbol": "Eu", "name": "Европий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f⁷ 6s²", "unpaired_electrons": 7, "curie_neel_temp": "TN=90.5 K", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "9.0 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, антиферромагнетик ниже температуры Нееля."},
    64: {"symbol": "Gd", "name": "Гадолиний", "category": "lanthanide", "magnetic_property": "Ферромагнитный", "electron_configuration": "[Xe] 4f⁷ 5d¹ 6s²", "unpaired_electrons": 7, "curie_neel_temp": "Tc=293 K (20 °C)", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.31 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Единственный лантаноид, ферромагнитный при комнатной температуре."},
    65: {"symbol": "Tb", "name": "Тербий", "category": "lanthanide", "magnetic_property": "Ферромагнитный", "electron_configuration": "[Xe] 4f⁹ 6s²", "unpaired_electrons": 7, "curie_neel_temp": "Tc=221 K (-52 °C)", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.15 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Ферромагнетик ниже Tc, антиферромагнетик между Tc и 230 K."},
    66: {"symbol": "Dy", "name": "Диспрозий", "category": "lanthanide", "magnetic_property": "Ферромагнитный", "electron_configuration": "[Xe] 4f¹⁰ 6s²", "unpaired_electrons": 6, "curie_neel_temp": "Tc=85 K (-188 °C)", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.11 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Ферромагнетик ниже Tc, антиферромагнетик между Tc и 179 K."},
    67: {"symbol": "Ho", "name": "Гольмий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹¹ 6s²", "unpaired_electrons": 5, "curie_neel_temp": "Tc=20 K", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "8.1 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Ферромагнетик при очень низких температурах, при комнатной температуре - парамагнетик."},
    68: {"symbol": "Er", "name": "Эрбий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹² 6s²", "unpaired_electrons": 4, "curie_neel_temp": "Tc=19 K", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "8.7 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Ферромагнетик при очень низких температурах, при комнатной температуре - парамагнетик."},
    69: {"symbol": "Tm", "name": "Тулий", "category": "lanthanide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹³ 6s²", "unpaired_electrons": 1, "curie_neel_temp": "Tc=32 K", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.7 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Ферромагнетик при очень низких температурах, при комнатной температуре - парамагнетик."},
    70: {"symbol": "Yb", "name": "Иттербий", "category": "lanthanide", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 6s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.9 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Полностью заполненная f-оболочка."},
    71: {"symbol": "Lu", "name": "Лютеций", "category": "lanthanide", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d¹ 6s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "5.8 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Полностью заполненные f- и s-оболочки."},
    72: {"symbol": "Hf", "name": "Гафний", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d² 6s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "3.3 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Диамагнитен."},
    73: {"symbol": "Ta", "name": "Тантал", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d³ 6s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.3 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "4.48 K", "notes": "Слабый парамагнетизм."},
    74: {"symbol": "W", "name": "Вольфрам", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d⁴ 6s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "5.6 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.01 K", "notes": "Слабый парамагнетизм."},
    75: {"symbol": "Re", "name": "Рений", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d⁵ 6s²", "unpaired_electrons": 5, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.9 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "2.4 K", "notes": "Парамагнетизм свободных электронов."},
    76: {"symbol": "Os", "name": "Осмий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d⁶ 6s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (тетраоксид осмия)", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.6 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.66 K", "notes": "Слабый парамагнетизм."},
    77: {"symbol": "Ir", "name": "Иридий", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d⁷ 6s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Высокая", "electrical_resistivity": "4.7 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.11 K", "notes": "Слабый парамагнетизм."},
    78: {"symbol": "Pt", "name": "Платина", "category": "transition metal", "magnetic_property": "Парамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d⁹ 6s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Низкая (в чистом виде)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.05 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетизм свободных электронов."},
    79: {"symbol": "Au", "name": "Золото", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s¹", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Очень высокая", "electrical_resistivity": "2.21 x 10^-8", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Доминирует диамагнетизм заполненной d-оболочки."},
    80: {"symbol": "Hg", "name": "Ртуть", "category": "transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (нейротоксин)", "electrical_conductivity": "Средняя (жидкий металл)", "electrical_resistivity": "9.4 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "4.15 K", "notes": "Диамагнитен в жидком и твердом состояниях."},
    81: {"symbol": "Tl", "name": "Таллий", "category": "post-transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (очень токсичен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.8 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "2.38 K", "notes": "Диамагнитен."},
    82: {"symbol": "Pb", "name": "Свинец", "category": "post-transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (нейротоксин)", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.2 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "7.19 K", "notes": "Диамагнитен."},
    83: {"symbol": "Bi", "name": "Висмут", "category": "post-transition metal", "magnetic_property": "Диамагнитный", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p³", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Низкая", "electrical_conductivity": "Полупроводник", "electrical_resistivity": "1.2 x 10^-6", "band_gap": "0.015", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Один из наиболее диамагнитных простых веществ."},
    84: {"symbol": "Po", "name": "Полоний", "category": "metalloid", "magnetic_property": "Неизвестно", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p⁴", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Проводник", "electrical_resistivity": "1.4 x 10^-7 (оценка)", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Высокорадиоактивен, малоизучен."},
    85: {"symbol": "At", "name": "Астат", "category": "halogen", "magnetic_property": "Неизвестно", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p⁵", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Неизвестно", "dielectric_constant": "Неизвестно", "superconducting_temp": "Н/Д", "notes": "Чрезвычайно радиоактивен, свойства малоизучены."},
    86: {"symbol": "Rn", "category": "noble gas", "name": "Радон", "magnetic_property": "Неизвестно", "electron_configuration": "[Xe] 4f¹⁴ 5d¹⁰ 6s² 6p⁶", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Очень низкая (изолятор)", "electrical_resistivity": ">10^12", "band_gap": "9.3", "dielectric_constant": "1.0007", "superconducting_temp": "Н/Д", "notes": "Радиоактивный благородный газ, свойства малоизучены."},
    87: {"symbol": "Fr", "name": "Франций", "category": "alkali metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 7s¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Высокорадиоактивен, свойства малоизучены. Ожидается парамагнетизм."},
    88: {"symbol": "Ra", "name": "Радий", "category": "alkaline earth metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 7s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.0 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Высокорадиоактивен, свойства малоизучены. Ожидается диамагнетизм."},
    89: {"symbol": "Ac", "name": "Актиний", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 6d¹ 7s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "3.0 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетизм свободных электронов."},
    90: {"symbol": "Th", "name": "Торий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 6d² 7s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Средняя (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.3 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "1.37 K", "notes": "Слабый парамагнетизм."},
    91: {"symbol": "Pa", "name": "Протактиний", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f² 6d¹ 7s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.7 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "1.4 K", "notes": "Парамагнетизм."},
    92: {"symbol": "U", "name": "Уран", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f³ 6d¹ 7s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен, химически токсичен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "2.8 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "0.2 K", "notes": "Слабый парамагнетизм при комнатной температуре, антиферромагнетик при очень низких температурах."},
    93: {"symbol": "Np", "name": "Нептуний", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f⁴ 6d¹ 7s²", "unpaired_electrons": 5, "curie_neel_temp": "TN=2.77 K", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.2 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, антиферромагнетик при очень низких температурах."},
    94: {"symbol": "Pu", "name": "Плутоний", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f⁶ 7s²", "unpaired_electrons": 6, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен, очень токсичен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.4 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Проявляет сложные магнитные свойства в зависимости от аллотропной модификации."},
    95: {"symbol": "Am", "name": "Америций", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f⁷ 7s²", "unpaired_electrons": 7, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "6.8 x 10^-7", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик."},
    96: {"symbol": "Cm", "name": "Кюрий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f⁷ 6d¹ 7s²", "unpaired_electrons": 7, "curie_neel_temp": "TN=52 K", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "1.2 x 10^-6", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, антиферромагнетик при низких температурах."},
    97: {"symbol": "Bk", "name": "Берклий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f⁹ 7s²", "unpaired_electrons": 5, "curie_neel_temp": "TN=3.4 K", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик, антиферромагнетик при низких температурах."},
    98: {"symbol": "Cf", "name": "Калифорний", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f¹⁰ 7s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик."},
    99: {"symbol": "Es", "name": "Эйнштейний", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f¹¹ 7s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик."},
    100: {"symbol": "Fm", "name": "Фермий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f¹² 7s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик."},
    101: {"symbol": "Md", "name": "Менделевий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f¹³ 7s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетик."},
    102: {"symbol": "No", "name": "Нобелий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f¹⁴ 7s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "В основном диамагнитен, но может проявлять слабый парамагнетизм."},
    103: {"symbol": "Lr", "name": "Лоуренсий", "category": "actinide", "magnetic_property": "Парамагнитный", "electron_configuration": "[Rn] 5f¹⁴ 6d¹ 7s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Высокая", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Парамагнетизм свободных электронов."},
    104: {"symbol": "Rf", "name": "Резерфордий", "category": "transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d² 7s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    105: {"symbol": "Db", "name": "Дубний", "category": "transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d³ 7s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    106: {"symbol": "Sg", "name": "Сиборгий", "category": "transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d⁴ 7s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    107: {"symbol": "Bh", "name": "Борий", "category": "transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d⁵ 7s²", "unpaired_electrons": 5, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    108: {"symbol": "Hs", "name": "Хассий", "category": "transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d⁶ 7s²", "unpaired_electrons": 4, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    109: {"symbol": "Mt", "name": "Мейтнерий", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d⁷ 7s²", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    110: {"symbol": "Ds", "name": "Дармштадтий", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d⁸ 7s²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    111: {"symbol": "Rg", "name": "Рентгений", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d⁹ 7s²", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    112: {"symbol": "Cn", "name": "Коперниций", "category": "transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s²", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен. Ожидается диамагнетизм."},
    113: {"symbol": "Nh", "name": "Нихоний", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s² 7p¹", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    114: {"symbol": "Fl", "name": "Флеровий", "category": "post-transition metal", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s² 7p²", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен. Ожидается диамагнетизм."},
    115: {"symbol": "Mc", "name": "Московий", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s² 7p³", "unpaired_electrons": 3, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    116: {"symbol": "Lv", "name": "Ливерморий", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s² 7p⁴", "unpaired_electrons": 2, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    117: {"symbol": "Ts", "name": "Теннессин", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s² 7p⁵", "unpaired_electrons": 1, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен."},
    118: {"symbol": "Og", "name": "Оганесон", "category": "unknown", "magnetic_property": "Неизвестно", "electron_configuration": "[Rn] 5f¹⁴ 6d¹⁰ 7s² 7p⁶", "unpaired_electrons": 0, "curie_neel_temp": "Н/Д", "toxicity": "Высокая (радиоактивен)", "electrical_conductivity": "Неизвестно", "electrical_resistivity": "Неизвестно", "band_gap": "Н/Д", "dielectric_constant": "Н/Д", "superconducting_temp": "Н/Д", "notes": "Радиоактивен, малоизучен. Ожидается диамагнетизм."},
}

# --- Позиции элементов в таблице Менделеева для размещения в сетке Tkinter ---
element_positions = {
    1: (0, 0), 2: (0, 17),
    3: (1, 0), 4: (1, 1), 5: (1, 12), 6: (1, 13), 7: (1, 14), 8: (1, 15), 9: (1, 16), 10: (1, 17),
    11: (2, 0), 12: (2, 1), 13: (2, 12), 14: (2, 13), 15: (2, 14), 16: (2, 15), 17: (2, 16), 18: (2, 17),
    19: (3, 0), 20: (3, 1), 21: (3, 2), 22: (3, 3), 23: (3, 4), 24: (3, 5), 25: (3, 6), 26: (3, 7), 27: (3, 8), 28: (3, 9), 29: (3, 10), 30: (3, 11), 31: (3, 12), 32: (3, 13), 33: (3, 14), 34: (3, 15), 35: (3, 16), 36: (3, 17),
    37: (4, 0), 38: (4, 1), 39: (4, 2), 40: (4, 3), 41: (4, 4), 42: (4, 5), 43: (4, 6), 44: (4, 7), 45: (4, 8), 46: (4, 9), 47: (4, 10), 48: (4, 11), 49: (4, 12), 50: (4, 13), 51: (4, 14), 52: (4, 15), 53: (4, 16), 54: (4, 17),
    55: (5, 0), 56: (5, 1), 57: (5, 2), # La - остаётся в основной таблице
    72: (5, 3), 73: (5, 4), 74: (5, 5), 75: (5, 6), 76: (5, 7), 77: (5, 8), 78: (5, 9), 79: (5, 10), 80: (5, 11), 81: (5, 12), 82: (5, 13), 83: (5, 14), 84: (5, 15), 85: (5, 16), 86: (5, 17),
    87: (6, 0), 88: (6, 1), 89: (6, 2), # Ac - остаётся в основной таблице
    104: (6, 3), 105: (6, 4), 106: (6, 5), 107: (6, 6), 108: (6, 7), 109: (6, 8), 110: (6, 9), 111: (6, 10), 112: (6, 11), 113: (6, 12), 114: (6, 13), 115: (6, 14), 116: (6, 15), 117: (6, 16), 118: (6, 17),
    # Лантаноиды (внутренняя строка 0 в f_block_frame)
    58: (0, 3), 59: (0, 4), 60: (0, 5), 61: (0, 6), 62: (0, 7), 63: (0, 8), 64: (0, 9), 65: (0, 10), 66: (0, 11), 67: (0, 12), 68: (0, 13), 69: (0, 14), 70: (0, 15), 71: (0, 16),
    # Актиноиды (внутренняя строка 1 в f_block_frame)
    90: (1, 3), 91: (1, 4), 92: (1, 5), 93: (1, 6), 94: (1, 7), 95: (1, 8), 96: (1, 9), 97: (1, 10), 98: (1, 11), 99: (1, 12), 100: (1, 13), 101: (1, 14), 102: (1, 15), 103: (1, 16),
}

# --- Цвета для категорий элементов ---
category_colors = {
    "alkali metal": "#FF6347",         # Щелочные металлы
    "alkaline earth metal": "#FFD700", # Щелочноземельные металлы
    "transition metal": "#ADFF2F",     # Переходные металлы
    "post-transition metal": "#87CEEB",# Постпереходные металлы (другие металлы)
    "metalloid": "#BA55D3",            # Металлоиды
    "nonmetal": "#A9A9A9",             # Неметаллы
    "halogen": "#20B2AA",              # Галогены
    "noble gas": "#8B008B",            # Благородные газы
    "lanthanide": "#FFC0CB",           # Лантаноиды
    "actinide": "#FFA07A",             # Актиноиды
    "unknown": "#D3D3D3"               # Неизвестные/Синтетические
}

class PeriodicTableApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Таблица Менделеева и Свойства Элементов")
        self.root.geometry("1300x480")
        self.root.resizable(True, True)
        self.background_color = "#2C3E50" # Единый темный фон для всей программы

        # Устанавливаем основной фон для окна
        self.root.configure(bg=self.background_color)

        # Настройка стиля для ttk виджетов
        self.style = ttk.Style()
        self.style.theme_use("clam") # Используем тему "clam" для более современного вида

        # Словарь для хранения изображений кнопок, чтобы они не были удалены сборщиком мусора
        self.button_images = {}
        # Словарь для кэширования оригинальных изображений кнопок
        self._cached_button_images = {} 

        self.create_periodic_table_grid()
        self.create_legend()

    def create_rounded_button_image(self, color, size, radius, outline_color="black", outline_width=1):
        """Создает изображение кнопки с закругленными углами и обводкой."""
        img = Image.new('RGBA', (size, size), (255, 255, 255, 0)) # Прозрачный фон
        draw = ImageDraw.Draw(img)
        
        # Рисуем прямоугольник с закругленными углами
        draw.rounded_rectangle((0, 0, size, size), radius, fill=color, outline=outline_color, width=outline_width)
        
        return ImageTk.PhotoImage(img)

    def create_periodic_table_grid(self):
        """Создает сетку кнопок для таблицы Менделеева."""
        button_size = 50 # Размер квадратной кнопки
        button_radius = 12 # Радиус закругления углов

        # Устанавливаем вес для колонок и строк, чтобы они равномерно растягивались
        for i in range(18): # 18 колонок
            self.root.grid_columnconfigure(i, weight=1, minsize=button_size)
        for i in range(9): # 9 строк (7 основные + 2 для f-блока)
            self.root.grid_rowconfigure(i, weight=1, minsize=button_size)

        # Создаем рамку для основной таблицы
        # Устанавливаем единый background
        main_frame = ttk.Frame(self.root, style="Dark.TFrame") 
        main_frame.grid(row=0, column=0, columnspan=18, rowspan=7, sticky="nsew")

        # Создаем рамку для f-блока
        # Устанавливаем единый background
        f_block_frame = ttk.Frame(self.root, style="Dark.TFrame")
        f_block_frame.grid(row=7, column=0, columnspan=18, rowspan=2, pady=(0,0), sticky="nsew") # Убрал pady для плотного прилегания

        # Настраиваем стиль для темных рамок
        self.style.configure("Dark.TFrame", background=self.background_color) # Единый фон

        # Заполняем кнопки элементов
        for atomic_number, data in periodic_table_data.items():
            symbol = data["symbol"]
            category = data["category"]
            row, col = element_positions[atomic_number]
            color = category_colors.get(category, "#D3D3D3") # Цвет кнопки

            frame_to_use = main_frame
            row_in_frame = row

            if 58 <= atomic_number <= 71 or 90 <= atomic_number <= 103:
                frame_to_use = f_block_frame
            
            button_text = f"{atomic_number}\n{symbol}"
            
            # Создаем изображение для кнопки с обводкой
            img = self.create_rounded_button_image(color, button_size, button_radius, outline_color="black", outline_width=3)
            self.button_images[atomic_number] = img # Сохраняем ссылку на изображение
            self._cached_button_images[atomic_number] = img # Кэшируем оригинальное изображение

            # Создаем кнопку с изображением
            btn = tk.Button(frame_to_use,
                            image=img,
                            text=button_text,
                            compound="center", # Размещаем текст по центру изображения
                            font=("Helvetica", 12, "bold"), # Уменьшаем шрифт
                            foreground="black", # Цвет текста (изменен на белый)
                            highlightthickness=0, # Убираем рамку при фокусе
                            bd=0, # Убираем стандартную рамку Tkinter.Button
                            bg="#2C3E50",
                            command=lambda an=atomic_number: self.show_element_details(an))

            # Привязываем события наведения для изменения цвета при наведении
            btn.bind("<Enter>", lambda e, c=color, an=atomic_number, size=button_size: self.on_button_enter(e, c, an, size))
            btn.bind("<Leave>", lambda e, c=color, an=atomic_number: self.on_button_leave(e, an)) # original_size не нужен, используем кэшированное изображение

            # Устанавливаем padx и pady в 0 для удаления видимых границ между кнопками
            btn.grid(row=row_in_frame, column=col, padx=0, pady=0, sticky="nsew")

            frame_to_use.grid_columnconfigure(col, weight=1, minsize=button_size)
            frame_to_use.grid_rowconfigure(row_in_frame, weight=1, minsize=button_size)

    def on_button_enter(self, event, original_color, atomic_number, original_size):
        """Изменяет цвет кнопки при наведении."""
        # Увеличиваем яркость цвета или используем заранее определенный hover-цвет
        rgb = self.hex_to_rgb(original_color)
        lighter_rgb = tuple(min(255, int(x * 1.2)) for x in rgb) # Увеличиваем яркость
        hover_color = '#%02x%02x%02x' % lighter_rgb

        # Используем original_size для создания hover-изображения с обводкой
        img = self.create_rounded_button_image(hover_color, original_size, 10, outline_color="black", outline_width=2)
        self.button_images[f"hover_{atomic_number}"] = img # Сохраняем ссылку для hover-изображения
        event.widget.config(image=img)

    def on_button_leave(self, event, atomic_number):
        """Возвращает исходный цвет кнопки при уходе курсора."""
        # Используем кэшированное оригинальное изображение
        event.widget.config(image=self._cached_button_images[atomic_number])

    def hex_to_rgb(self, hex_color):
        """Преобразует HEX цвет в RGB."""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def create_legend(self):
        """Создает легенду с категориями элементов и их цветами."""
        legend_frame = ttk.LabelFrame(self.root, text="Легенда", padding="10", style="Dark.TLabelframe")
        legend_frame.grid(row=0, column=18, rowspan=9, padx=10, sticky="ns")

        # Настраиваем стиль для LabelFrame и его фона
        self.style.configure("Dark.TLabelframe", background=self.background_color, foreground="white", borderwidth=0)
        self.style.configure("Dark.TLabelframe.Label", background=self.background_color, foreground="white") # Для текста заголовка

        # Настраиваем колонки для легенды, чтобы они правильно отображались
        legend_frame.grid_columnconfigure(0, weight=0) # для круга
        legend_frame.grid_columnconfigure(1, weight=1) # для текста

        row_num = 0
        for category, color in category_colors.items():
            russian_category = self.get_russian_category(category)

            color_canvas = tk.Canvas(legend_frame, width=20, height=20, highlightthickness=0, bg=self.background_color) # Фон холста
            color_canvas.create_oval(0, 0, 20, 20, fill=color, outline="black") # Обводка круга в легенде
            color_canvas.grid(row=row_num, column=0, padx=5, pady=2, sticky="w")
            
            text_label = ttk.Label(legend_frame, text=russian_category, anchor="w", font=("Helvetica", 9), background=self.background_color, foreground="white")
            text_label.grid(row=row_num, column=1, padx=5, pady=2, sticky="w")
            row_num += 1

        # Добавляем информацию о типах магнетизма в легенду (текстовую)
        ttk.Separator(legend_frame, orient="horizontal", style="Dark.TSeparator").grid(row=row_num, column=0, columnspan=2, sticky="ew", pady=5)
        self.style.configure("Dark.TSeparator", background="#4A617A") # Цвет сепаратора
        row_num += 1
        ttk.Label(legend_frame, text="Типы магнетизма:", font=("Helvetica", 9, "bold"), background=self.background_color, foreground="white").grid(row=row_num, column=0, columnspan=2, sticky="w", padx=5)
        row_num += 1
        ttk.Label(legend_frame, text="- Ферромагнитный: сильно притягивается", font=("Helvetica", 8), background=self.background_color, foreground="white").grid(row=row_num, column=0, columnspan=2, sticky="w", padx=5)
        row_num += 1
        ttk.Label(legend_frame, text="- Парамагнитный: слабо притягивается", font=("Helvetica", 8), background=self.background_color, foreground="white").grid(row=row_num, column=0, columnspan=2, sticky="w", padx=5)
        row_num += 1
        ttk.Label(legend_frame, text="- Диамагнитный: слабо отталкивается", font=("Helvetica", 8), background=self.background_color, foreground="white").grid(row=row_num, column=0, columnspan=2, sticky="w", padx=5)
        row_num += 1
        ttk.Label(legend_frame, text="- Антиферромагнитный: сложный", font=("Helvetica", 8), background=self.background_color, foreground="white").grid(row=row_num, column=0, columnspan=2, sticky="w", padx=5)


    def show_element_details(self, atomic_number):
        """Открывает новое окно с деталями элемента, включая расширенные магнитные, токсические и электрические свойства."""
        element_data = periodic_table_data.get(atomic_number)
        if not element_data:
            messagebox.showerror("Ошибка", "Данные по этому элементу не найдены.")
            return

        details_window = tk.Toplevel(self.root)
        details_window.title(f"Свойства элемента: {element_data['name']}")
        details_window.geometry("600x600")
        details_window.resizable(False, False)
        details_window.configure(bg=self.background_color) # Единый фон для окна деталей

        self.center_window(details_window)

        frame = ttk.Frame(details_window, padding="20", style="Dark.TFrame")
        frame.pack(expand=True, fill="both")

        # Основная информация
        ttk.Label(frame, text=f"Атомный номер: {atomic_number}", font=("Helvetica", 12, "bold"), background=self.background_color, foreground="white").pack(anchor="w", pady=2)
        ttk.Label(frame, text=f"Символ: {element_data['symbol']}", font=("Helvetica", 12, "bold"), background=self.background_color, foreground="white").pack(anchor="w", pady=2)
        ttk.Label(frame, text=f"Название: {element_data['name']}", font=("Helvetica", 12, "bold"), background=self.background_color, foreground="white").pack(anchor="w", pady=2)
        ttk.Label(frame, text=f"Категория: {self.get_russian_category(element_data['category'])}", font=("Helvetica", 12, "bold"), background=self.background_color, foreground="white").pack(anchor="w", pady=2)

        ttk.Separator(frame, orient="horizontal", style="Dark.TSeparator").pack(fill="x", pady=10)

        # --- Детальные магнитные параметры ---
        ttk.Label(frame, text="Магнитные свойства:", font=("Helvetica", 11, "bold", "underline"), background=self.background_color, foreground="white").pack(anchor="w", pady=(5, 2))
        magnetic_prop = element_data.get('magnetic_property', 'Неизвестно')
        ttk.Label(frame, text=f"- Тип магнетизма: {magnetic_prop}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)
        electron_config = element_data.get('electron_configuration', 'Н/Д')
        ttk.Label(frame, text=f"- Электронная конфигурация: {electron_config}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)
        unpaired_electrons = element_data.get('unpaired_electrons', 'Н/Д')
        ttk.Label(frame, text=f"- Неспаренные электроны: {unpaired_electrons}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)
        curie_neel_temp = element_data.get('curie_neel_temp', 'Н/Д')
        if curie_neel_temp != "Н/Д":
            ttk.Label(frame, text=f"- Температура Кюри (Tc) / Нееля (TN): {curie_neel_temp}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)

        ttk.Separator(frame, orient="horizontal", style="Dark.TSeparator").pack(fill="x", pady=10)

        # --- Токсичность ---
        ttk.Label(frame, text="Токсичность:", font=("Helvetica", 11, "bold", "underline"), background=self.background_color, foreground="white").pack(anchor="w", pady=(5, 2))
        toxicity_info = element_data.get('toxicity', 'Данных нет.')
        ttk.Label(frame, text=f"- {toxicity_info}", font=("Helvetica", 10), wraplength=500, justify="left", background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)

        ttk.Separator(frame, orient="horizontal", style="Dark.TSeparator").pack(fill="x", pady=10)

        # --- Электрические параметры ---
        ttk.Label(frame, text="Электрические параметры:", font=("Helvetica", 11, "bold", "underline"), background=self.background_color, foreground="white").pack(anchor="w", pady=(5, 2))
        
        electrical_conductivity = element_data.get('electrical_conductivity', 'Неизвестно')
        ttk.Label(frame, text=f"- Общая проводимость: {electrical_conductivity}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)
        
        electrical_resistivity = element_data.get('electrical_resistivity', 'Н/Д')
        if electrical_resistivity != "Н/Д":
            ttk.Label(frame, text=f"- Удельное сопротивление (при 20°C): {electrical_resistivity} Ом·м", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)
        
        band_gap = element_data.get('band_gap', 'Н/Д')
        if band_gap != "Н/Д":
            ttk.Label(frame, text=f"- Ширина запрещенной зоны: {band_gap} эВ", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)
        
        dielectric_constant = element_data.get('dielectric_constant', 'Н/Д')
        if dielectric_constant != "Н/Д":
            ttk.Label(frame, text=f"- Относительная диэлектрическая проницаемость: {dielectric_constant}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)

        superconducting_temp = element_data.get('superconducting_temp', 'Н/Д')
        if superconducting_temp != "Н/Д":
            ttk.Label(frame, text=f"- Температура сверхпроводимости (Tc): {superconducting_temp}", font=("Helvetica", 10), background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=1)

        ttk.Separator(frame, orient="horizontal", style="Dark.TSeparator").pack(fill="x", pady=10)

        # --- Примечания ---
        notes = element_data.get('notes', 'Дополнительной информации нет.')
        ttk.Label(frame, text=f"Примечания: {notes}", font=("Helvetica", 9, "italic"), wraplength=500, justify="left", background=self.background_color, foreground="white").pack(anchor="w", padx=10, pady=5)

        close_button = ttk.Button(frame, text="Закрыть", command=details_window.destroy, style="Dark.TButton")
        close_button.pack(pady=15)
        self.style.map("Dark.TButton", background=[("active", "#4A617A"), ("!active", "#2C3E50")], foreground=[("!active", "white"), ("active", "white")])


    def get_russian_category(self, category):
        """Возвращает русское название категории."""
        return {
            "alkali metal": "Щелочной металл",
            "alkaline earth metal": "Щелочноземельный металл",
            "transition metal": "Переходный металл",
            "post-transition metal": "Постпереходный металл",
            "metalloid": "Металлоид",
            "nonmetal": "Неметалл",
            "halogen": "Галоген",
            "noble gas": "Благородный газ",
            "lanthanide": "Лантаноид",
            "actinide": "Актиноид",
            "unknown": "Неизвестно"
        }.get(category, category)

    def center_window(self, window):
        """Центрирует окно на экране."""
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f'{width}x{height}+{x}+{y}')


if __name__ == "__main__":
    root = tk.Tk()
    app = PeriodicTableApp(root)
    root.mainloop()