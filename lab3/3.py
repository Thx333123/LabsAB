from abc import ABC, abstractmethod
from typing import List, Optional


# ============================================================
# ПОЛУЧАТЕЛЬ (Receiver) — сам лифт
# ============================================================
class Elevator:
    """
    Получатель команд. Содержит бизнес-логику лифта:
    текущий этаж, состояние дверей, ограничения.
    Ничего не знает о командах и истории.
    """

    def __init__(self, min_floor: int = 1, max_floor: int = 10):
        self.min_floor = min_floor
        self.max_floor = max_floor
        self._floor = min_floor
        self._door_open = False

    @property
    def floor(self) -> int:
        return self._floor

    @property
    def door_open(self) -> bool:
        return self._door_open

    def move_up(self) -> None:
        if self._door_open:
            print("[Elevator] Нельзя двигаться с открытыми дверями!")
            return
        if self._floor >= self.max_floor:
            print(f"[Elevator] Уже на верхнем этаже ({self.max_floor})")
            return
        self._floor += 1
        print(f"[Elevator] Поднялись на этаж {self._floor}")

    def move_down(self) -> None:
        if self._door_open:
            print("[Elevator] Нельзя двигаться с открытыми дверями!")
            return
        if self._floor <= self.min_floor:
            print(f"[Elevator] Уже на нижнем этаже ({self.min_floor})")
            return
        self._floor -= 1
        print(f"[Elevator] Опустились на этаж {self._floor}")

    def open_door(self) -> None:
        if self._door_open:
            print("[Elevator] Двери уже открыты")
            return
        self._door_open = True
        print("[Elevator] Двери открыты")

    def close_door(self) -> None:
        if not self._door_open:
            print("[Elevator] Двери уже закрыты")
            return
        self._door_open = False
        print("[Elevator] Двери закрыты")

    def __str__(self) -> str:
        doors = "открыты" if self._door_open else "закрыты"
        return f"Лифт: этаж {self._floor}, двери {doors}"


# ============================================================
# АБСТРАКТНАЯ КОМАНДА
# ============================================================
class Command(ABC):
    """
    Общий интерфейс команды.
    Каждая команда инкапсулирует действие над получателем
    и умеет его отменять (undo).
    """

    @abstractmethod
    def execute(self) -> bool:
        """Выполнить команду. True — успех, False — команда не применима."""
        pass

    @abstractmethod
    def undo(self) -> None:
        """Отменить команду (восстановить состояние до выполнения)."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Описание для журнала/истории."""
        pass


# ============================================================
# КОНКРЕТНЫЕ КОМАНДЫ
# ============================================================
class MoveUpCommand(Command):
    def __init__(self, elevator: Elevator):
        self.elevator = elevator
        self._executed = False

    @property
    def description(self) -> str:
        return f"Подъём с этажа {self.elevator.floor}"

    def execute(self) -> bool:
        if self.elevator.door_open or self.elevator.floor >= self.elevator.max_floor:
            return False
        self.elevator.move_up()
        self._executed = True
        return True

    def undo(self) -> None:
        if not self._executed:
            return
        # Откат — спуститься на этаж вниз
        if self.elevator.door_open:
            self.elevator.close_door()
        self.elevator.move_down()
        self._executed = False


class MoveDownCommand(Command):
    def __init__(self, elevator: Elevator):
        self.elevator = elevator
        self._executed = False

    @property
    def description(self) -> str:
        return f"Спуск с этажа {self.elevator.floor}"

    def execute(self) -> bool:
        if self.elevator.door_open or self.elevator.floor <= self.elevator.min_floor:
            return False
        self.elevator.move_down()
        self._executed = True
        return True

    def undo(self) -> None:
        if not self._executed:
            return
        if self.elevator.door_open:
            self.elevator.close_door()
        self.elevator.move_up()
        self._executed = False


class OpenDoorCommand(Command):
    def __init__(self, elevator: Elevator):
        self.elevator = elevator
        self._executed = False

    @property
    def description(self) -> str:
        return f"Открытие дверей на этаже {self.elevator.floor}"

    def execute(self) -> bool:
        if self.elevator.door_open:
            return False
        self.elevator.open_door()
        self._executed = True
        return True

    def undo(self) -> None:
        if not self._executed:
            return
        self.elevator.close_door()
        self._executed = False


class CloseDoorCommand(Command):
    def __init__(self, elevator: Elevator):
        self.elevator = elevator
        self._executed = False

    @property
    def description(self) -> str:
        return f"Закрытие дверей на этаже {self.elevator.floor}"

    def execute(self) -> bool:
        if not self.elevator.door_open:
            return False
        self.elevator.close_door()
        self._executed = True
        return True

    def undo(self) -> None:
        if not self._executed:
            return
        self.elevator.open_door()
        self._executed = False


# ============================================================
# ИСТОРИЯ КОМАНД (Invoker-стек + undo)
# ============================================================
class CommandHistory:
    """
    Хранит выполненные команды.
    Реализует отмену последней команды (LIFO).
    """

    def __init__(self):
        self._history: List[Command] = []
        self._undo_stack: List[Command] = []

    def push(self, command: Command) -> None:
        """Сохранить успешно выполненную команду."""
        self._history.append(command)
        self._undo_stack.append(command)

    def undo_last(self) -> Optional[Command]:
        """Отменить последнюю выполненную команду."""
        if not self._undo_stack:
            print("[History] Нечего отменять")
            return None
        command = self._undo_stack.pop()
        command.undo()
        return command

    def show_history(self) -> None:
        print("\n=== История команд ===")
        if not self._history:
            print("  (пусто)")
            return
        for i, cmd in enumerate(self._history, 1):
            marker = " " if cmd in self._undo_stack else "[отменена]"
            print(f"  {i}. {cmd.description} {marker}")

    def clear(self) -> None:
        self._history.clear()
        self._undo_stack.clear()


# ============================================================
# КОНТРОЛЛЕР ЛИФТА (Invoker)
# ============================================================
class LiftControl:
    """
    Контроллер (Invoker). Принимает команды и выполняет их,
    сохраняя в историю. Умеет отменять последнюю команду.
    Не знает, как именно работает лифт — только вызывает execute/undo.
    """

    def __init__(self, elevator: Elevator):
        self.elevator = elevator
        self.history = CommandHistory()

    def execute_command(self, command: Command) -> None:
        print(f"\n>>> Выполняем: {command.description}")
        success = command.execute()
        if success:
            self.history.push(command)
        else:
            print("[LiftControl] Команда не выполнена (недопустимое состояние)")

    def undo_last_command(self) -> None:
        print("\n>>> Отмена последней команды")
        command = self.history.undo_last()
        if command:
            print(f"[LiftControl] Отменена: {command.description}")

    def show_state(self) -> None:
        print(f"\n{self.elevator}")


# ============================================================
# ТОЧКА ВХОДА
# ============================================================
if __name__ == "__main__":
    elevator = Elevator(min_floor=1, max_floor=10)
    control = LiftControl(elevator)

    control.show_state()

    # Поднимаемся на 3 этажа
    control.execute_command(MoveUpCommand(elevator))
    control.execute_command(MoveUpCommand(elevator))
    control.execute_command(MoveUpCommand(elevator))
    control.show_state()

    # Открываем двери, пробуем ехать — не получится
    control.execute_command(OpenDoorCommand(elevator))
    control.execute_command(MoveUpCommand(elevator))   # заблокировано (двери открыты)
    control.execute_command(CloseDoorCommand(elevator))
    control.execute_command(MoveDownCommand(elevator))
    control.show_state()

    # История
    control.history.show_history()

    # Отменяем последнюю команду (спуск)
    control.undo_last_command()
    control.show_state()

    # Отменяем ещё одну (закрытие дверей)
    control.undo_last_command()
    control.show_state()

    control.history.show_history()