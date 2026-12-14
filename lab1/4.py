from __future__ import annotations
from typing import List, Optional


# ============================================================
# 1. Singleton: Лифт
# ============================================================
class Elevator:
    """
    Лифт — единственный экземпляр на всё здание.
    Реализация Singleton через переопределение __new__ + флаг _initialized.
    """
    _instance: Optional["Elevator"] = None
    _initialized: bool = False

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, max_floors: int = 10):
        # __init__ вызывается при каждом Elevator(...), поэтому защищаемся флагом,
        # чтобы не сбрасывать состояние уже созданного лифта
        if Elevator._initialized:
            return
        self.max_floors = max_floors
        self.current_floor = 1
        self.doors_open = False
        Elevator._initialized = True

    # --- поведение лифта ---
    def move_to(self, floor: int) -> None:
        if not 1 <= floor <= self.max_floors:
            raise ValueError(f"Этаж {floor} вне диапазона 1..{self.max_floors}")
        self.current_floor = floor

    def open_doors(self) -> None:
        self.doors_open = True

    def close_doors(self) -> None:
        self.doors_open = False

    def __repr__(self) -> str:
        return (f"<Elevator floor={self.current_floor}/{self.max_floors} "
                f"doors={'open' if self.doors_open else 'closed'}>")

    # --- вспомогательный сброс (только для тестов/демо) ---
    @classmethod
    def _reset_singleton(cls):
        cls._instance = None
        cls._initialized = False


# ============================================================
# 2. Обычные сущности: Помещение и Этаж
# ============================================================
class Room:
    def __init__(self, name: str, area: float):
        self.name = name
        self.area = area

    def __repr__(self) -> str:
        return f"<Room '{self.name}' {self.area} m²>"


class Floor:
    def __init__(self, number: int):
        self.number = number
        self.rooms: List[Room] = []

    def add_room(self, room: Room) -> None:
        self.rooms.append(room)

    def __repr__(self) -> str:
        return f"<Floor {self.number} rooms={len(self.rooms)}>"


# ============================================================
# 3. Singleton: Здание
# ============================================================
class Building:
    """
    Здание — единственный экземпляр в системе (Singleton).
    Содержит этажи и ссылку на единственный лифт.
    """
    _instance: Optional["Building"] = None
    _initialized: bool = False

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, name: str = "Главное здание", floors_count: int = 10):
        if Building._initialized:
            return
        self.name = name
        self.floors: List[Floor] = [Floor(n) for n in range(1, floors_count + 1)]
        # Лифт создаётся внутри здания — тоже Singleton
        self.elevator: Elevator = Elevator(max_floors=floors_count)
        Building._initialized = True

    # --- доступ к этажам и помещениям ---
    def get_floor(self, number: int) -> Floor:
        if not 1 <= number <= len(self.floors):
            raise IndexError(f"Этажа {number} нет")
        return self.floors[number - 1]

    def add_room(self, floor_number: int, room: Room) -> None:
        self.get_floor(floor_number).add_room(room)

    # --- вызов лифта (через единственный инстанс) ---
    def call_elevator(self, floor: int) -> None:
        self.elevator.move_to(floor)
        self.elevator.open_doors()

    def __repr__(self) -> str:
        return (f"<Building '{self.name}' floors={len(self.floors)} "
                f"elevator={self.elevator!r}>")

    # --- вспомогательный сброс (только для тестов/демо) ---
    @classmethod
    def _reset_singleton(cls):
        cls._instance = None
        cls._initialized = False


# ============================================================
# 4. Демонстрация и проверки
# ============================================================
def main():
    print("=== Создание здания ===")
    b1 = Building("Бизнес-центр", floors_count=5)
    b2 = Building("Другой корпус")  # попытка создать второе здание

    print(f"b1 = {b1}")
    print(f"b2 = {b2}")
    print(f"b1 is b2           : {b1 is b2}")           # True — Singleton
    print(f"id(b1) == id(b2)   : {id(b1) == id(b2)}")   # True

    print("\n=== Проверка Singleton для лифта ===")
    e1 = b1.elevator
    e2 = b2.elevator
    e3 = Elevator()  # прямое создание — вернёт тот же инстанс
    print(f"b1.elevator        : {e1}")
    print(f"b2.elevator        : {e2}")
    print(f"Elevator()         : {e3}")
    print(f"e1 is e2 is e3     : {e1 is e2 is e3}")     # True

    # Лифт один на всё здание: действуем через любой инстанс — видит один объект
    b1.call_elevator(3)
    print(f"\nПосле b1.call_elevator(3):")
    print(f"  b1.elevator -> {b1.elevator}")
    print(f"  b2.elevator -> {b2.elevator}")           # тот же этаж
    print(f"  e3          -> {e3}")                    # тот же этаж

    assert e1 is e2 is e3
    assert b1.elevator.current_floor == 3

    print("\n=== Заполнение этажей помещениями ===")
    b1.add_room(1, Room("Холл", 40.0))
    b1.add_room(1, Room("Охрана", 12.5))
    b1.add_room(2, Room("Open Space", 120.0))
    b1.add_room(2, Room("Переговорная", 25.0))
    b1.add_room(3, Room("Кабинет директора", 35.0))

    for floor in b1.floors:
        print(f"  Этаж {floor.number}: {floor.rooms}")

    # Проверка, что «второе здание» видит те же этажи (это тот же объект)
    print(f"\nb2.get_floor(2).rooms = {b2.get_floor(2).rooms}")
    assert b1.get_floor(2) is b2.get_floor(2)

    print("\n[OK] Все проверки пройдены:")
    print("     • Building — единственный экземпляр")
    print("     • Elevator — единственный экземпляр")
    print("     • Состояние лифта общее для всех ссылок")
    print("     • Этажи/помещения доступны через Singleton-здание")


if __name__ == "__main__":
    main()