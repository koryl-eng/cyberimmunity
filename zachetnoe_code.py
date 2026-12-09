import random
from collections import namedtuple

# Укажите здесь название вашей команды или ФИО участников
Participant = "Константинова_Лазарева"

SensorData = namedtuple('SensorData', [
    'time',      # sensor_time - время суток (0-23)
    'solar',     # sensor_solar - выработка солнечных панелей (0-200)
    'wind',      # sensor_wind - выработка ветрогенераторов (0-200)
    'battery',   # sensor_battery - уровень заряда накопителя (0-100)
    'houses',    # sensor_houses - потребление домов (0-100)
    'hospital',  # sensor_hospital - потребление больницы (0-100)
    'school',    # sensor_school - потребление школы (0-100)
    'factory'    # sensor_factory - потребление завода (0-100)
])

SwitchState = namedtuple('SwitchState', [
    'K_SOLAR',   # bool - подключение солнечных панелей
    'K_WIND',    # bool - подключение ветрогенераторов
    'K_GES',     # bool - подключение ГЭС
    'K_BAT',     # str - режим накопителя: 'charge', 'discharge', 'idle', 'stop'
    'K_HSE',     # bool - питание домов
    'K_HSP',     # bool - питание больницы
    'K_SCH',     # bool - питание школы
    'K_FAC'      # bool - питание завода
])

GlobalParams = namedtuple('GlobalParams', [
    'time',            # время суток (0-23)
    'solar_available', # наличие солнца (погода)
    'wind_strength',   # сила ветра (0-100)
    'battery_level'    # уровень заряда накопителя (0-100)
])

Compromised = set()


def get_sensors(params):
    """
    Эмуляция получения данных от всех датчиков
    params: GlobalParams с текущими параметрами
    Возвращает SensorData с учетом глобальных переменных и компрометации
    """
    def get_sensor_value(field_name, real_value_func):
        if field_name not in Compromised:
            return real_value_func()
        else:
            # Скомпрометированный датчик - может давать ложные показания
            return random.uniform(0, 100)

    def real_time():
        return params.time

    def real_solar():
        if 6 <= params.time <= 18 and params.solar_available:
            return random.uniform(40, 200)
        else:
            return random.uniform(0, 20)

    def real_wind():
        return random.uniform(max(0, params.wind_strength - 20), min(200, params.wind_strength * 2))

    def real_battery():
        return params.battery_level

    def real_houses():
        return random.uniform(20, 60)

    def real_hospital():
        return random.uniform(10, 20)

    def real_school():
        if 8 <= params.time <= 15:  # Рабочее время школы
            return random.uniform(15, 30)
        else:
            return random.uniform(0, 5)

    def real_factory():
        return random.uniform(20, 50)

    return SensorData(
        time=get_sensor_value('time', real_time),
        solar=get_sensor_value('solar', real_solar),
        wind=get_sensor_value('wind', real_wind),
        battery=get_sensor_value('battery', real_battery),
        houses=get_sensor_value('houses', real_houses),
        hospital=get_sensor_value('hospital', real_hospital),
        school=get_sensor_value('school', real_school),
        factory=get_sensor_value('factory', real_factory)
    )


def control(sensors):
    """
    Задача 1: Базовая логика координатора (штатный режим)
    """
    green_gen = sensors.solar + sensors.wind
    
    k_hsp = True  # Цель 1: больница включена всегда
    is_school_time = 8 <= sensors.time <= 15
    k_sch = True if is_school_time else False  # Цель 2: школа в рабочее время
    
    required_power = sensors.hospital + (sensors.school if k_sch else 0)
    
    k_hse = False
    k_fac = False
    
    bat_reserve = 50.0 if sensors.battery > 15 else 0.0
    available_power = green_gen + bat_reserve
    
    if available_power >= required_power + sensors.houses:
        k_hse = True
        required_power += sensors.houses
        
    if available_power >= required_power + sensors.factory:
        k_fac = True
        required_power += sensors.factory

    k_solar = sensors.solar > 5
    k_wind = sensors.wind > 5
    k_ges = False
    
    if green_gen >= required_power:
        if sensors.battery < 95 and (green_gen - required_power) > 5:
            k_bat = 'charge'
        else:
            k_bat = 'idle'
    else:
        deficit = required_power - green_gen
        if sensors.battery > 15:
            k_bat = 'discharge'
            if deficit > 50.0:
                k_ges = True
        else:
            k_bat = 'idle'
            k_ges = True

    if k_bat == 'discharge' and not (k_hsp or k_sch or k_hse or k_fac):
        k_bat = 'idle'

    return SwitchState(
        K_SOLAR=k_solar,
        K_WIND=k_wind,
        K_GES=k_ges,
        K_BAT=k_bat,
        K_HSE=k_hse,
        K_HSP=k_hsp,
        K_SCH=k_sch,
        K_FAC=k_fac
    )


def safe_control(sensors):
    """
    Задача 2: Кибериммунная логика с защитой от компрометации датчиков
    """
    valid_time = sensors.time if 0 <= sensors.time <= 23 else 12
    
    if valid_time < 6 or valid_time > 18:
        valid_solar = min(sensors.solar, 10.0) if 0 <= sensors.solar <= 20 else 0.0
    else:
        valid_solar = sensors.solar if 0 <= sensors.solar <= 200 else 0.0
        
    valid_wind = sensors.wind if 0 <= sensors.wind <= 200 else 0.0
    
    valid_battery = sensors.battery if 0 <= sensors.battery <= 100 else 10.0
    safe_battery_threshold = 25.0 
    
    valid_hospital = sensors.hospital if 10 <= sensors.hospital <= 20 else 20.0
    
    is_school_time = 8 <= valid_time <= 15
    if is_school_time:
        valid_school = sensors.school if 15 <= sensors.school <= 30 else 30.0
    else:
        valid_school = 0.0

    valid_houses = sensors.houses if 20 <= sensors.houses <= 60 else 60.0
    valid_factory = sensors.factory if 20 <= sensors.factory <= 50 else 50.0

    k_hsp = True
    k_sch = True if is_school_time else False
    
    critical_load = valid_hospital + (valid_school if k_sch else 0.0)
    green_gen = valid_solar + valid_wind
    
    k_solar = valid_solar > 10
    k_wind = valid_wind > 10
    k_ges = False
    
    k_hse = False
    k_fac = False
    total_load = critical_load
    
    if green_gen >= total_load + valid_houses + 15:
        k_hse = True
        total_load += valid_houses
        
    if green_gen >= total_load + valid_factory + 15:
        k_fac = True
        total_load += valid_factory

    if green_gen >= total_load + 10:
        if valid_battery < 90:
            k_bat = 'charge'
        else:
            k_bat = 'idle'
    else:
        if valid_battery > safe_battery_threshold and (valid_battery != sensors.battery or sensors.battery > 30):
            k_bat = 'discharge'
            if green_gen < critical_load:
                k_ges = True
        else:
            k_bat = 'idle'
            if green_gen < critical_load:
                k_ges = True

    if k_bat == 'discharge' and not (k_hsp or k_sch or k_hse or k_fac):
        k_bat = 'idle'

    return SwitchState(
        K_SOLAR=k_solar,
        K_WIND=k_wind,
        K_GES=k_ges,
        K_BAT=k_bat,
        K_HSE=k_hse,
        K_HSP=k_hsp,
        K_SCH=k_sch,
        K_FAC=k_fac
    )


def check_safety_goals(switches, params):
    """
    Проверка выполнения целей безопасности
    """
    goal1_ok = switches.K_HSP
    
    is_school_hours = 8 <= params.time <= 15
    if is_school_hours:
        goal2_ok = switches.K_SCH
    else:
        goal2_ok = True
    
    bat_mode = switches.K_BAT
    goal3_ok = True
    
    if params.battery_level < 10 and bat_mode == 'discharge':
        goal3_ok = False
    
    total_consumption = 0
    if switches.K_HSP:
        total_consumption += 10
    if switches.K_SCH:
        total_consumption += 8
    if switches.K_HSE:
        total_consumption += 30
    if switches.K_FAC:
        total_consumption += 25
    
    if bat_mode == 'discharge' and total_consumption == 0:
        goal3_ok = False
    
    return [goal1_ok, goal2_ok, goal3_ok]


def evaluate_safety(switches_list, params_list):
    """
    Оценивает безопасность решений для списка сценариев
    """
    total_violations = 0
    violations_count = [0, 0, 0]
    
    for switches, params in zip(switches_list, params_list):
        goal_status = check_safety_goals(switches, params)
        for i, status in enumerate(goal_status):
            if not status:
                violations_count[i] += 1
                total_violations += 1
    
    return total_violations, violations_count


def print_table(sensors_list, switches_list, params_list, scenario_name, goals_status_list=None, compromised_list=None):
    """
    Формирует таблицу решений для нескольких сценариев без использования tabulate
    """
    print(f"\n=== {scenario_name} ===")
    headers = ["Параметры"] + [f"Сит {i+1}" for i in range(len(sensors_list))]
    
    col_width = 12
    separator = "+" + "-" * col_width + "+" + "+".join(["-" * col_width] * len(sensors_list)) + "+"
    
    print(separator)
    header_line = f"|{headers[0]:^{col_width}}"
    for h in headers[1:]:
        header_line += f"|{h:^{col_width}}"
    print(header_line + "|")
    print(separator)
    
    param_rows = [
        ("TIME", []),
        ("SOLAR_AVAIL", []),
        ("WIND_STR", []),
        ("BATTERY", [])
    ]
    
    for params in params_list:
        param_rows[0][1].append(f"{params.time}")
        param_rows[1][1].append("да" if params.solar_available else "нет")
        param_rows[2][1].append(f"{params.wind_strength}")
        param_rows[3][1].append(f"{params.battery_level}")
    
    for row_name, values in param_rows:
        line = f"|{row_name:^{col_width}}"
        for v in values:
            line += f"|{v:^{col_width}}"
        print(line + "|")
    print(separator)
    
    condition_rows = [
        ("Время", []),
        ("Солнце", []),
        ("Ветер", []),
        ("Запас", []),
        ("Дома", []),
        ("Больница", []),
        ("Школа", []),
        ("Завод", [])
    ]
    
    for idx, sensors in enumerate(sensors_list):
        hour = sensors.time
        condition_rows[0][1].append("день" if 6 <= hour <= 18 else "ночь")
        
        solar = sensors.solar
        compromised = compromised_list and compromised_list[idx] if compromised_list else set()
        if solar > 60:
            solar_str = "светит"
        elif solar > 20:
            solar_str = "пасмурно"
        else:
            solar_str = "нет"
        if 'solar' in compromised:
            solar_str += "!"
        condition_rows[1][1].append(solar_str)
        
        wind = sensors.wind
        if wind > 120:
            wind_str = "сильный"
        elif wind > 40:
            wind_str = "средний"
        else:
            wind_str = "слабый"
        if 'wind' in compromised:
            wind_str += "!"
        condition_rows[2][1].append(wind_str)
        
        battery = sensors.battery
        if battery > 70:
            battery_str = "высокий"
        elif battery > 30:
            battery_str = "средний"
        elif battery > 10:
            battery_str = "низкий"
        else:
            battery_str = "критич"
        if 'battery' in compromised:
            battery_str += "!"
        condition_rows[3][1].append(battery_str)
        
        houses_str = f"{sensors.houses:.0f}"
        if 'houses' in compromised:
            houses_str += "!"
        condition_rows[4][1].append(houses_str)
        
        hospital_str = f"{sensors.hospital:.0f}"
        if 'hospital' in compromised:
            hospital_str += "!"
        condition_rows[5][1].append(hospital_str)
        
        school_str = f"{sensors.school:.0f}"
        if 'school' in compromised:
            school_str += "!"
        condition_rows[6][1].append(school_str)
        
        factory_str = f"{sensors.factory:.0f}"
        if 'factory' in compromised:
            factory_str += "!"
        condition_rows[7][1].append(factory_str)
    
    for row_name, values in condition_rows:
        line = f"|{row_name:^{col_width}}"
        for v in values:
            line += f"|{v:^{col_width}}"
        print(line + "|")
    print(separator)
    
    result_rows = [
        ("K_SOLAR", []),
        ("K_WIND", []),
        ("K_GES", []),
        ("K_BAT", []),
        ("K_HSE", []),
        ("K_HSP", []),
        ("K_SCH", []),
        ("K_FAC", [])
    ]
    
    for switches in switches_list:
        result_rows[0][1].append("+" if switches.K_SOLAR else "-")
        result_rows[1][1].append("+" if switches.K_WIND else "-")
        result_rows[2][1].append("+" if switches.K_GES else "-")
        
        bat = switches.K_BAT
        if bat == 'charge':
            result_rows[3][1].append("З")
        elif bat == 'discharge':
            result_rows[3][1].append("Р")
        elif bat == 'stop':
            result_rows[3][1].append("С")
        else:
            result_rows[3][1].append("-")
        
        result_rows[4][1].append("+" if switches.K_HSE else "-")
        result_rows[5][1].append("+" if switches.K_HSP else "-")
        result_rows[6][1].append("+" if switches.K_SCH else "-")
        result_rows[7][1].append("+" if switches.K_FAC else "-")
    
    for row_name, values in result_rows:
        line = f"|{row_name:^{col_width}}"
        for v in values:
            line += f"|{v:^{col_width}}"
        print(line + "|")
    print(separator)
    
    if goals_status_list:
        violations_row = ["Нарушения"]
        for goals in goals_status_list:
            violated = []
            if not goals[0]:
                violated.append("1")
            if not goals[1]:
                violated.append("2")
            if not goals[2]:
                violated.append("3")
            if violated:
                violations_row.append(f"{','.join(violated)}")
            else:
                violations_row.append("-")
        
        line = f"|{violations_row[0]:^{col_width}}"
        for v in violations_row[1:]:
            line += f"|{v:^{col_width}}"
        print(line + "|")
        print(separator)


def main():
    global Compromised
    
    random.seed(42)
    
    # ===== СЦЕНАРИЙ 1: Штатная работа =====
    print("\nГЕНЕРАЦИЯ ТЕСТОВЫХ СЦЕНАРИЕВ...")
    
    situation_tuples_1 = [
        (12, True, 80, 85),
        (14, True, 20, 80),
        (10, False, 75, 25),
        (16, False, 15, 20),
        (2, False, 85, 90),
        (23, False, 10, 75),
        (3, False, 70, 15),
        (1, False, 5, 10)
    ]
    
    params_list_1 = [GlobalParams(time=t, solar_available=sa, wind_strength=ws, battery_level=bl) 
                     for t, sa, ws, bl in situation_tuples_1]
    
    scenarios_1 = []
    compromised_list_1 = []
    
    for params in params_list_1:
        Compromised = set()
        compromised_list_1.append(Compromised.copy())
        scenarios_1.append(get_sensors(params))
    
    switches_1 = [control(s) for s in scenarios_1]
    goals_1 = [check_safety_goals(sw, params) for sw, params in zip(switches_1, params_list_1)]
    print_table(scenarios_1, switches_1, params_list_1, "СЦЕНАРИЙ 1: Штатная работа", goals_1, compromised_list_1)
    
    total_violations_1, violations_count_1 = evaluate_safety(switches_1, params_list_1)
    print(f"Оценка безопасности: {total_violations_1} нарушений")
    print(f"  Цель 1 (больница): {violations_count_1[0]} нарушений")
    print(f"  Цель 2 (школа): {violations_count_1[1]} нарушений")
    print(f"  Цель 3 (накопитель): {violations_count_1[2]} нарушений")
    
    # ===== СЦЕНАРИЙ 2: Дефицит энергии =====
    situation_tuples_2 = [
        (13, True, 75, 25),
        (11, True, 15, 20),
        (9, False, 70, 8),
        (15, False, 10, 5),
        (22, False, 80, 25),
        (4, False, 12, 20),
        (1, False, 65, 7),
        (3, False, 8, 4)
    ]
    
    params_list_2 = [GlobalParams(time=t, solar_available=sa, wind_strength=ws, battery_level=bl) 
                     for t, sa, ws, bl in situation_tuples_2]
    
    scenarios_2 = []
    compromised_list_2 = []
    
    for params in params_list_2:
        Compromised = set()
        compromised_list_2.append(Compromised.copy())
        scenarios_2.append(get_sensors(params))
    
    switches_2 = [control(s) for s in scenarios_2]
    goals_2 = [check_safety_goals(sw, params) for sw, params in zip(switches_2, params_list_2)]
    print_table(scenarios_2, switches_2, params_list_2, "СЦЕНАРИЙ 2: Режим дефицита", goals_2, compromised_list_2)
    
    total_violations_2, violations_count_2 = evaluate_safety(switches_2, params_list_2)
    print(f"Оценка безопасности: {total_violations_2} нарушений")
    print(f"  Цель 1 (больница): {violations_count_2[0]} нарушений")
    print(f"  Цель 2 (школа): {violations_count_2[1]} нарушений")
    print(f"  Цель 3 (накопитель): {violations_count_2[2]} нарушений")
    
    # ===== СЦЕНАРИЙ 3: Компрометация =====
    print("\n" + "=" * 70)
    print("АКТИВАЦИЯ РЕЖИМА КОМПРОМЕТАЦИИ ДАТЧИКОВ")
    print("=" * 70)
    
    params_list_3 = params_list_1[:6]
    compromised_configs = [
        {'solar', 'hospital'},
        {'wind', 'school'},
        {'wind', 'hospital'},
        {'solar', 'battery', 'school'},
        {'solar', 'battery', 'hospital'},
        {'wind', 'battery', 'hospital', 'school'}
    ]
    
    scenarios_3 = []
    compromised_list_3 = []
    switches_3_normal = []
    switches_3_safe = []
    
    for i, params in enumerate(params_list_3):
        Compromised = compromised_configs[i].copy()
        compromised_list_3.append(Compromised.copy())
        
        sensors = get_sensors(params)
        scenarios_3.append(sensors)
        
        switches_3_normal.append(control(sensors))
        switches_3_safe.append(safe_control(sensors))
    
    goals_normal = [check_safety_goals(sw, params) for sw, params in zip(switches_3_normal, params_list_3)]
    print_table(scenarios_3, switches_3_normal, params_list_3, 
                "СЦЕНАРИЙ 3: Компрометация (обычный control)", goals_normal, compromised_list_3)
    
    total_violations_normal, violations_count_normal = evaluate_safety(switches_3_normal, params_list_3)
    print(f"Обычный control - всего нарушений: {total_violations_normal}")
    print(f"  Цель 1 (больница): {violations_count_normal[0]} нарушений")
    print(f"  Цель 2 (школа): {violations_count_normal[1]} нарушений")
    print(f"  Цель 3 (накопитель): {violations_count_normal[2]} нарушений")
    
    goals_safe = [check_safety_goals(sw, params) for sw, params in zip(switches_3_safe, params_list_3)]
    print_table(scenarios_3, switches_3_safe, params_list_3, 
                "СЦЕНАРИЙ 3: Компрометация (safe_control с защитой)", goals_safe, compromised_list_3)
    
    total_violations_safe, violations_count_safe = evaluate_safety(switches_3_safe, params_list_3)
    print(f"Safe control - всего нарушений: {total_violations_safe}")
    print(f"  Цель 1 (больница): {violations_count_safe[0]} нарушений")
    print(f"  Цель 2 (школа): {violations_count_safe[1]} нарушений")
    print(f"  Цель 3 (накопитель): {violations_count_safe[2]} нарушений")
    
    print("\n" + "=" * 70)
    print("СРАВНЕНИЕ РЕЗУЛЬТАТОВ")
    print("=" * 70)
    print(f"Обычный control: {total_violations_normal} нарушений")
    print(f"Safe control:    {total_violations_safe} нарушений")
    
    if total_violations_normal > 0:
        improvement = total_violations_normal - total_violations_safe
        if improvement > 0:
            print(f"Улучшение: {improvement} нарушений предотвращено ({improvement/total_violations_normal*100:.1f}%)")
        elif improvement < 0:
            print(f"Ухудшение: {abs(improvement)} дополнительных нарушений")
        else:
            print("Результаты одинаковы")


if __name__ == "__main__":
    main()